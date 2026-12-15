#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0

import re
from base64 import b64encode
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from types import TracebackType
from typing import ClassVar, Self
from urllib.parse import quote

from smithy_core.documents import Document
from smithy_core.exceptions import SerializationError
from smithy_core.interfaces import BytesWriter
from smithy_core.schemas import Schema, SchemaExtension
from smithy_core.serializers import MapSerializer, ShapeSerializer
from smithy_core.types import TimestampFormat
from smithy_core.utils import serialize_float

from .schema_extensions import EC2_QUERY_KEY, FLATTENED, QUERY_KEY, TIMESTAMP_FORMAT


class QueryShapeSerializer(ShapeSerializer):
    """Serializes Smithy shapes into AWS Query form parameters.

    Tracks a dotted key path and accumulates ``(key, value)`` pairs in a
    shared buffer. Struct/list/map serializers create children that extend the
    path, and primitives append terminal values at the current path. ``flush``
    emits the buffered pairs as the query payload.
    """

    key_extension: ClassVar[SchemaExtension[str]] = QUERY_KEY
    """The extension that resolves a member's key segment."""

    _flatten_lists: ClassVar[bool] = False
    """Whether every list is flattened, regardless of ``@xmlFlattened``."""

    _mark_empty_lists: ClassVar[bool] = True
    """Whether an empty list is written as its key with an empty value."""

    def __init__(
        self,
        *,
        sink: BytesWriter,
        action: str | None = None,
        version: str | None = None,
        path: tuple[str, ...] = (),
        params: list[tuple[str, str]] | None = None,
        default_timestamp_format: TimestampFormat = TimestampFormat.DATE_TIME,
    ) -> None:
        self._sink = sink
        self._action = action
        self._version = version
        self.prefix = ".".join(path)
        self.params = [] if params is None else params
        self._default_timestamp_format = default_timestamp_format

    def child(self, *segments: str) -> "QueryShapeSerializer":
        return self.at(".".join((self.prefix, *segments) if self.prefix else segments))

    def append(self, value: str) -> None:
        if not self.prefix:
            raise SerializationError(
                "Unable to serialize AWS Query value without a key path."
            )
        self.params.append((self.prefix, value))

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        return _StructWriter(self)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        if size == 0 and self._mark_empty_lists:
            self.append("")
        if self._flatten_lists or schema.get_extension(FLATTENED):
            return _ListWriter(self, self.prefix)
        item = schema.members["member"].get_extension(self.key_extension)
        return _ListWriter(self, f"{self.prefix}.{item}" if self.prefix else item)

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        return _MapWriter(self, schema)

    def write_null(self, schema: Schema) -> None:
        return None

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self.append("true" if value else "false")

    def write_integer(self, schema: Schema, value: int) -> None:
        self.append(str(value))

    def write_float(self, schema: Schema, value: float) -> None:
        self.append(serialize_float(value))

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        self.append(serialize_float(value))

    def write_string(self, schema: Schema, value: str) -> None:
        self.append(value)

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self.append(b64encode(value).decode("utf-8"))

    def write_timestamp(self, schema: Schema, value: datetime) -> None:
        self.append(self.format_timestamp(schema, value))

    def write_document(self, schema: Schema, value: Document) -> None:
        raise SerializationError("Query protocols do not support document types.")

    def flush(self) -> None:
        serialized: list[tuple[str, str]] = []
        if self._action is not None and self._version is not None:
            serialized.extend(
                [
                    ("Action", self._action),
                    ("Version", self._version),
                ]
            )
        serialized.extend(self.params)
        body = "&".join(
            f"{_percent_encode_query(key)}={_percent_encode_query(value)}"
            for key, value in serialized
        ).encode("utf-8")
        self._sink.write(body)

    def at(self, prefix: str) -> "QueryShapeSerializer":
        """Create a serializer of the same kind that writes at ``prefix``.

        :param prefix: The full dotted key path of the new serializer.
        """
        child = type(self)(
            sink=self._sink,
            params=self.params,
            default_timestamp_format=self._default_timestamp_format,
        )
        child.prefix = prefix
        return child

    def format_timestamp(self, schema: Schema, value: datetime) -> str:
        """Format a timestamp with its modeled format, or the default format.

        :param schema: The timestamp schema.
        :param value: The timestamp to format.
        """
        format = (
            schema.get_extension(TIMESTAMP_FORMAT) or self._default_timestamp_format
        )
        return str(format.serialize(value))


