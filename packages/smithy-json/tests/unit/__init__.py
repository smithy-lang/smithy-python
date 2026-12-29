# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Self

from smithy_core.deserializers import ShapeDeserializer
from smithy_core.documents import Document
from smithy_core.prelude import (
    BIG_DECIMAL,
    BIG_INTEGER,
    BLOB,
    BOOLEAN,
    DOCUMENT,
    FLOAT,
    INTEGER,
    STRING,
    TIMESTAMP,
)
from smithy_core.schemas import Schema
from smithy_core.serializers import ShapeSerializer
from smithy_core.shapes import ShapeID, ShapeType
from smithy_core.traits import JSONNameTrait, SparseTrait, TimestampFormatTrait
from smithy_core.types import TimestampFormat
from smithy_json import JSONCodec, JSONDocument


def rpcv2_json_codec(
    default_namespace: str | None = None,
    document_class: type[JSONDocument] = JSONDocument,
) -> JSONCodec:
    """Create a JSONCodec configured for the smithy.protocols#rpcv2Json protocol.

    This mirrors the configuration the RpcV2JSONProtocol uses: member names are used
    as-is, timestamps are always epoch-seconds, and bigInteger/bigDecimal values are
    JSON strings.
    """
    return JSONCodec(
        use_json_name=False,
        use_timestamp_format=False,
        default_timestamp_format=TimestampFormat.EPOCH_SECONDS,
        arbitrary_precision_as_string=True,
        default_namespace=default_namespace,
        document_class=document_class,
    )


STRING_LIST_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#StringList"),
    shape_type=ShapeType.LIST,
    members={
        "member": {
            "target": STRING,
        }
    },
)
STRING_MAP_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#StringMap"),
    shape_type=ShapeType.MAP,
    members={
        "key": {
            "target": STRING,
        },
        "value": {
            "target": STRING,
        },
    },
)
SPARSE_STRING_LIST_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#StringList"),
    shape_type=ShapeType.LIST,
    members={
        "member": {
            "target": STRING,
        }
    },
    traits=[SparseTrait()],
)
SPARSE_STRING_MAP_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#StringMap"),
    shape_type=ShapeType.MAP,
    members={
        "key": {
            "target": STRING,
        },
        "value": {
            "target": STRING,
        },
    },
    traits=[SparseTrait()],
)
SCHEMA: Schema = Schema.collection(
    id=ShapeID("smithy.example#SerdeShape"),
    members={
        "booleanMember": {
            "target": BOOLEAN,
        },
        "integerMember": {
            "target": INTEGER,
        },
        "floatMember": {
            "target": FLOAT,
        },
        "bigDecimalMember": {
            "target": BIG_DECIMAL,
        },
        "stringMember": {
            "target": STRING,
        },
        "jsonNameMember": {
            "target": STRING,
            "traits": [JSONNameTrait("jsonName")],
        },
        "blobMember": {
            "target": BLOB,
        },
        "timestampMember": {
            "target": TIMESTAMP,
        },
        "dateTimeMember": {
            "target": TIMESTAMP,
            "traits": [TimestampFormatTrait("date-time")],
        },
        "httpDateMember": {
            "target": TIMESTAMP,
            "traits": [TimestampFormatTrait("http-date")],
        },
        "epochSecondsMember": {
            "target": TIMESTAMP,
            "traits": [TimestampFormatTrait("epoch-seconds")],
        },
        "documentMember": {
            "target": DOCUMENT,
        },
        "listMember": {
            "target": STRING_LIST_SCHEMA,
        },
        "mapMember": {
            "target": STRING_MAP_SCHEMA,
        },
        "structMember": None,
        "sparseListMember": {
            "target": SPARSE_STRING_LIST_SCHEMA,
        },
        "sparseMapMember": {
            "target": SPARSE_STRING_MAP_SCHEMA,
        },
        "bigIntegerMember": {
            "target": BIG_INTEGER,
        },
    },
)
SCHEMA.members["structMember"] = Schema.member(
    id=SCHEMA.id.with_member("structMember"),
    target=SCHEMA,
    index=14,
)


