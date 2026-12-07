#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0

import datetime
from base64 import b64decode
from collections.abc import Callable, Iterable
from decimal import Decimal
from xml.etree.ElementTree import Element

from smithy_core.deserializers import ShapeDeserializer, SpecificShapeDeserializer
from smithy_core.documents import Document
from smithy_core.exceptions import SmithyError
from smithy_core.schemas import Schema

from ..settings import XMLSettings
from .schema_extensions import (
    XML_MAP_EXTENSION,
    XML_MEMBER_EXTENSION,
    XML_STRUCT_EXTENSION,
)


class XMLParseError(SmithyError):
    def __init__(self, message: str) -> None:
        super().__init__(f"Error parsing XML: {message}")


class XMLShapeDeserializer(ShapeDeserializer):
    """Deserializer backed by a fully materialized ElementTree value."""

    def __init__(
        self,
        settings: XMLSettings,
        root: Element,
        wrapper_elements: tuple[str, ...] = (),
        *,
        elements: tuple[Element, ...] | None = None,
    ) -> None:
        self._settings = settings
        self._elements = elements
        self._from_wrapper = bool(wrapper_elements)

        current = root
        for index, wrapper in enumerate(wrapper_elements):
            _validate_element_name(wrapper, current)
            if index < len(wrapper_elements) - 1:
                child = next(iter(current), None)
                if child is None:
                    raise XMLParseError(
                        f"Expected wrapper element '{wrapper_elements[index + 1]}'"
                    )
                current = child
        self._element = current

    def is_null(self) -> bool:
        return False

    def read_null(self) -> None:
        return None

    def read_boolean(self, schema: Schema) -> bool:
        text = self._read_text()
        match text:
            case "true":
                return True
            case "false":
                return False
            case _:
                raise XMLParseError(f"Expected 'true' or 'false', got '{text}'")

    def read_blob(self, schema: Schema) -> bytes:
        return b64decode(self._read_text())

    def read_integer(self, schema: Schema) -> int:
        return int(self._read_text())

    def read_float(self, schema: Schema) -> float:
        return _parse_xml_float(self._read_text())

    def read_big_decimal(self, schema: Schema) -> Decimal:
        return Decimal(self._read_text())

    def read_string(self, schema: Schema) -> str:
        return self._read_text()

    def read_document(self, schema: Schema) -> Document:
        raise NotImplementedError("XML does not support document types")

    def read_timestamp(self, schema: Schema) -> datetime.datetime:
        format = self._settings.default_timestamp_format
        if self._settings.use_timestamp_format:
            modeled = schema.get_extension(XML_MEMBER_EXTENSION).timestamp_format
            if modeled is not None:
                format = modeled
        return format.deserialize(self._read_text())

    def read_struct(
        self,
        schema: Schema,
        consumer: Callable[[Schema, ShapeDeserializer], None],
    ) -> None:
        element = self._element
        info = schema.get_extension(XML_STRUCT_EXTENSION)

        if info.attributes and not self._from_wrapper:
            attrib = {
                _local_name(name): value for name, value in element.attrib.items()
            }
            for name, member_schema in info.attributes:
                if (value := attrib.get(name)) is not None:
                    consumer(
                        member_schema, _AttributeDeserializer(value, self._settings)
                    )

        elements_get = info.elements.get
        flattened_names = info.flattened
        flattened: dict[str, list[Element]] = {}
        settings = self._settings
        for child in element:
            tag = child.tag
            name = tag if tag[0] != "{" else tag.split("}", 1)[1]
            member_schema = elements_get(name)
            if member_schema is None:
                continue
            if name in flattened_names:
                flattened.setdefault(name, []).append(child)
            else:
                consumer(member_schema, _child(settings, child, None))

        for name, elements in flattened.items():
            consumer(
                info.elements[name], _child(settings, elements[0], tuple(elements))
            )

    def read_list(
        self,
        schema: Schema,
        consumer: Callable[[ShapeDeserializer], None],
    ) -> None:
        elements: Iterable[Element]
        if schema.get_extension(XML_MEMBER_EXTENSION).flattened:
            elements = self._elements or (self._element,)
        else:
            elements = self._element

        settings = self._settings
        for element in elements:
            consumer(_child(settings, element, None))

    def read_map(
        self,
        schema: Schema,
        consumer: Callable[[str, ShapeDeserializer], None],
    ) -> None:
        names = schema.get_extension(XML_MAP_EXTENSION)
        key_tag = names.key_name
        value_tag = names.value_name
        entries: Iterable[Element]
        if schema.get_extension(XML_MEMBER_EXTENSION).flattened:
            entries = self._elements or (self._element,)
        else:
            entries = self._element

        for entry in entries:
            self._read_map_entry(entry, key_tag, value_tag, consumer)

    def _read_map_entry(
        self,
        entry: Element,
        key_tag: str,
        value_tag: str,
        consumer: Callable[[str, ShapeDeserializer], None],
    ) -> None:
        key: str | None = None
        for child in entry:
            name = _local_name(child.tag)
            if name == key_tag:
                key = child.text or ""
            elif name == value_tag:
                if key is None:
                    raise XMLParseError(
                        "Map key element must appear before value element"
                    )
                consumer(key, _child(self._settings, child, None))

    def _read_text(self) -> str:
        return self._element.text or ""