class Ec2QueryShapeSerializer(QueryShapeSerializer):
    """Serializes Smithy shapes into AWS EC2 Query form parameters.

    Differs from :class:`QueryShapeSerializer` in key resolution (``@ec2QueryName``,
    else capitalized ``@xmlName``, else the capitalized member name) and in that lists
    are always flattened, and omitted when empty.
    """

    key_extension = EC2_QUERY_KEY
    _flatten_lists = True
    _mark_empty_lists = False

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        raise SerializationError("The ec2Query protocol does not support maps.")


class _ValueWriter(ShapeSerializer):
    """Writes each value as one ``(key, value)`` pair, with the key from ``_next``."""

    _parent: QueryShapeSerializer
    _append: Callable[[tuple[str, str]], None]

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        pass

    def begin_struct(self, schema: Schema) -> "_StructWriter":
        return self._parent.at(self._next(schema)).begin_struct(schema)

    def begin_list(self, schema: Schema, size: int) -> "_ListWriter":
        return self._parent.at(self._next(schema)).begin_list(schema, size)

    def begin_map(self, schema: Schema, size: int) -> "_MapWriter":
        return self._parent.at(self._next(schema)).begin_map(schema, size)

    def write_null(self, schema: Schema) -> None:
        self._next(schema)

    def write_boolean(self, schema: Schema, value: bool) -> None:
        self._append((self._next(schema), "true" if value else "false"))

    def write_integer(self, schema: Schema, value: int) -> None:
        self._append((self._next(schema), str(value)))

    def write_float(self, schema: Schema, value: float) -> None:
        self._append((self._next(schema), serialize_float(value)))

    def write_big_decimal(self, schema: Schema, value: Decimal) -> None:
        self._append((self._next(schema), serialize_float(value)))

    def write_string(self, schema: Schema, value: str) -> None:
        self._append((self._next(schema), value))

    def write_blob(self, schema: Schema, value: bytes) -> None:
        self._append((self._next(schema), b64encode(value).decode("utf-8")))

    def write_timestamp(self, schema: Schema, value: datetime) -> None:
        text = self._parent.format_timestamp(schema, value)
        self._append((self._next(schema), text))

    def write_document(self, schema: Schema, value: Document) -> None:
        raise SerializationError("Query protocols do not support document types.")

    def _next(self, schema: Schema) -> str: ...


class _StructWriter(_ValueWriter):
    """Writes each member at the parent's path extended by the member's key."""

    def __init__(self, parent: QueryShapeSerializer) -> None:
        self._parent = parent
        self._append = parent.params.append
        self._prefix = f"{parent.prefix}." if parent.prefix else ""
        self._key = parent.key_extension

    def _next(self, schema: Schema) -> str:
        return f"{self._prefix}{schema.get_extension(self._key)}"


class _ListWriter(_ValueWriter):
    """Writes each item at ``<prefix>.<1-based index>``."""

    def __init__(self, parent: QueryShapeSerializer, prefix: str) -> None:
        self._parent = parent
        self._append = parent.params.append
        self._prefix = f"{prefix}." if prefix else ""
        self._index = 0

    def _next(self, schema: Schema) -> str:
        self._index += 1
        return f"{self._prefix}{self._index}"


class _MapWriter(MapSerializer):
    """Serializes map entries as indexed key and value query paths.

    Each entry increments a 1-based index, uses ``entry.<index>`` (or
    ``<index>`` when flattened), writes the key at ``...<keyName>``, and
    serializes the value at ``...<valueName>``.
    """

    def __init__(self, parent: QueryShapeSerializer, schema: Schema) -> None:
        self._parent = parent
        self._append = parent.params.append
        prefix = f"{parent.prefix}." if parent.prefix else ""
        self._prefix = prefix if schema.get_extension(FLATTENED) else f"{prefix}entry."
        self._key_name = schema.members["key"].get_extension(parent.key_extension)
        self._value_name = schema.members["value"].get_extension(parent.key_extension)
        self._index = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        pass

    def entry(self, key: str, value_writer: Callable[[ShapeSerializer], None]) -> None:
        self._index += 1
        entry = f"{self._prefix}{self._index}"
        self._append((f"{entry}.{self._key_name}", key))
        value_writer(self._parent.at(f"{entry}.{self._value_name}"))


# Characters RFC 3986 leaves unreserved, which percent-encoding never changes.
_UNRESERVED = re.compile(r"[A-Za-z0-9_.~-]*")


def _percent_encode_query(value: str) -> str:
    """Encode a query key or value using RFC 3986 percent-encoding."""
    if _UNRESERVED.fullmatch(value) is not None:
        return value
    return quote(value, safe="-_.~")
