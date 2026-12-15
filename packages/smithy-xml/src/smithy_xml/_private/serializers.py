#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""XML shape serializer.

Output is accumulated as string fragments in one shared list and encoded once when
the root element closes. A structure reserves a slot for its start tag and fills it
on close, so ``@xmlAttribute`` members can be written in any member order without
buffering the structure's children.
"""

import datetime
import re
from base64 import b64encode
from collections.abc import Callable
from decimal import Decimal
from types import TracebackType
from typing import NamedTuple, Self

from smithy_core.documents import Document
from smithy_core.exceptions import SerializationError
from smithy_core.interfaces import BytesWriter
from smithy_core.schemas import Schema, SchemaExtension
from smithy_core.serializers import MapSerializer, ShapeSerializer
from smithy_core.traits import (
    XMLAttributeTrait,
    XMLFlattenedTrait,
    XMLNamespaceTrait,
)
from smithy_core.utils import serialize_float

from ..settings import XMLSettings
from .schema_extensions import XML_MEMBER_EXTENSION
from .traits import direct_trait, member_xml_name, root_xml_name


class XMLShapeSerializer(ShapeSerializer):
    """Serializes a top-level shape as an XML document.

    The root element is named by the shape's ``@xmlName`` or shape name and carries
    the shape's ``@xmlNamespace``, falling back to the codec's default namespace.
    The document is written to the sink when the root element closes.
    """

    def __init__(self, sink: BytesWriter, settings: XMLSettings) -> None:
        self._sink = sink
        self._ctx = _Context(settings)

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        start, end = self._root(schema)
        return _StructWriter(self._ctx, start, end, self._sink)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        raise SerializationError("XML documents must have a structure or union root.")

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        raise SerializationError("XML documents must have a structure or union root.")

    def write_null(self, schema: Schema) -> None:
        pass

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self._write_root_text(schema, "true" if value else "false")

    def write_integer(self, schema: Schema, value: int) -> None:
        self._write_root_text(schema, str(value))

    def write_float(self, schema: Schema, value: float) -> None:
        self._write_root_text(schema, serialize_float(value))

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        self._write_root_text(schema, serialize_float(value))

    def write_string(self, schema: Schema, value: str) -> None:
        self._write_root_text(schema, value)

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self._write_root_text(schema, b64encode(value).decode("ascii"))

    def write_timestamp(self, schema: Schema, value: datetime.datetime) -> None:
        self._write_root_text(schema, self._ctx.format_timestamp(schema, value))

    def write_document(self, schema: Schema, value: Document) -> None:
        raise SerializationError("XML does not support document types.")

    def _root(self, schema: Schema) -> tuple[str, str]:
        name = root_xml_name(schema)
        namespace = schema.get_trait(XMLNamespaceTrait)
        if namespace is not None:
            xmlns = _xmlns(namespace)
        elif (default := self._ctx.settings.default_namespace) is not None:
            xmlns = f' xmlns="{_escape_attr(default)}"'
        else:
            xmlns = ""
        return f"<{name}{xmlns}", f"</{name}>"

    def _write_root_text(self, schema: Schema, text: str) -> None:
        start, end = self._root(schema)
        self._sink.write(f"{start}>{_escape_text(text)}{end}".encode())


_TEXT_SPECIALS = re.compile("[&<>\r\n\u0085\u2028]")


def _escape_text(value: str) -> str:
    # End-of-line characters are encoded so XML end-of-line normalization keeps them.
    if _TEXT_SPECIALS.search(value) is None:
        return value
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\r", "&#xD;")
        .replace("\n", "&#xA;")
        .replace("\u0085", "&#x85;")
        .replace("\u2028", "&#x2028;")
    )


def _escape_attr(value: str) -> str:
    return _escape_text(value).replace('"', "&quot;").replace("\t", "&#x9;")


def _xmlns(trait: XMLNamespaceTrait | None) -> str:
    if trait is None:
        return ""
    if trait.prefix:
        return f' xmlns:{trait.prefix}="{_escape_attr(trait.uri)}"'
    return f' xmlns="{_escape_attr(trait.uri)}"'


class _Element(NamedTuple):
    """Precomputed XML rendering of a member schema."""

    start: str
    """The unterminated start tag, e.g. ``<name xmlns="..."``."""

    end: str
    """The end tag, e.g. ``</name>``."""

    name: str
    is_attribute: bool
    is_flattened: bool


def _member_element(schema: Schema) -> _Element:
    name = member_xml_name(schema)
    return _Element(
        start=f"<{name}{_xmlns(direct_trait(schema, XMLNamespaceTrait))}",
        end=f"</{name}>",
        name=name,
        is_attribute=XMLAttributeTrait in schema,
        is_flattened=XMLFlattenedTrait in schema,
    )


_ELEMENT_EXTENSION = SchemaExtension(_member_element)
"""The ``_Element`` rendering of a member schema."""


class _Context:
    """State shared by every writer of one serializer."""

    __slots__ = ("parts", "settings")

    def __init__(self, settings: XMLSettings) -> None:
        self.parts: list[str] = []
        self.settings = settings

    def format_timestamp(self, schema: Schema, value: datetime.datetime) -> str:
        format = self.settings.default_timestamp_format
        if self.settings.use_timestamp_format:
            modeled = schema.get_extension(XML_MEMBER_EXTENSION).timestamp_format
            if modeled is not None:
                format = modeled
        return str(format.serialize(value))


class _ValueWriter(ShapeSerializer):
    """Base writer for values nested inside some element.

    Subclasses decide which element (``_element``) wraps a nested shape, and
    implement the scalar ``write_*`` methods directly so each value costs one
    element lookup and one append.
    """

    _ctx: _Context

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        element = self._element(schema)
        return _StructWriter(self._ctx, element.start, element.end)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        element = self._element(schema)
        if element.is_flattened:
            # Each item is written as the member's own element, with no wrapper.
            return _ListWriter(self._ctx, element._replace(is_flattened=False), None)
        self._ctx.parts.append(f"{element.start}>")
        item = schema.members["member"].get_extension(_ELEMENT_EXTENSION)
        return _ListWriter(self._ctx, item, element.end)

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        element = self._element(schema)
        if element.is_flattened:
            return _MapWriter(self._ctx, schema, element.start, element.end, None)
        self._ctx.parts.append(f"{element.start}>")
        return _MapWriter(self._ctx, schema, "<entry", "</entry>", element.end)

    def write_null(self, schema: Schema) -> None:
        pass

    def write_document(self, schema: Schema, value: Document) -> None:
        raise SerializationError("XML does not support document types.")

    def _element(self, schema: Schema) -> _Element: ...


class _StructWriter(_ValueWriter):
    """Writes the members of a structure or union inside its element."""

    def __init__(
        self,
        ctx: _Context,
        start: str,
        end: str,
        sink: BytesWriter | None = None,
    ) -> None:
        self._ctx = ctx
        self._append = ctx.parts.append
        self._start = start
        self._end = end
        self._sink = sink
        self._attributes = ""
        self._slot = len(ctx.parts)
        # Reserve the start tag's position; it is completed once all attributes
        # have been seen.
        ctx.parts.append("")

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            return
        parts = self._ctx.parts
        parts[self._slot] = f"{self._start}{self._attributes}>"
        parts.append(self._end)
        if self._sink is not None:
            self._sink.write("".join(parts).encode("utf-8"))
            parts.clear()

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self._write_plain(schema, "true" if value else "false")

    def write_integer(self, schema: Schema, value: int) -> None:
        e = schema.get_extension(_ELEMENT_EXTENSION)
        if e.is_attribute:
            self._attributes += f' {e.name}="{value}"'
        else:
            self._append(f"{e.start}>{value}{e.end}")

    def write_float(self, schema: Schema, value: float) -> None:
        self._write_plain(schema, serialize_float(value))

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        self._write_plain(schema, serialize_float(value))

    def write_string(self, schema: Schema, value: str) -> None:
        e = schema.get_extension(_ELEMENT_EXTENSION)
        if e.is_attribute:
            self._attributes += f' {e.name}="{_escape_attr(value)}"'
        elif _TEXT_SPECIALS.search(value) is None:
            self._append(f"{e.start}>{value}{e.end}")
        else:
            self._append(f"{e.start}>{_escape_text(value)}{e.end}")

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self._write_plain(schema, b64encode(value).decode("ascii"))

    def write_timestamp(self, schema: Schema, value: datetime.datetime) -> None:
        self._write_plain(schema, self._ctx.format_timestamp(schema, value))

    def _element(self, schema: Schema) -> _Element:
        return schema.get_extension(_ELEMENT_EXTENSION)

    def _write_plain(self, schema: Schema, text: str) -> None:
        """Write text that has no character XML escapes."""
        e = schema.get_extension(_ELEMENT_EXTENSION)
        if e.is_attribute:
            self._attributes += f' {e.name}="{text}"'
        else:
            self._append(f"{e.start}>{text}{e.end}")


class _ListWriter(_ValueWriter):
    """Writes every list item as the same element."""

    def __init__(self, ctx: _Context, item: _Element, end: str | None) -> None:
        self._ctx = ctx
        self._append = ctx.parts.append
        self._item = item
        self._item_start = f"{item.start}>"
        self._item_end = item.end
        self._end = end

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is None and self._end is not None:
            self._ctx.parts.append(self._end)

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self._append(
            f"{self._item_start}{'true' if value else 'false'}{self._item_end}"
        )

    def write_integer(self, schema: Schema, value: int) -> None:
        self._append(f"{self._item_start}{value}{self._item_end}")

    def write_float(self, schema: Schema, value: float) -> None:
        self._append(f"{self._item_start}{serialize_float(value)}{self._item_end}")

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        self._append(f"{self._item_start}{serialize_float(value)}{self._item_end}")

    def write_string(self, schema: Schema, value: str) -> None:
        if _TEXT_SPECIALS.search(value) is not None:
            value = _escape_text(value)
        self._append(f"{self._item_start}{value}{self._item_end}")

    def write_blob(self, schema: Schema, value: bytes) -> None:
        text = b64encode(value).decode("ascii")
        self._append(f"{self._item_start}{text}{self._item_end}")

    def write_timestamp(self, schema: Schema, value: datetime.datetime) -> None:
        text = self._ctx.format_timestamp(schema, value)
        self._append(f"{self._item_start}{text}{self._item_end}")

    def _element(self, schema: Schema) -> _Element:
        return self._item


class _MapWriter(MapSerializer):
    """Writes map entries as ``<entry><key>..</key><value>..</value></entry>``.

    Flattened maps use the member's element in place of ``entry`` and omit the
    wrapping element.
    """

    def __init__(
        self,
        ctx: _Context,
        schema: Schema,
        entry_start: str,
        entry_end: str,
        end: str | None,
    ) -> None:
        self._ctx = ctx
        self._entry_start = f"{entry_start}>"
        self._entry_end = entry_end
        self._end = end
        key = schema.members["key"].get_extension(_ELEMENT_EXTENSION)
        self._key_start = f"{key.start}>"
        self._key_end = key.end
        self._value_writer = _ListWriter(
            ctx, schema.members["value"].get_extension(_ELEMENT_EXTENSION), None
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is None and self._end is not None:
            self._ctx.parts.append(self._end)

    def entry(self, key: str, value_writer: Callable[[ShapeSerializer], None]) -> None:
        parts = self._ctx.parts
        parts.append(
            f"{self._entry_start}{self._key_start}{_escape_text(key)}{self._key_end}"
        )
        value_writer(self._value_writer)
        parts.append(self._entry_end)