@dataclass
class SerdeShape:
    boolean_member: bool | None = None
    integer_member: int | None = None
    float_member: float | None = None
    big_decimal_member: Decimal | None = None
    string_member: str | None = None
    json_name_member: str | None = None
    blob_member: bytes | None = None
    timestamp_member: datetime | None = None
    date_time_member: datetime | None = None
    http_date_member: datetime | None = None
    epoch_seconds_member: datetime | None = None
    document_member: Document | None = None
    list_member: list[str] | None = None
    map_member: dict[str, str] | None = None
    struct_member: "SerdeShape | None" = None
    sparse_list_member: list[str | None] | None = None
    sparse_map_member: dict[str, str | None] | None = None
    big_integer_member: int | None = None

    def serialize(self, serializer: ShapeSerializer):
        with serializer.begin_struct(SCHEMA) as s:
            self.serialize_members(s)

    def serialize_members(self, serializer: ShapeSerializer) -> None:
        """Serialize structure members using the given serializer.

        Args:
            serializer: The serializer to write member data to.
        """
        if self.boolean_member is not None:
            serializer.write_boolean(
                SCHEMA.members["booleanMember"], self.boolean_member
            )
        if self.integer_member is not None:
            serializer.write_integer(
                SCHEMA.members["integerMember"], self.integer_member
            )
        if self.float_member is not None:
            serializer.write_float(SCHEMA.members["floatMember"], self.float_member)
        if self.big_decimal_member is not None:
            serializer.write_big_decimal(
                SCHEMA.members["bigDecimalMember"], self.big_decimal_member
            )
        if self.string_member is not None:
            serializer.write_string(SCHEMA.members["stringMember"], self.string_member)
        if self.json_name_member is not None:
            serializer.write_string(
                SCHEMA.members["jsonNameMember"], self.json_name_member
            )
        if self.blob_member is not None:
            serializer.write_blob(SCHEMA.members["blobMember"], self.blob_member)
        if self.timestamp_member is not None:
            serializer.write_timestamp(
                SCHEMA.members["timestampMember"], self.timestamp_member
            )
        if self.date_time_member is not None:
            serializer.write_timestamp(
                SCHEMA.members["dateTimeMember"], self.date_time_member
            )
        if self.http_date_member is not None:
            serializer.write_timestamp(
                SCHEMA.members["httpDateMember"], self.http_date_member
            )
        if self.epoch_seconds_member is not None:
            serializer.write_timestamp(
                SCHEMA.members["epochSecondsMember"], self.epoch_seconds_member
            )
        if self.document_member is not None:
            serializer.write_document(
                SCHEMA.members["documentMember"], self.document_member
            )
        if self.list_member is not None:
            schema = SCHEMA.members["listMember"]
            target_schema = schema.expect_member_target().members["member"]
            with serializer.begin_list(schema, len(self.list_member)) as ls:
                for element in self.list_member:
                    ls.write_string(target_schema, element)
        if self.map_member is not None:
            schema = SCHEMA.members["mapMember"]
            target_schema = schema.expect_member_target().members["value"]
            with serializer.begin_map(schema, len(self.map_member)) as ms:
                for key, value in self.map_member.items():
                    ms.entry(key, lambda vs: vs.write_string(target_schema, value))  # type: ignore
        if self.struct_member is not None:
            serializer.write_struct(SCHEMA.members["structMember"], self.struct_member)
        if self.sparse_list_member is not None:
            schema = SCHEMA.members["sparseListMember"]
            target_schema = schema.expect_member_target().members["member"]
            with serializer.begin_list(schema, len(self.sparse_list_member)) as ls:
                for element in self.sparse_list_member:
                    if element is None:
                        ls.write_null(target_schema)
                    else:
                        ls.write_string(target_schema, element)
        if self.sparse_map_member is not None:
            schema = SCHEMA.members["sparseMapMember"]
            target_schema = schema.expect_member_target().members["value"]
            with serializer.begin_map(schema, len(self.sparse_map_member)) as ms:
                for key, value in self.sparse_map_member.items():
                    if value is None:
                        ms.entry(key, lambda vs: vs.write_null(target_schema))
                    else:
                        ms.entry(key, lambda vs: vs.write_string(target_schema, value))  # type: ignore
        if self.big_integer_member is not None:
            serializer.write_big_integer(
                SCHEMA.members["bigIntegerMember"], self.big_integer_member
            )

    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> Self:
        kwargs: dict[str, Any] = {}

        def _consumer(schema: Schema, de: ShapeDeserializer) -> None:
            match schema.expect_member_index():
                case 0:
                    kwargs["boolean_member"] = de.read_boolean(
                        SCHEMA.members["booleanMember"]
                    )
                case 1:
                    kwargs["integer_member"] = de.read_integer(
                        SCHEMA.members["integerMember"]
                    )
                case 2:
                    kwargs["float_member"] = de.read_float(
                        SCHEMA.members["floatMember"]
                    )
                case 3:
                    kwargs["big_decimal_member"] = de.read_big_decimal(
                        SCHEMA.members["bigDecimalMember"]
                    )
                case 4:
                    kwargs["string_member"] = de.read_string(
                        SCHEMA.members["stringMember"]
                    )
                case 5:
                    kwargs["json_name_member"] = de.read_string(
                        SCHEMA.members["jsonNameMember"]
                    )
                case 6:
                    kwargs["blob_member"] = de.read_blob(SCHEMA.members["blobMember"])
                case 7:
                    kwargs["timestamp_member"] = de.read_timestamp(
                        SCHEMA.members["timestampMember"]
                    )
                case 8:
                    kwargs["date_time_member"] = de.read_timestamp(
                        SCHEMA.members["dateTimeMember"]
                    )
                case 9:
                    kwargs["http_date_member"] = de.read_timestamp(
                        SCHEMA.members["httpDateMember"]
                    )
                case 10:
                    kwargs["epoch_seconds_member"] = de.read_timestamp(
                        SCHEMA.members["epochSecondsMember"]
                    )
                case 11:
                    kwargs["document_member"] = de.read_document(
                        SCHEMA.members["documentMember"]
                    )
                case 12:
                    list_value: list[str] = []
                    de.read_list(
                        SCHEMA.members["listMember"],
                        lambda d: list_value.append(d.read_string(STRING)),
                    )
                    kwargs["list_member"] = list_value
                case 13:
                    map_value: dict[str, str] = {}
                    de.read_map(
                        SCHEMA.members["mapMember"],
                        lambda k, d: map_value.__setitem__(k, d.read_string(STRING)),
                    )
                    kwargs["map_member"] = map_value
                case 14:
                    kwargs["struct_member"] = SerdeShape.deserialize(de)
                case 15:
                    sparse_list_value: list[str | None] = []

                    def _read_optional_list(d: ShapeDeserializer):
                        if d.is_null():
                            d.read_null()
                            sparse_list_value.append(None)
                        else:
                            sparse_list_value.append(d.read_string(STRING))

                    de.read_list(
                        SCHEMA.members["sparseListMember"],
                        _read_optional_list,
                    )
                    kwargs["sparse_list_member"] = sparse_list_value
                case 16:
                    sparse_map_value: dict[str, str | None] = {}

                    def _read_optional_map(k: str, d: ShapeDeserializer):
                        if d.is_null():
                            d.read_null()
                            sparse_map_value[k] = None
                        else:
                            sparse_map_value[k] = d.read_string(STRING)

                    de.read_map(
                        SCHEMA.members["sparseMapMember"],
                        _read_optional_map,
                    )
                    kwargs["sparse_map_member"] = sparse_map_value
                case 17:
                    kwargs["big_integer_member"] = de.read_big_integer(
                        SCHEMA.members["bigIntegerMember"]
                    )
                case _:
                    # In actual generated code, this will just log in order to ignore
                    # unknown members.
                    raise Exception(f"Unexpected schema: {schema}")

        deserializer.read_struct(schema=SCHEMA, consumer=_consumer)
        return cls(**kwargs)


