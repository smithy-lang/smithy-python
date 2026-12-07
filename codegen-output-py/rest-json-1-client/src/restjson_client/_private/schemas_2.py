from types import MappingProxyType

from smithy_core._schema_compact import StaticOperationSchema, StaticSchema

from . import schemas

_s0 = "StringList"
_s3 = "IntegerList"
_s5 = "DoubleList"
_s6 = "BooleanList"
_s7 = "TimestampList"
_s9 = "FOO"
_s25 = "IntegerEnumList"
_s28 = "value"
n1 = "aws.protocoltests.restjson"
_s30 = "smithy.synthetic#originalShapeId"
_s32 = "smithy.api#input"
_s34 = "smithy.api#httpQuery"
_s36 = "queryStringList"
_s44 = "queryIntegerList"
_s52 = "queryDoubleList"
_s55 = "queryBooleanList"
_s58 = "queryTimestampList"
_s61 = "queryEnumList"
_s62 = "EnumList"
_s64 = "queryIntegerEnumList"
_s71 = "smithy.api#default"
_s73 = "smithy.api#jsonName"
_s80 = "smithy.api#httpHeader"
_s82 = "TopLevel"
_s86 = "baz"
_s95 = "smithy.api#output"
_s97 = "smithy.api#timestampFormat"
_s98 = "date-time"
_s109 = "defaultString"
_s110 = "hi"
_s111 = "defaultBoolean"
_s112 = "defaultList"
_s113 = "defaultDocumentMap"
_s114 = "defaultDocumentString"
_s115 = "defaultDocumentBoolean"
_s116 = "defaultDocumentList"
_s117 = "defaultNullDocument"
_s118 = "defaultTimestamp"
_s119 = "defaultBlob"
_s120 = "YWJj"
_s121 = "defaultByte"
_s122 = "defaultShort"
_s123 = "defaultInteger"
_s124 = "defaultLong"
_s125 = "defaultFloat"
_s126 = "defaultDouble"
_s127 = "defaultMap"
_s128 = "defaultEnum"
_s129 = "defaultIntEnum"
_s130 = "emptyString"
_s131 = ""
_s132 = "falseBoolean"
_s133 = "emptyBlob"
_s134 = "zeroByte"
_s135 = "zeroShort"
_s136 = "zeroInteger"
_s137 = "zeroLong"
_s138 = "zeroFloat"
_s139 = "zeroDouble"
_s144 = "GreetingStruct"
_s151 = "greeting"
_s190 = "stream"
_s204 = "smithy.api#required"
_s207 = "initialResponseMember"
_s208 = "initial-response-member"
_s236 = "foo"
_s249 = "epoch-seconds"
_s251 = "http-date"
_s255 = "smithy.api#httpLabel"
_s264 = "string"
_s269 = "timestamp"
_s349 = "int"
_s361 = "MalformedTimestampBodyDefaultInput"
_s362 = "aws.protocoltests.restjson#MalformedTimestampBodyDefaultInput"
_s363 = "MalformedTimestampBodyHttpDateInput"
_s364 = "aws.protocoltests.restjson#MalformedTimestampBodyHttpDateInput"
_s365 = "MalformedTimestampHeaderDateTimeInput"
_s366 = "aws.protocoltests.restjson#MalformedTimestampHeaderDateTimeInput"
_s367 = "MalformedTimestampHeaderDefaultInput"
_s368 = "aws.protocoltests.restjson#MalformedTimestampHeaderDefaultInput"
_s369 = "MalformedTimestampHeaderEpochInput"
_s370 = "aws.protocoltests.restjson#MalformedTimestampHeaderEpochInput"
_s371 = "MalformedTimestampPathDefaultInput"
_s372 = "aws.protocoltests.restjson#MalformedTimestampPathDefaultInput"
_s373 = "MalformedTimestampPathEpochInput"
_s374 = "aws.protocoltests.restjson#MalformedTimestampPathEpochInput"
_s375 = "MalformedTimestampPathHttpDateInput"
_s376 = "aws.protocoltests.restjson#MalformedTimestampPathHttpDateInput"
_s377 = "MalformedTimestampQueryDefaultInput"
_s378 = "aws.protocoltests.restjson#MalformedTimestampQueryDefaultInput"
_s379 = "MalformedTimestampQueryEpochInput"
_s380 = "aws.protocoltests.restjson#MalformedTimestampQueryEpochInput"
_s381 = "MalformedTimestampQueryHttpDateInput"
_s382 = "aws.protocoltests.restjson#MalformedTimestampQueryHttpDateInput"
_s383 = "SimpleUnion"
_s384 = "MalformedUnionInput"
_s385 = "aws.protocoltests.restjson#MalformedUnionInput"
_s386 = "union"
_s387 = "MediaTypeHeaderInput"
_s388 = "aws.protocoltests.restjson#MediaTypeHeaderInput"
_s389 = "json"
_s390 = "X-Json"
_s391 = "MediaTypeHeaderOutput"
_s392 = "aws.protocoltests.restjson#MediaTypeHeaderOutput"
n2 = "aws.protocoltests.restjson.nested"
_s393 = "salutation"
_s394 = "NestedUnion"
_s395 = "stringValue"
_s396 = "MyUnion"
_s397 = "booleanValue"
_s398 = "numberValue"
_s399 = "blobValue"
_s400 = "timestampValue"
_s401 = "enumValue"
_s402 = "listValue"
_s403 = "mapValue"
_s404 = "structureValue"
_s405 = "renamedStructureValue"
_s406 = "unionValue"
_s407 = "NestedPayload"
_s408 = "name"
_s409 = "NoInputAndOutputOutput"
_s410 = "aws.protocoltests.restjson#NoInputAndOutputOutput"
_s411 = "OmitsNullSerializesEmptyStringInput"
_s412 = "aws.protocoltests.restjson#OmitsNullSerializesEmptyStringInput"
_s413 = "nullValue"
_s414 = "Null"
_s415 = "Empty"
_s416 = "OmitsSerializingEmptyListsInput"
_s417 = "aws.protocoltests.restjson#OmitsSerializingEmptyListsInput"
_s418 = "OperationWithDefaultsInput"
_s419 = "aws.protocoltests.restjson#OperationWithDefaultsInput"
_s420 = "defaults"
_s421 = "clientOptionalDefaults"
_s422 = "topLevelDefault"
_s423 = "otherTopLevelDefault"
_s424 = "OperationWithDefaultsOutput"
_s425 = "aws.protocoltests.restjson#OperationWithDefaultsOutput"
_s426 = "dialog"
_s427 = "dialogList"
_s428 = "dialogMap"
_s429 = "OperationWithNestedStructureInput"
_s430 = "aws.protocoltests.restjson#OperationWithNestedStructureInput"
_s431 = "topLevel"
_s432 = "OperationWithNestedStructureOutput"
_s433 = "aws.protocoltests.restjson#OperationWithNestedStructureOutput"
_s434 = "OutputStreamOutput"
_s435 = "aws.protocoltests.restjson#OutputStreamOutput"
_s436 = "OutputStreamWithInitialResponseOutput"
_s437 = "aws.protocoltests.restjson#OutputStreamWithInitialResponseOutput"
_s438 = "PayloadConfig"
_s439 = "data"
_s440 = "PlayerAction"
_s441 = "quit"
_s442 = "PostPlayerActionInput"
_s443 = "aws.protocoltests.restjson#PostPlayerActionInput"
_s444 = "action"
_s445 = "PostPlayerActionOutput"
_s446 = "aws.protocoltests.restjson#PostPlayerActionOutput"
_s447 = "UnionWithJsonName"
_s448 = "bar"
_s449 = "_baz"
_s450 = "PostUnionWithJsonNameInput"
_s451 = "aws.protocoltests.restjson#PostUnionWithJsonNameInput"
_s452 = "PostUnionWithJsonNameOutput"
_s453 = "aws.protocoltests.restjson#PostUnionWithJsonNameOutput"
_s454 = "PutWithContentEncodingInput"
_s455 = "aws.protocoltests.restjson#PutWithContentEncodingInput"
_s456 = "encoding"
_s457 = "Content-Encoding"
_s458 = "QueryIdempotencyTokenAutoFillInput"
_s459 = "aws.protocoltests.restjson#QueryIdempotencyTokenAutoFillInput"
_s460 = "token"
_s461 = "smithy.api#idempotencyToken"
_s505 = "smithy.api#Unit"
_s685 = "MalformedTimestampBodyDefaultOutput"
_s686 = "MalformedTimestampBodyHttpDateOutput"
_s687 = "MalformedTimestampHeaderDateTimeOutput"
_s688 = "MalformedTimestampHeaderDefaultOutput"
_s689 = "MalformedTimestampHeaderEpochOutput"
_s690 = "MalformedTimestampPathDefaultOutput"
_s691 = "MalformedTimestampPathEpochOutput"
_s692 = "MalformedTimestampPathHttpDateOutput"
_s693 = "MalformedTimestampQueryDefaultOutput"
_s694 = "MalformedTimestampQueryEpochOutput"
_s695 = "MalformedTimestampQueryHttpDateOutput"
_s696 = "MalformedUnionOutput"
_s699 = "NoInputAndOutputInput"
_s709 = "OmitsNullSerializesEmptyStringOutput"
_s710 = "OmitsSerializingEmptyListsOutput"
_s711 = "OutputStreamInput"
_s712 = "OutputStreamWithInitialResponseInput"
_s713 = "PutWithContentEncodingOutput"
_s714 = "QueryIdempotencyTokenAutoFillOutput"
_s794 = "smithy.api#http"
_s862 = "MalformedTimestampBodyDefault"
_s863 = "MalformedTimestampBodyHttpDate"
_s864 = "MalformedTimestampHeaderDateTime"
_s865 = "MalformedTimestampHeaderDefault"
_s866 = "MalformedTimestampHeaderEpoch"
_s867 = "MalformedTimestampPathDefault"
_s868 = "MalformedTimestampPathEpoch"
_s869 = "MalformedTimestampPathHttpDate"
_s870 = "MalformedTimestampQueryDefault"
_s871 = "MalformedTimestampQueryEpoch"
_s872 = "MalformedTimestampQueryHttpDate"
_s873 = "MalformedUnion"
_s874 = "MediaTypeHeader"
_s876 = "NoInputAndOutput"
_s879 = "OmitsNullSerializesEmptyString"
_s880 = "OmitsSerializingEmptyLists"
_s881 = "OperationWithDefaults"
_s882 = "OperationWithNestedStructure"
_s883 = "OutputStream"
_s884 = "OutputStreamWithInitialResponse"
_s885 = "PostPlayerAction"
_s886 = "PostUnionWithJsonName"
_s887 = "PutWithContentEncoding"
_s888 = "smithy.api#requestCompression"
_s889 = "QueryIdempotencyTokenAutoFill"

