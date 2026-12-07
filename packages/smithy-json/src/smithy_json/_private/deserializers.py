# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import datetime
import json
from base64 import b64decode
from collections.abc import Callable
from decimal import Decimal

from smithy_core.deserializers import ShapeDeserializer
from smithy_core.documents import Document
from smithy_core.interfaces import BytesReader
from smithy_core.schemas import Schema
from smithy_core.shapes import ShapeType
from smithy_core.traits import TimestampFormatTrait
from smithy_core.types import TimestampFormat

from ..settings import JSONSettings
from . import (
    JSONValue,
    JSONValueError,
    parse_big_decimal_string,
    parse_big_integer_string,
)
from .schema_extensions import JSON_NAME_MEMBERS, MEMBER_NAME_MEMBERS


class JSONShapeDeserializer(ShapeDeserializer):
    """Deserializes Smithy shapes from a fully materialized JSON value."""

    def __init__(self, source: bytes | BytesReader, settings: JSONSettings) -> None:
        if isinstance(source, bytes):
            self._value: JSONValue = json.loads(
                source,
                parse_float=Decimal,
                parse_constant=_reject_constant,
            )
        else:
            self._value = json.load(
                source,
                parse_float=Decimal,
                parse_constant=_reject_constant,
            )

        self._settings = settings
        self._members = (
            JSON_NAME_MEMBERS if settings.use_json_name else MEMBER_NAME_MEMBERS
        )

    def is_null(self) -> bool:
        return self._value is None

    def read_null(self) -> None:
        if self._value is not None:
            raise JSONValueError("null", self._value)

    def read_boolean(self, schema: Schema) -> bool:
        if not isinstance(self._value, bool):
            raise JSONValueError("boolean", self._value)
        return self._value

    def read_blob(self, schema: Schema) -> bytes:
        value = self._value
        if type(value) is not str:
            raise JSONValueError("string", value)
        return b64decode(value)

    def read_integer(self, schema: Schema) -> int:
        value = self._value
        # Exact types are enough: json.loads makes no subclasses, and a bool is
        # not an exact int.
        if type(value) is not int:
            raise JSONValueError("number", value)
        return value

    def read_float(self, schema: Schema) -> float:
        value = self._value
        if type(value) is Decimal:
            return float(value)
        if type(value) is int:
            return value
        if type(value) is str and value in _NON_FINITE:
            return float(value)
        raise JSONValueError("number", value)

    def read_big_integer(self, schema: Schema) -> int:
        if self._settings.arbitrary_precision_as_string:
            return parse_big_integer_string(self._value)
        return self.read_integer(schema)

    def read_big_decimal(self, schema: Schema) -> Decimal:
        if self._settings.arbitrary_precision_as_string:
            return parse_big_decimal_string(self._value)
        value = self._value
        if type(value) is Decimal:
            return value
        if type(value) is int or (type(value) is str and value in _NON_FINITE):
            return Decimal(value)
        raise JSONValueError("number", value)

    def read_string(self, schema: Schema) -> str:
        value = self._value
        if type(value) is not str:
            raise JSONValueError("string", value)
        return value

    def read_document(self, schema: Schema) -> Document:
        return self._settings.document_class(
            value=self._value,
            schema=schema,
            settings=self._settings,
        )

    def read_timestamp(self, schema: Schema) -> datetime.datetime:
        format = self._settings.default_timestamp_format
        if self._settings.use_timestamp_format:
            if format_trait := schema.get_trait(TimestampFormatTrait):
                format = format_trait.format

        match format:
            case TimestampFormat.EPOCH_SECONDS:
                return format.deserialize(self.read_float(schema=schema))
            case _:
                return format.deserialize(self.read_string(schema=schema))

    def read_struct(
        self,
        schema: Schema,
        consumer: Callable[[Schema, ShapeDeserializer], None],
    ) -> None:
        value = self._value
        if not isinstance(value, dict):
            raise JSONValueError("object", value)

        members = schema.get_extension(self._members).get
        try:
            for key, member_value in value.items():
                member = members(key)
                if member is None:
                    continue
                if member_value is None and member.shape_type is not ShapeType.DOCUMENT:
                    continue
                self._value = member_value
                consumer(member, self)
        finally:
            self._value = value

    def read_list(
        self,
        schema: Schema,
        consumer: Callable[[ShapeDeserializer], None],
    ) -> None:
        value = self._value
        if not isinstance(value, list):
            raise JSONValueError("array", value)

        try:
            for member_value in value:
                self._value = member_value
                consumer(self)
        finally:
            self._value = value

    def read_map(
        self,
        schema: Schema,
        consumer: Callable[[str, ShapeDeserializer], None],
    ) -> None:
        value = self._value
        if not isinstance(value, dict):
            raise JSONValueError("object", value)

        try:
            for key, member_value in value.items():
                self._value = member_value
                consumer(key, self)
        finally:
            self._value = value


_NON_FINITE = frozenset(("Infinity", "-Infinity", "NaN"))
"""The strings that encode non-finite numbers."""


def _reject_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")