JSON_SERDE_CASES = [
    (True, b"true"),
    (1, b"1"),
    (1.1, b"1.1"),
    (float("nan"), b'"NaN"'),
    (float("inf"), b'"Infinity"'),
    (float("-inf"), b'"-Infinity"'),
    (Decimal("1.1"), b"1.1"),
    (Decimal("NaN"), b'"NaN"'),
    (Decimal("Infinity"), b'"Infinity"'),
    (Decimal("-Infinity"), b'"-Infinity"'),
    (b"foo", b'"Zm9v"'),
    ("foo", b'"foo"'),
    # Non-ASCII characters are written as literal UTF-8
    (
        "caf\xe9 漢 \U0001f600 \u2028",
        b'"caf\xc3\xa9 \xe6\xbc\xa2 \xf0\x9f\x98\x80 \xe2\x80\xa8"',
    ),
    # RFC 8259 §7: control characters must be escaped
    ("line 1\nline 2", b'"line 1\\nline 2"'),
    ("col 1\tcol 2", b'"col 1\\tcol 2"'),
    ("a\rb", b'"a\\rb"'),
    ("a\\b", b'"a\\\\b"'),
    ('a"b', b'"a\\"b"'),
    (datetime(2024, 5, 15, tzinfo=UTC), b'"2024-05-15T00:00:00Z"'),
    (None, b"null"),
    (["foo"], b'["foo"]'),
    ({"foo": "bar"}, b'{"foo":"bar"}'),
    (["foo", None], b'["foo",null]'),
    ({"foo": "bar", "baz": None}, b'{"foo":"bar","baz":null}'),
    (SerdeShape(boolean_member=True), b'{"booleanMember":true}'),
    (SerdeShape(integer_member=1), b'{"integerMember":1}'),
    (SerdeShape(float_member=1.1), b'{"floatMember":1.1}'),
    (SerdeShape(big_decimal_member=Decimal("1.1")), b'{"bigDecimalMember":1.1}'),
    (SerdeShape(blob_member=b"foo"), b'{"blobMember":"Zm9v"}'),
    (SerdeShape(string_member="foo"), b'{"stringMember":"foo"}'),
    (SerdeShape(json_name_member="foo"), b'{"jsonName":"foo"}'),
    (
        SerdeShape(timestamp_member=datetime(2024, 5, 15, tzinfo=UTC)),
        b'{"timestampMember":"2024-05-15T00:00:00Z"}',
    ),
    (
        SerdeShape(date_time_member=datetime(2024, 5, 15, tzinfo=UTC)),
        b'{"dateTimeMember":"2024-05-15T00:00:00Z"}',
    ),
    (
        SerdeShape(http_date_member=datetime(2024, 5, 15, tzinfo=UTC)),
        b'{"httpDateMember":"Wed, 15 May 2024 00:00:00 GMT"}',
    ),
    (
        SerdeShape(epoch_seconds_member=datetime(2024, 5, 15, tzinfo=UTC)),
        b'{"epochSecondsMember":1715731200}',
    ),
    (SerdeShape(document_member=Document(None)), b'{"documentMember":null}'),
    (SerdeShape(list_member=["foo"]), b'{"listMember":["foo"]}'),
    (SerdeShape(map_member={"foo": "bar"}), b'{"mapMember":{"foo":"bar"}}'),
    (
        SerdeShape(sparse_list_member=["foo", None]),
        b'{"sparseListMember":["foo",null]}',
    ),
    (
        SerdeShape(sparse_map_member={"foo": "bar", "baz": None}),
        b'{"sparseMapMember":{"foo":"bar","baz":null}}',
    ),
    (
        SerdeShape(struct_member=SerdeShape(string_member="foo")),
        b'{"structMember":{"stringMember":"foo"}}',
    ),
    (Document(True, schema=BOOLEAN), b"true"),
    (Document(True, schema=DOCUMENT), b"true"),
    (Document(1, schema=INTEGER), b"1"),
    (Document(1, schema=DOCUMENT), b"1"),
    (Document(1.1, schema=FLOAT), b"1.1"),
    (Document(Decimal("1.1"), schema=BIG_DECIMAL), b"1.1"),
    (Document(Decimal("1.1"), schema=DOCUMENT), b"1.1"),
    (Document(b"foo", schema=BLOB), b'"Zm9v"'),
    (Document("foo", schema=STRING), b'"foo"'),
    (Document("foo", schema=DOCUMENT), b'"foo"'),
    (
        Document(datetime(2024, 5, 15, tzinfo=UTC), schema=TIMESTAMP),
        b'"2024-05-15T00:00:00Z"',
    ),
    (
        Document(
            datetime(2024, 5, 15, tzinfo=UTC),
            schema=SCHEMA.members["dateTimeMember"],
        ),
        b'"2024-05-15T00:00:00Z"',
    ),
    (
        Document(
            datetime(2024, 5, 15, tzinfo=UTC),
            schema=SCHEMA.members["httpDateMember"],
        ),
        b'"Wed, 15 May 2024 00:00:00 GMT"',
    ),
    (
        Document(
            datetime(2024, 5, 15, tzinfo=UTC),
            schema=SCHEMA.members["epochSecondsMember"],
        ),
        b"1715731200",
    ),
    (Document(None, schema=STRING), b"null"),
    (Document(None, schema=DOCUMENT), b"null"),
    (Document(["foo"], schema=SCHEMA.members["listMember"]), b'["foo"]'),
    (Document(["foo"], schema=DOCUMENT), b'["foo"]'),
    (Document({"foo": "bar"}, schema=SCHEMA.members["mapMember"]), b'{"foo":"bar"}'),
    (Document({"foo": "bar"}, schema=DOCUMENT), b'{"foo":"bar"}'),
    (Document({"jsonNameMember": "foo"}, schema=SCHEMA), b'{"jsonName":"foo"}'),
    (Document({"jsonNameMember": "foo"}, schema=DOCUMENT), b'{"jsonNameMember":"foo"}'),
    # With default settings, bigInteger is written and read as a JSON number.
    (SerdeShape(big_integer_member=1), b'{"bigIntegerMember":1}'),
    (
        SerdeShape(big_integer_member=-123456789012345678901234567890),
        b'{"bigIntegerMember":-123456789012345678901234567890}',
    ),
]

JSON_SERIALIZATION_CASES = JSON_SERDE_CASES.copy()
JSON_SERIALIZATION_CASES.extend(
    [
        (Document(1.1, schema=DOCUMENT), b"1.1"),
        (Document(b"foo", schema=DOCUMENT), b'"Zm9v"'),
        (
            Document(datetime(2024, 5, 15, tzinfo=UTC), schema=DOCUMENT),
            b'"2024-05-15T00:00:00Z"',
        ),
    ]
)