MALFORMED_TIMESTAMP_BODY_DEFAULT_INPUT: StaticSchema = (
    18,
    n1,
    _s361,
    {_s30: _s362, _s32: None},
    (_s269,),
    ((4, 1),),
)

MALFORMED_TIMESTAMP_BODY_DEFAULT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s685,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_BODY_DEFAULT: StaticOperationSchema = (
    23,
    n1,
    _s862,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampBodyDefault", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_BODY_DEFAULT_INPUT,
    MALFORMED_TIMESTAMP_BODY_DEFAULT_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_BODY_HTTP_DATE_INPUT: StaticSchema = (
    18,
    n1,
    _s363,
    {_s30: _s364, _s32: None},
    (_s269,),
    ((4, {_s97: _s251, _s204: None}),),
)

MALFORMED_TIMESTAMP_BODY_HTTP_DATE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s686,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_BODY_HTTP_DATE: StaticOperationSchema = (
    23,
    n1,
    _s863,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampBodyHttpDate", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_BODY_HTTP_DATE_INPUT,
    MALFORMED_TIMESTAMP_BODY_HTTP_DATE_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_HEADER_DATE_TIME_INPUT: StaticSchema = (
    18,
    n1,
    _s365,
    {_s30: _s366, _s32: None},
    (_s269,),
    ((4, {_s80: _s269, _s97: _s98, _s204: None}),),
)

MALFORMED_TIMESTAMP_HEADER_DATE_TIME_OUTPUT: StaticSchema = (
    18,
    n1,
    _s687,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_HEADER_DATE_TIME: StaticOperationSchema = (
    23,
    n1,
    _s864,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampHeaderDateTime", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_HEADER_DATE_TIME_INPUT,
    MALFORMED_TIMESTAMP_HEADER_DATE_TIME_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_HEADER_DEFAULT_INPUT: StaticSchema = (
    18,
    n1,
    _s367,
    {_s30: _s368, _s32: None},
    (_s269,),
    ((4, {_s80: _s269, _s204: None}),),
)

MALFORMED_TIMESTAMP_HEADER_DEFAULT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s688,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_HEADER_DEFAULT: StaticOperationSchema = (
    23,
    n1,
    _s865,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampHeaderDefault", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_HEADER_DEFAULT_INPUT,
    MALFORMED_TIMESTAMP_HEADER_DEFAULT_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_HEADER_EPOCH_INPUT: StaticSchema = (
    18,
    n1,
    _s369,
    {_s30: _s370, _s32: None},
    (_s269,),
    ((4, {_s80: _s269, _s97: _s249, _s204: None}),),
)

MALFORMED_TIMESTAMP_HEADER_EPOCH_OUTPUT: StaticSchema = (
    18,
    n1,
    _s689,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_HEADER_EPOCH: StaticOperationSchema = (
    23,
    n1,
    _s866,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampHeaderEpoch", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_HEADER_EPOCH_INPUT,
    MALFORMED_TIMESTAMP_HEADER_EPOCH_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_PATH_DEFAULT_INPUT: StaticSchema = (
    18,
    n1,
    _s371,
    {_s30: _s372, _s32: None},
    (_s269,),
    ((4, 9),),
)

MALFORMED_TIMESTAMP_PATH_DEFAULT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s690,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_PATH_DEFAULT: StaticOperationSchema = (
    23,
    n1,
    _s867,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampPathDefault/{timestamp}", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_PATH_DEFAULT_INPUT,
    MALFORMED_TIMESTAMP_PATH_DEFAULT_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_PATH_EPOCH_INPUT: StaticSchema = (
    18,
    n1,
    _s373,
    {_s30: _s374, _s32: None},
    (_s269,),
    ((4, {_s97: _s249, _s255: None, _s204: None}),),
)

MALFORMED_TIMESTAMP_PATH_EPOCH_OUTPUT: StaticSchema = (
    18,
    n1,
    _s691,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_PATH_EPOCH: StaticOperationSchema = (
    23,
    n1,
    _s868,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampPathEpoch/{timestamp}", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_PATH_EPOCH_INPUT,
    MALFORMED_TIMESTAMP_PATH_EPOCH_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_PATH_HTTP_DATE_INPUT: StaticSchema = (
    18,
    n1,
    _s375,
    {_s30: _s376, _s32: None},
    (_s269,),
    ((4, {_s97: _s251, _s255: None, _s204: None}),),
)

MALFORMED_TIMESTAMP_PATH_HTTP_DATE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s692,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_PATH_HTTP_DATE: StaticOperationSchema = (
    23,
    n1,
    _s869,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampPathHttpDate/{timestamp}", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_PATH_HTTP_DATE_INPUT,
    MALFORMED_TIMESTAMP_PATH_HTTP_DATE_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_QUERY_DEFAULT_INPUT: StaticSchema = (
    18,
    n1,
    _s377,
    {_s30: _s378, _s32: None},
    (_s269,),
    ((4, {_s34: _s269, _s204: None}),),
)

MALFORMED_TIMESTAMP_QUERY_DEFAULT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s693,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_QUERY_DEFAULT: StaticOperationSchema = (
    23,
    n1,
    _s870,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampQueryDefault", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_QUERY_DEFAULT_INPUT,
    MALFORMED_TIMESTAMP_QUERY_DEFAULT_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_QUERY_EPOCH_INPUT: StaticSchema = (
    18,
    n1,
    _s379,
    {_s30: _s380, _s32: None},
    (_s269,),
    ((4, {_s34: _s269, _s97: _s249, _s204: None}),),
)

MALFORMED_TIMESTAMP_QUERY_EPOCH_OUTPUT: StaticSchema = (
    18,
    n1,
    _s694,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_QUERY_EPOCH: StaticOperationSchema = (
    23,
    n1,
    _s871,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampQueryEpoch", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_QUERY_EPOCH_INPUT,
    MALFORMED_TIMESTAMP_QUERY_EPOCH_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_QUERY_HTTP_DATE_INPUT: StaticSchema = (
    18,
    n1,
    _s381,
    {_s30: _s382, _s32: None},
    (_s269,),
    ((4, {_s34: _s269, _s97: _s251, _s204: None}),),
)

MALFORMED_TIMESTAMP_QUERY_HTTP_DATE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s695,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_QUERY_HTTP_DATE: StaticOperationSchema = (
    23,
    n1,
    _s872,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampQueryHttpDate", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_QUERY_HTTP_DATE_INPUT,
    MALFORMED_TIMESTAMP_QUERY_HTTP_DATE_OUTPUT,
    (),
)

SIMPLE_UNION: StaticSchema = (
    19,
    n1,
    _s383,
    0,
    (_s349, _s264),
    ((7, 0), (3, 0)),
)

MALFORMED_UNION_INPUT: StaticSchema = (
    18,
    n1,
    _s384,
    {_s30: _s385, _s32: None},
    (_s386,),
    ((SIMPLE_UNION, 0),),
)

MALFORMED_UNION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s696,
    {_s30: _s505, _s95: None},
)

MALFORMED_UNION: StaticOperationSchema = (
    23,
    n1,
    _s873,
    {_s794: MappingProxyType({"uri": "/MalformedUnion", "method": "POST"})},
    MALFORMED_UNION_INPUT,
    MALFORMED_UNION_OUTPUT,
    (),
)

MEDIA_TYPE_HEADER_INPUT: StaticSchema = (
    18,
    n1,
    _s387,
    {_s30: _s388, _s32: None},
    (_s389,),
    ((lambda: schemas.JSON_VALUE, {_s80: _s390}),),
)

MEDIA_TYPE_HEADER_OUTPUT: StaticSchema = (
    18,
    n1,
    _s391,
    {_s30: _s392, _s95: None},
    (_s389,),
    ((lambda: schemas.JSON_VALUE, {_s80: _s390}),),
)

MEDIA_TYPE_HEADER: StaticOperationSchema = (
    23,
    n1,
    _s874,
    {_s794: MappingProxyType({"uri": "/MediaTypeHeader", "method": "GET"})},
    MEDIA_TYPE_HEADER_INPUT,
    MEDIA_TYPE_HEADER_OUTPUT,
    (),
)

RENAMED_GREETING: StaticSchema = (
    18,
    n2,
    _s144,
    0,
    (_s393,),
    ((3, 0),),
)

NESTED_UNION: StaticSchema = (
    19,
    n1,
    _s394,
    0,
    (_s395,),
    ((3, 0),),
)

MY_UNION: StaticSchema = (
    19,
    n1,
    _s396,
    0,
    (_s395, _s397, _s398, _s399, _s400, _s401, _s402, _s403, _s404, _s405, _s406),
    (
        (3, 0),
        (2, 0),
        (7, 0),
        (1, 0),
        (4, 0),
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.STRING_LIST, 0),
        (lambda: schemas.STRING_MAP, 0),
        (lambda: schemas.GREETING_STRUCT, 0),
        (RENAMED_GREETING, 0),
        (NESTED_UNION, 0),
    ),
)

NESTED_PAYLOAD: StaticSchema = (
    18,
    n1,
    _s407,
    0,
    (_s151, _s408),
    ((3, 0), (3, 0)),
)

NO_INPUT_AND_OUTPUT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s409,
    {_s30: _s410, _s95: None},
)

NO_INPUT_AND_OUTPUT_INPUT: StaticSchema = (
    18,
    n1,
    _s699,
    {_s30: _s505, _s32: None},
)

NO_INPUT_AND_OUTPUT: StaticOperationSchema = (
    23,
    n1,
    _s876,
    {_s794: MappingProxyType({"uri": "/NoInputAndOutputOutput", "method": "POST"})},
    NO_INPUT_AND_OUTPUT_INPUT,
    NO_INPUT_AND_OUTPUT_OUTPUT,
    (),
)

OMITS_NULL_SERIALIZES_EMPTY_STRING_INPUT: StaticSchema = (
    18,
    n1,
    _s411,
    {_s30: _s412, _s32: None},
    (_s413, _s130),
    ((3, {_s34: _s414}), (3, {_s34: _s415})),
)

OMITS_NULL_SERIALIZES_EMPTY_STRING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s709,
    {_s30: _s505, _s95: None},
)

OMITS_NULL_SERIALIZES_EMPTY_STRING: StaticOperationSchema = (
    23,
    n1,
    _s879,
    {
        _s794: MappingProxyType(
            {"uri": "/OmitsNullSerializesEmptyString", "method": "GET"}
        )
    },
    OMITS_NULL_SERIALIZES_EMPTY_STRING_INPUT,
    OMITS_NULL_SERIALIZES_EMPTY_STRING_OUTPUT,
    (),
)

OMITS_SERIALIZING_EMPTY_LISTS_INPUT: StaticSchema = (
    18,
    n1,
    _s416,
    {_s30: _s417, _s32: None},
    (_s36, _s44, _s52, _s55, _s58, _s61, _s64),
    (
        (lambda: schemas.STRING_LIST, {_s34: _s0}),
        (lambda: schemas.INTEGER_LIST, {_s34: _s3}),
        (lambda: schemas.DOUBLE_LIST, {_s34: _s5}),
        (lambda: schemas.BOOLEAN_LIST, {_s34: _s6}),
        (lambda: schemas.TIMESTAMP_LIST, {_s34: _s7}),
        (lambda: schemas.FOO_ENUM_LIST, {_s34: _s62}),
        (lambda: schemas.INTEGER_ENUM_LIST, {_s34: _s25}),
    ),
)

OMITS_SERIALIZING_EMPTY_LISTS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s710,
    {_s30: _s505, _s95: None},
)

OMITS_SERIALIZING_EMPTY_LISTS: StaticOperationSchema = (
    23,
    n1,
    _s880,
    {_s794: MappingProxyType({"uri": "/OmitsSerializingEmptyLists", "method": "POST"})},
    OMITS_SERIALIZING_EMPTY_LISTS_INPUT,
    OMITS_SERIALIZING_EMPTY_LISTS_OUTPUT,
    (),
)

OPERATION_WITH_DEFAULTS_INPUT: StaticSchema = (
    18,
    n1,
    _s418,
    {_s30: _s419, _s32: None},
    (_s420, _s421, _s422, _s423),
    (
        (lambda: schemas.DEFAULTS, 0),
        (lambda: schemas.CLIENT_OPTIONAL_DEFAULTS, 0),
        (3, {_s71: _s110}),
        (7, {_s71: 0}),
    ),
)

OPERATION_WITH_DEFAULTS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s424,
    {_s30: _s425, _s95: None},
    (
        _s109,
        _s111,
        _s112,
        _s113,
        _s114,
        _s115,
        _s116,
        _s117,
        _s118,
        _s119,
        _s121,
        _s122,
        _s123,
        _s124,
        _s125,
        _s126,
        _s127,
        _s128,
        _s129,
        _s130,
        _s132,
        _s133,
        _s134,
        _s135,
        _s136,
        _s137,
        _s138,
        _s139,
    ),
    (
        (3, {_s71: _s110}),
        (2, {_s71: True}),
        (lambda: schemas.TEST_STRING_LIST, {_s71: ()}),
        (lambda: schemas.DOCUMENT, {_s71: MappingProxyType[str, object]({})}),
        (lambda: schemas.DOCUMENT, {_s71: _s110}),
        (lambda: schemas.DOCUMENT, {_s71: True}),
        (lambda: schemas.DOCUMENT, {_s71: ()}),
        (lambda: schemas.DOCUMENT, {_s71: None}),
        (4, {_s71: 0}),
        (1, {_s71: _s120}),
        (5, {_s71: 1}),
        (6, {_s71: 1}),
        (7, {_s71: 10}),
        (8, {_s71: 100}),
        (9, {_s71: 1.0}),
        (10, {_s71: 1.0}),
        (lambda: schemas.TEST_STRING_MAP, {_s71: MappingProxyType[str, object]({})}),
        (lambda: schemas.TEST_ENUM, {_s71: _s9}),
        (lambda: schemas.TEST_INT_ENUM, {_s71: 1}),
        (3, {_s71: _s131}),
        (2, {_s71: False}),
        (1, {_s71: _s131}),
        (5, {_s71: 0}),
        (6, {_s71: 0}),
        (7, {_s71: 0}),
        (8, {_s71: 0}),
        (9, {_s71: 0.0}),
        (10, {_s71: 0.0}),
    ),
)

OPERATION_WITH_DEFAULTS: StaticOperationSchema = (
    23,
    n1,
    _s881,
    {_s794: MappingProxyType({"uri": "/OperationWithDefaults", "method": "POST"})},
    OPERATION_WITH_DEFAULTS_INPUT,
    OPERATION_WITH_DEFAULTS_OUTPUT,
    (),
)

TOP_LEVEL: StaticSchema = (
    18,
    n1,
    _s82,
    0,
    (_s426, _s427, _s428),
    (
        (lambda: schemas.DIALOG, 1),
        (lambda: schemas.DIALOG_LIST, {_s71: ()}),
        (lambda: schemas.DIALOG_MAP, {_s71: MappingProxyType[str, object]({})}),
    ),
)

OPERATION_WITH_NESTED_STRUCTURE_INPUT: StaticSchema = (
    18,
    n1,
    _s429,
    {_s30: _s430, _s32: None},
    (_s431,),
    ((TOP_LEVEL, 1),),
)

OPERATION_WITH_NESTED_STRUCTURE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s432,
    {_s30: _s433, _s95: None},
    (_s426, _s427, _s428),
    (
        (lambda: schemas.DIALOG, 1),
        (lambda: schemas.DIALOG_LIST, {_s71: ()}),
        (lambda: schemas.DIALOG_MAP, {_s71: MappingProxyType[str, object]({})}),
    ),
)

OPERATION_WITH_NESTED_STRUCTURE: StaticOperationSchema = (
    23,
    n1,
    _s882,
    {
        _s794: MappingProxyType(
            {"uri": "/OperationWithNestedStructure", "method": "POST"}
        )
    },
    OPERATION_WITH_NESTED_STRUCTURE_INPUT,
    OPERATION_WITH_NESTED_STRUCTURE_OUTPUT,
    (),
)

OUTPUT_STREAM_OUTPUT: StaticSchema = (
    18,
    n1,
    _s434,
    {_s30: _s435, _s95: None},
    (_s190,),
    ((lambda: schemas.EVENT_STREAM, 16),),
)

OUTPUT_STREAM_INPUT: StaticSchema = (
    18,
    n1,
    _s711,
    {_s30: _s505, _s32: None},
)

OUTPUT_STREAM: StaticOperationSchema = (
    23,
    n1,
    _s883,
    {_s794: MappingProxyType({"method": "POST", "uri": "/OutputStream"})},
    OUTPUT_STREAM_INPUT,
    OUTPUT_STREAM_OUTPUT,
    (lambda: schemas.SERVICE_UNAVAILABLE_ERROR,),
)

OUTPUT_STREAM_WITH_INITIAL_RESPONSE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s436,
    {_s30: _s437, _s95: None},
    (_s207, _s190),
    ((3, {_s80: _s208, _s204: None}), (lambda: schemas.EVENT_STREAM, 16)),
)

OUTPUT_STREAM_WITH_INITIAL_RESPONSE_INPUT: StaticSchema = (
    18,
    n1,
    _s712,
    {_s30: _s505, _s32: None},
)

OUTPUT_STREAM_WITH_INITIAL_RESPONSE: StaticOperationSchema = (
    23,
    n1,
    _s884,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/OutputStreamWithInitialResponse"}
        )
    },
    OUTPUT_STREAM_WITH_INITIAL_RESPONSE_INPUT,
    OUTPUT_STREAM_WITH_INITIAL_RESPONSE_OUTPUT,
    (),
)

PAYLOAD_CONFIG: StaticSchema = (
    18,
    n1,
    _s438,
    0,
    (_s439,),
    ((7, 0),),
)

PLAYER_ACTION: StaticSchema = (
    19,
    n1,
    _s440,
    0,
    (_s441,),
    ((-1, 0),),
)

POST_PLAYER_ACTION_INPUT: StaticSchema = (
    18,
    n1,
    _s442,
    {_s30: _s443, _s32: None},
    (_s444,),
    ((PLAYER_ACTION, 0),),
)

POST_PLAYER_ACTION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s445,
    {_s30: _s446, _s95: None},
    (_s444,),
    ((PLAYER_ACTION, 1),),
)

POST_PLAYER_ACTION: StaticOperationSchema = (
    23,
    n1,
    _s885,
    {_s794: MappingProxyType({"uri": "/PostPlayerAction", "method": "POST"})},
    POST_PLAYER_ACTION_INPUT,
    POST_PLAYER_ACTION_OUTPUT,
    (),
)

UNION_WITH_JSON_NAME: StaticSchema = (
    19,
    n1,
    _s447,
    0,
    (_s236, _s448, _s86),
    ((3, {_s73: _s9}), (3, 0), (3, {_s73: _s449})),
)

POST_UNION_WITH_JSON_NAME_INPUT: StaticSchema = (
    18,
    n1,
    _s450,
    {_s30: _s451, _s32: None},
    (_s28,),
    ((UNION_WITH_JSON_NAME, 0),),
)

POST_UNION_WITH_JSON_NAME_OUTPUT: StaticSchema = (
    18,
    n1,
    _s452,
    {_s30: _s453, _s95: None},
    (_s28,),
    ((UNION_WITH_JSON_NAME, 1),),
)

POST_UNION_WITH_JSON_NAME: StaticOperationSchema = (
    23,
    n1,
    _s886,
    {_s794: MappingProxyType({"uri": "/PostUnionWithJsonName", "method": "POST"})},
    POST_UNION_WITH_JSON_NAME_INPUT,
    POST_UNION_WITH_JSON_NAME_OUTPUT,
    (),
)

PUT_WITH_CONTENT_ENCODING_INPUT: StaticSchema = (
    18,
    n1,
    _s454,
    {_s30: _s455, _s32: None},
    (_s456, _s439),
    ((3, {_s80: _s457}), (3, 0)),
)

PUT_WITH_CONTENT_ENCODING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s713,
    {_s30: _s505, _s95: None},
)

PUT_WITH_CONTENT_ENCODING: StaticOperationSchema = (
    23,
    n1,
    _s887,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/requestcompression/putcontentwithencoding"}
        ),
        _s888: MappingProxyType({"encodings": ("gzip",)}),
    },
    PUT_WITH_CONTENT_ENCODING_INPUT,
    PUT_WITH_CONTENT_ENCODING_OUTPUT,
    (),
)

QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL_INPUT: StaticSchema = (
    18,
    n1,
    _s458,
    {_s30: _s459, _s32: None},
    (_s460,),
    ((3, {_s34: _s460, _s461: None}),),
)

QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL_OUTPUT: StaticSchema = (
    18,
    n1,
    _s714,
    {_s30: _s505, _s95: None},
)

QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL: StaticOperationSchema = (
    23,
    n1,
    _s889,
    {
        _s794: MappingProxyType(
            {"uri": "/QueryIdempotencyTokenAutoFill", "method": "POST"}
        )
    },
    QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL_INPUT,
    QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL_OUTPUT,
    (),
)
