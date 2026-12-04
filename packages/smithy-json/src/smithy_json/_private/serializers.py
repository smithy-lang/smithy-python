#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""JSON shape serializer.

Output is accumulated as string fragments in one shared list and encoded once when
the outermost structure, list or map closes. Every value written inside a container
ends with a comma, and a container drops the trailing comma of its last value when
it closes.
"""

from base64 import b64encode
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from json.encoder import encode_basestring
from types import TracebackType
from typing import Self

from smithy_core.documents import Document
from smithy_core.exceptions import SerializationError
from smithy_core.interfaces import BytesWriter
from smithy_core.schemas import Schema
from smithy_core.serializers import MapSerializer, ShapeSerializer
from smithy_core.shapes import ShapeType
from smithy_core.traits import TimestampFormatTrait

from ..settings import JSONSettings
from . import Flushable
from .schema_extensions import JSON_NAME_KEY, MEMBER_NAME_KEY

_INF: float = float("inf")
_NEG_INF: float = float("-inf")


class JSONShapeSerializer(ShapeSerializer):
    """Serializes a top-level value as a JSON document.

    Scalars are written to the sink immediately. A structure, list or map is
    written to the sink when it closes.
    """

    def __init__(self, sink: BytesWriter, settings: JSONSettings) -> None:
        self._sink = sink
        self._settings = settings
        self._ctx = _Context(settings)

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        self._ctx.parts.append("{")
        return _StructWriter(self._ctx, "}", self._sink)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        self._ctx.parts.append("[")
        return _ListWriter(self._ctx, "]", self._sink)

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        self._ctx.parts.append("{")
        return _MapWriter(self._ctx, "}", self._sink)

    def write_null(self, schema: Schema) -> None:
        self._sink.write(b"null")

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self._sink.write(b"true" if value else b"false")

    def write_integer(self, schema: Schema, value: int) -> None:
        # int() unwraps IntEnum members; otherwise str would emit "MyEnum.A".
        self._sink.write(str(int(value)).encode("utf-8"))

    def write_float(self, schema: Schema, value: float) -> None:
        self._sink.write(_float_text(value).encode("utf-8"))

    def write_big_integer(self, schema: Schema, value: int) -> None:
        text = _big_integer_text(self._settings, schema, value)
        self._sink.write(text.encode("utf-8"))

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        text = _big_decimal_text(self._settings, schema, value)
        self._sink.write(text.encode("utf-8"))

    def write_string(self, schema: Schema, value: str) -> None:
        self._sink.write(encode_basestring(value).encode("utf-8"))

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self._sink.write(_blob_text(value).encode("utf-8"))

    def write_timestamp(self, schema: Schema, value: datetime) -> None:
        text = _timestamp_text(self._settings, schema, value)
        self._sink.write(text.encode("utf-8"))

    def write_document(self, schema: Schema, value: Document) -> None:
        value.serialize_contents(self)

    def flush(self) -> None:
        if isinstance(self._sink, Flushable):
            self._sink.flush()


class _Context:
    """State shared by every writer of one serializer."""

    __slots__ = ("items", "key", "parts", "settings")

    def __init__(self, settings: JSONSettings) -> None:
        self.parts: list[str] = []
        self.settings = settings
        self.key = JSON_NAME_KEY if settings.use_json_name else MEMBER_NAME_KEY
        self.items = _ItemWriter(self)


def _float_text(value: float | Decimal) -> str:
    if value != value:
        return '"NaN"'
    if value == _INF:
        return '"Infinity"'
    if value == _NEG_INF:
        return '"-Infinity"'
    if isinstance(value, Decimal):
        return str(value.normalize())
    return repr(value)


def _blob_text(value: bytes) -> str:
    return f'"{b64encode(value).decode("ascii")}"'


def _big_integer_text(settings: JSONSettings, schema: Schema, value: int) -> str:
    # The shape_type guard keeps untyped document numbers as JSON numbers.
    if (
        settings.arbitrary_precision_as_string
        and schema.shape_type is ShapeType.BIG_INTEGER
    ):
        return f'"{int(value)}"'
    return str(int(value))


def _big_decimal_text(settings: JSONSettings, schema: Schema, value: Decimal) -> str:
    # The shape_type guard keeps untyped document numbers as JSON numbers.
    if (
        settings.arbitrary_precision_as_string
        and schema.shape_type is ShapeType.BIG_DECIMAL
    ):
        if not value.is_finite():
            raise SerializationError(
                "bigDecimal values must be finite to serialize as a string, "
                f"got {value}"
            )
        # str() preserves the caller's precision; don't normalize().
        return f'"{value}"'
    return _float_text(value)


def _timestamp_text(settings: JSONSettings, schema: Schema, value: datetime) -> str:
    format = settings.default_timestamp_format
    if settings.use_timestamp_format:
        if format_trait := schema.get_trait(TimestampFormatTrait):
            format = format_trait.format
    serialized = format.serialize(value)
    if isinstance(serialized, str):
        return encode_basestring(serialized)
    return _float_text(serialized)


class _Container:
    """Closes a structure, list or map, writing the document if it is outermost."""

    _ctx: _Context
    _close: str
    _sink: BytesWriter | None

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
        last = parts[-1]
        if last[-1] == ",":
            parts[-1] = last[:-1]
        parts.append(self._close)
        if self._sink is not None:
            self._sink.write("".join(parts).encode("utf-8"))
            parts.clear()


class _ItemWriter(ShapeSerializer):
    """Writes each value as one comma-terminated item of the enclosing container."""

    def __init__(self, ctx: _Context) -> None:
        self._ctx = ctx
        self._append = ctx.parts.append

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        self._append("{")
        return _StructWriter(self._ctx, "},", None)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        self._append("[")
        return _ListWriter(self._ctx, "],", None)

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        self._append("{")
        return _MapWriter(self._ctx, "},", None)

    def write_null(self, schema: Schema) -> None:
        self._append("null,")

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self._append("true," if value else "false,")

    def write_integer(self, schema: Schema, value: int) -> None:
        self._append(f"{int(value)},")

    def write_float(self, schema: Schema, value: float) -> None:
        self._append(f"{_float_text(value)},")

    def write_big_integer(self, schema: Schema, value: int) -> None:
        self._append(f"{_big_integer_text(self._ctx.settings, schema, value)},")

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        self._append(f"{_big_decimal_text(self._ctx.settings, schema, value)},")

    def write_string(self, schema: Schema, value: str) -> None:
        self._append(f"{encode_basestring(value)},")

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self._append(f"{_blob_text(value)},")

    def write_timestamp(self, schema: Schema, value: datetime) -> None:
        self._append(f"{_timestamp_text(self._ctx.settings, schema, value)},")

    def write_document(self, schema: Schema, value: Document) -> None:
        value.serialize_contents(self)


class _ListWriter(_Container, _ItemWriter):
    """Writes the items of a list."""

    def __init__(self, ctx: _Context, close: str, sink: BytesWriter | None) -> None:
        super().__init__(ctx)
        self._close = close
        self._sink = sink


class _StructWriter(_Container, ShapeSerializer):
    """Writes each value as a comma-terminated member of a structure or union."""

    def __init__(self, ctx: _Context, close: str, sink: BytesWriter | None) -> None:
        self._ctx = ctx
        self._append = ctx.parts.append
        self._key = ctx.key
        self._close = close
        self._sink = sink

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        self._append(f"{schema.get_extension(self._key)}{{")
        return _StructWriter(self._ctx, "},", None)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        self._append(f"{schema.get_extension(self._key)}[")
        return _ListWriter(self._ctx, "],", None)

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        self._append(f"{schema.get_extension(self._key)}{{")
        return _MapWriter(self._ctx, "},", None)

    def write_null(self, schema: Schema) -> None:
        self._append(f"{schema.get_extension(self._key)}null,")

    def write_boolean(self, schema: Schema, value: bool) -> None:
        text = "true," if value else "false,"
        self._append(f"{schema.get_extension(self._key)}{text}")

    def write_integer(self, schema: Schema, value: int) -> None:
        self._append(f"{schema.get_extension(self._key)}{int(value)},")

    def write_float(self, schema: Schema, value: float) -> None:
        self._append(f"{schema.get_extension(self._key)}{_float_text(value)},")

    def write_big_integer(self, schema: Schema, value: int) -> None:
        text = _big_integer_text(self._ctx.settings, schema, value)
        self._append(f"{schema.get_extension(self._key)}{text},")

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        text = _big_decimal_text(self._ctx.settings, schema, value)
        self._append(f"{schema.get_extension(self._key)}{text},")

    def write_string(self, schema: Schema, value: str) -> None:
        self._append(f"{schema.get_extension(self._key)}{encode_basestring(value)},")

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self._append(f"{schema.get_extension(self._key)}{_blob_text(value)},")

    def write_timestamp(self, schema: Schema, value: datetime) -> None:
        text = _timestamp_text(self._ctx.settings, schema, value)
        self._append(f"{schema.get_extension(self._key)}{text},")

    def write_document(self, schema: Schema, value: Document) -> None:
        self._append(schema.get_extension(self._key))
        value.serialize_contents(self._ctx.items)


class _MapWriter(_Container, MapSerializer):
    """Writes the entries of a map."""

    def __init__(self, ctx: _Context, close: str, sink: BytesWriter | None) -> None:
        self._ctx = ctx
        self._append = ctx.parts.append
        self._close = close
        self._sink = sink

    def entry(self, key: str, value_writer: Callable[[ShapeSerializer], None]) -> None:
        self._append(f"{encode_basestring(key)}:")
        value_writer(self._ctx.items)