def _child(
    settings: XMLSettings, element: Element, elements: tuple[Element, ...] | None
) -> XMLShapeDeserializer:
    # A member's deserializer has no wrapper elements to validate, so skip __init__.
    child = XMLShapeDeserializer.__new__(XMLShapeDeserializer)
    child._settings = settings  # pyright: ignore[reportPrivateUsage]
    child._elements = elements  # pyright: ignore[reportPrivateUsage]
    child._from_wrapper = False  # pyright: ignore[reportPrivateUsage]
    child._element = element  # pyright: ignore[reportPrivateUsage]
    return child


def _local_name(tag: str) -> str:
    """Strip namespace URI from an element tag: {uri}local -> local."""
    if tag.startswith("{"):
        return tag.split("}", 1)[1]
    return tag


def _validate_element_name(expected: str, elem: Element) -> None:
    """Raise XMLParseError if the element's local name doesn't match expected."""
    found = _local_name(elem.tag)
    if found != expected:
        raise XMLParseError(f"Expected element '{expected}', got '{found}'")


def _parse_xml_float(text: str) -> float:
    """Parse an XML float string, handling NaN and Infinity."""
    match text:
        case "NaN":
            return float("nan")
        case "Infinity":
            return float("inf")
        case "-Infinity":
            return float("-inf")
        case _:
            return float(text)


class _AttributeDeserializer(SpecificShapeDeserializer):
    """Deserializer for a value extracted from an XML attribute string."""

    def __init__(self, value: str, settings: XMLSettings) -> None:
        self._value = value
        self._settings = settings

    def read_string(self, schema: Schema) -> str:
        return self._value

    def read_boolean(self, schema: Schema) -> bool:
        match self._value:
            case "true":
                return True
            case "false":
                return False
            case _:
                raise XMLParseError(f"Expected 'true' or 'false', got '{self._value}'")

    def read_byte(self, schema: Schema) -> int:
        return self.read_integer(schema)

    def read_short(self, schema: Schema) -> int:
        return self.read_integer(schema)

    def read_integer(self, schema: Schema) -> int:
        return int(self._value)

    def read_long(self, schema: Schema) -> int:
        return self.read_integer(schema)

    def read_big_integer(self, schema: Schema) -> int:
        return self.read_integer(schema)

    def read_float(self, schema: Schema) -> float:
        return _parse_xml_float(self._value)

    def read_double(self, schema: Schema) -> float:
        return self.read_float(schema)

    def read_big_decimal(self, schema: Schema) -> Decimal:
        return Decimal(self._value)

    def read_timestamp(self, schema: Schema) -> datetime.datetime:
        format = self._settings.default_timestamp_format
        if self._settings.use_timestamp_format:
            modeled = schema.get_extension(XML_MEMBER_EXTENSION).timestamp_format
            if modeled is not None:
                format = modeled

        return format.deserialize(self._value)
