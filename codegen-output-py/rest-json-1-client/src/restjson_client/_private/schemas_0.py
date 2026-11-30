from types import MappingProxyType

from smithy_core._schema_compact import StaticOperationSchema, StaticSchema

from . import schemas

n0 = "aws.protocoltests.shared"
_s0 = "StringList"
_s1 = "member"
_s2 = "StringSet"
_s3 = "IntegerList"
_s4 = "IntegerSet"
_s5 = "DoubleList"
_s6 = "BooleanList"
_s7 = "TimestampList"
_s8 = "FooEnum"
_s9 = "FOO"
_s10 = "smithy.api#enumValue"
_s11 = "Foo"
_s12 = "BAZ"
_s13 = "Baz"
_s14 = "BAR"
_s15 = "Bar"
_s16 = "ONE"
_s17 = "1"
_s18 = "ZERO"
_s19 = "0"
_s20 = "FooEnumList"
_s21 = "IntegerEnum"
_s22 = "A"
_s23 = "B"
_s24 = "C"
_s25 = "IntegerEnumList"
_s26 = "StringListMap"
_s27 = "key"
_s28 = "value"
n1 = "aws.protocoltests.restjson"
_s29 = "AllQueryStringTypesInput"
_s30 = "smithy.synthetic#originalShapeId"
_s31 = "aws.protocoltests.restjson#AllQueryStringTypesInput"
_s32 = "smithy.api#input"
_s33 = "queryString"
_s34 = "smithy.api#httpQuery"
_s35 = "String"
_s36 = "queryStringList"
_s37 = "queryStringSet"
_s38 = "queryByte"
_s39 = "Byte"
_s40 = "queryShort"
_s41 = "Short"
_s42 = "queryInteger"
_s43 = "Integer"
_s44 = "queryIntegerList"
_s45 = "queryIntegerSet"
_s46 = "queryLong"
_s47 = "Long"
_s48 = "queryFloat"
_s49 = "Float"
_s50 = "queryDouble"
_s51 = "Double"
_s52 = "queryDoubleList"
_s53 = "queryBoolean"
_s54 = "Boolean"
_s55 = "queryBooleanList"
_s56 = "queryTimestamp"
_s57 = "Timestamp"
_s58 = "queryTimestampList"
_s59 = "queryEnum"
_s60 = "Enum"
_s61 = "queryEnumList"
_s62 = "EnumList"
_s63 = "queryIntegerEnum"
_s64 = "queryIntegerEnumList"
_s65 = "queryParamsMapOfStringList"
_s66 = "BlobPayloadEvent"
_s67 = "payload"
_s68 = "smithy.api#eventPayload"
_s69 = "ClientOptionalDefaults"
_s70 = "smithy.api#clientOptional"
_s71 = "smithy.api#default"
_s72 = "ComplexNestedErrorData"
_s73 = "smithy.api#jsonName"
_s74 = "Fooooo"
_s75 = "ComplexError"
_s76 = "smithy.api#error"
_s77 = "client"
_s78 = "smithy.api#httpError"
_s79 = "Header"
_s80 = "smithy.api#httpHeader"
_s81 = "X-Header"
_s82 = "TopLevel"
_s83 = "Nested"
_s84 = "ConstantAndVariableQueryStringInput"
_s85 = "aws.protocoltests.restjson#ConstantAndVariableQueryStringInput"
_s86 = "baz"
_s87 = "maybeSet"
_s88 = "ConstantQueryStringInput"
_s89 = "aws.protocoltests.restjson#ConstantQueryStringInput"
_s90 = "hello"
_s91 = "ContentTypeParametersInput"
_s92 = "aws.protocoltests.restjson#ContentTypeParametersInput"
_s93 = "ContentTypeParametersOutput"
_s94 = "aws.protocoltests.restjson#ContentTypeParametersOutput"
_s95 = "smithy.api#output"
_s96 = "DateTime"
_s97 = "smithy.api#timestampFormat"
_s98 = "date-time"
_s99 = "DatetimeOffsetsOutput"
_s100 = "aws.protocoltests.restjson#DatetimeOffsetsOutput"
_s101 = "datetime"
_s102 = "TestStringList"
_s104 = "TestStringMap"
_s105 = "TestEnum"
_s106 = "TestIntEnum"
_s107 = "TWO"
_s108 = "Defaults"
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
_s140 = "DenseBooleanMap"
_s141 = "DenseNumberMap"
_s142 = "DenseSetMap"
_s143 = "DenseStringMap"
_s144 = "GreetingStruct"
_s145 = "DenseStructMap"
_s146 = "Farewell"
_s147 = "phrase"
_s148 = "bye"
_s149 = "Dialog"
_s150 = "language"
_s151 = "greeting"
_s152 = "farewell"
_s153 = "DialogList"
_s154 = "DialogMap"
_s155 = "DocumentValuedMap"
_s156 = "HeadersEvent"
_s157 = "booleanHeader"
_s158 = "smithy.api#eventHeader"
_s159 = "byteHeader"
_s160 = "shortHeader"
_s161 = "intHeader"
_s162 = "longHeader"
_s163 = "blobHeader"
_s164 = "stringHeader"
_s165 = "timestampHeader"
_s166 = "StringPayloadEvent"
_s167 = "PayloadStructure"
_s168 = "structureMember"
_s169 = "StructurePayloadEvent"
_s170 = "PayloadUnion"
_s171 = "unionMember"
_s172 = "UnionPayloadEvent"
_s173 = "HeadersAndExplicitPayloadEvent"
_s174 = "header"
_s175 = "HeadersAndImplicitPayloadEvent"
_s176 = "ErrorEvent"
_s177 = "message"
_s178 = "EventStream"
_s179 = "smithy.api#streaming"
_s180 = "headers"
_s181 = "blobPayload"
_s182 = "stringPayload"
_s183 = "structurePayload"
_s184 = "unionPayload"
_s185 = "headersAndExplicitPayload"
_s186 = "headersAndImplicitPayload"
_s187 = "error"
_s188 = "DuplexStreamInput"
_s189 = "aws.protocoltests.restjson#DuplexStreamInput"
_s190 = "stream"
_s191 = "DuplexStreamOutput"
_s192 = "aws.protocoltests.restjson#DuplexStreamOutput"
_s193 = "DuplexStreamWithDistinctStreamsInput"
_s194 = "aws.protocoltests.restjson#DuplexStreamWithDistinctStreamsInput"
_s195 = "SingletonEvent"
_s196 = "SingletonEventStream"
_s197 = "singleton"
_s198 = "DuplexStreamWithDistinctStreamsOutput"
_s199 = "aws.protocoltests.restjson#DuplexStreamWithDistinctStreamsOutput"
_s200 = "DuplexStreamWithInitialMessagesInput"
_s201 = "aws.protocoltests.restjson#DuplexStreamWithInitialMessagesInput"
_s202 = "initialRequestMember"
_s203 = "initial-request-member"
_s204 = "smithy.api#required"
_s205 = "DuplexStreamWithInitialMessagesOutput"
_s206 = "aws.protocoltests.restjson#DuplexStreamWithInitialMessagesOutput"
_s207 = "initialResponseMember"
_s208 = "initial-response-member"
_s209 = "EmptyInputAndEmptyOutputInput"
_s210 = "aws.protocoltests.restjson#EmptyInputAndEmptyOutputInput"
_s211 = "EmptyInputAndEmptyOutputOutput"
_s212 = "aws.protocoltests.restjson#EmptyInputAndEmptyOutputOutput"
_s213 = "FiniteStreamingBlob"
_s214 = "smithy.api#requiresLength"
_s215 = "FooError"
_s216 = "server"
_s217 = "FractionalSecondsOutput"
_s218 = "aws.protocoltests.restjson#FractionalSecondsOutput"
_s219 = "GreetingWithErrorsOutput"
_s220 = "aws.protocoltests.restjson#GreetingWithErrorsOutput"
_s221 = "X-Greeting"
_s222 = "StringMap"
_s223 = "HttpEmptyPrefixHeadersInput"
_s224 = "aws.protocoltests.restjson#HttpEmptyPrefixHeadersInput"
_s225 = "prefixHeaders"
_s226 = "smithy.api#httpPrefixHeaders"
_s227 = "specificHeader"
_s228 = "HttpEmptyPrefixHeadersOutput"
_s229 = "aws.protocoltests.restjson#HttpEmptyPrefixHeadersOutput"
_s230 = "HttpPrefixHeadersInResponseInput"
_s231 = "aws.protocoltests.restjson#HttpPrefixHeadersInResponseInput"
_s232 = "HttpPrefixHeadersInResponseOutput"
_s233 = "aws.protocoltests.restjson#HttpPrefixHeadersInResponseOutput"
_s472 = "ServiceUnavailableError"
_s504 = "AllQueryStringTypesOutput"
_s505 = "smithy.api#Unit"
_s506 = "ConstantAndVariableQueryStringOutput"
_s507 = "ConstantQueryStringOutput"
_s508 = "DatetimeOffsetsInput"
_s526 = "FractionalSecondsInput"
_s527 = "GreetingWithErrorsInput"
_s793 = "AllQueryStringTypes"
_s794 = "smithy.api#http"
_s795 = "ConstantAndVariableQueryString"
_s796 = "ConstantQueryString"
_s797 = "ContentTypeParameters"
_s798 = "DatetimeOffsets"
_s802 = "DuplexStream"
_s803 = "DuplexStreamWithDistinctStreams"
_s804 = "DuplexStreamWithInitialMessages"
_s805 = "EmptyInputAndEmptyOutput"
_s809 = "FractionalSeconds"
_s810 = "GreetingWithErrors"
_s814 = "HttpEmptyPrefixHeaders"
_s821 = "HttpPrefixHeadersInResponse"

STRING_LIST: StaticSchema = (
    16,
    n0,
    _s0,
    0,
    (_s1,),
    ((3, 0),),
)

STRING_SET: StaticSchema = (
    16,
    n0,
    _s2,
    0,
    (_s1,),
    ((3, 0),),
)

INTEGER_LIST: StaticSchema = (
    16,
    n0,
    _s3,
    0,
    (_s1,),
    ((7, 0),),
)

INTEGER_SET: StaticSchema = (
    16,
    n0,
    _s4,
    0,
    (_s1,),
    ((7, 0),),
)

DOUBLE_LIST: StaticSchema = (
    16,
    n0,
    _s5,
    0,
    (_s1,),
    ((10, 0),),
)

BOOLEAN_LIST: StaticSchema = (
    16,
    n0,
    _s6,
    0,
    (_s1,),
    ((2, 0),),
)

TIMESTAMP_LIST: StaticSchema = (
    16,
    n0,
    _s7,
    0,
    (_s1,),
    ((4, 0),),
)

FOO_ENUM: StaticSchema = (
    14,
    n0,
    _s8,
    0,
    (_s9, _s12, _s14, _s16, _s18),
    (
        (-1, {_s10: _s11}),
        (-1, {_s10: _s13}),
        (-1, {_s10: _s15}),
        (-1, {_s10: _s17}),
        (-1, {_s10: _s19}),
    ),
)

FOO_ENUM_LIST: StaticSchema = (
    16,
    n0,
    _s20,
    0,
    (_s1,),
    ((FOO_ENUM, 0),),
)

INTEGER_ENUM: StaticSchema = (
    15,
    n0,
    _s21,
    0,
    (_s22, _s23, _s24),
    ((-1, {_s10: 1}), (-1, {_s10: 2}), (-1, {_s10: 3})),
)

INTEGER_ENUM_LIST: StaticSchema = (
    16,
    n0,
    _s25,
    0,
    (_s1,),
    ((INTEGER_ENUM, 0),),
)

STRING_LIST_MAP: StaticSchema = (
    17,
    n0,
    _s26,
    0,
    (_s27, _s28),
    ((3, 0), (STRING_LIST, 0)),
)

ALL_QUERY_STRING_TYPES_INPUT: StaticSchema = (
    18,
    n1,
    _s29,
    {_s30: _s31, _s32: None},
    (
        _s33,
        _s36,
        _s37,
        _s38,
        _s40,
        _s42,
        _s44,
        _s45,
        _s46,
        _s48,
        _s50,
        _s52,
        _s53,
        _s55,
        _s56,
        _s58,
        _s59,
        _s61,
        _s63,
        _s64,
        _s65,
    ),
    (
        (3, {_s34: _s35}),
        (STRING_LIST, {_s34: _s0}),
        (STRING_SET, {_s34: _s2}),
        (5, {_s34: _s39}),
        (6, {_s34: _s41}),
        (7, {_s34: _s43}),
        (INTEGER_LIST, {_s34: _s3}),
        (INTEGER_SET, {_s34: _s4}),
        (8, {_s34: _s47}),
        (9, {_s34: _s49}),
        (10, {_s34: _s51}),
        (DOUBLE_LIST, {_s34: _s5}),
        (2, {_s34: _s54}),
        (BOOLEAN_LIST, {_s34: _s6}),
        (4, {_s34: _s57}),
        (TIMESTAMP_LIST, {_s34: _s7}),
        (FOO_ENUM, {_s34: _s60}),
        (FOO_ENUM_LIST, {_s34: _s62}),
        (INTEGER_ENUM, {_s34: _s21}),
        (INTEGER_ENUM_LIST, {_s34: _s25}),
        (STRING_LIST_MAP, 1024),
    ),
)

ALL_QUERY_STRING_TYPES_OUTPUT: StaticSchema = (
    18,
    n1,
    _s504,
    {_s30: _s505, _s95: None},
)

ALL_QUERY_STRING_TYPES: StaticOperationSchema = (
    23,
    n1,
    _s793,
    {_s794: MappingProxyType({"uri": "/AllQueryStringTypesInput", "method": "GET"})},
    ALL_QUERY_STRING_TYPES_INPUT,
    ALL_QUERY_STRING_TYPES_OUTPUT,
    (),
)

BLOB_PAYLOAD_EVENT: StaticSchema = (
    18,
    n1,
    _s66,
    0,
    (_s67,),
    ((1, {_s68: None}),),
)

CLIENT_OPTIONAL_DEFAULTS: StaticSchema = (
    18,
    n1,
    _s69,
    0,
    (_s1,),
    ((7, {_s70: None, _s71: 0}),),
)

COMPLEX_NESTED_ERROR_DATA: StaticSchema = (
    18,
    n1,
    _s72,
    0,
    (_s11,),
    ((3, {_s73: _s74}),),
)

COMPLEX_ERROR: StaticSchema = (
    18,
    n1,
    _s75,
    {_s76: _s77, _s78: 403},
    (_s79, _s82, _s83),
    ((3, {_s80: _s81}), (3, 0), (COMPLEX_NESTED_ERROR_DATA, 0)),
)

CONSTANT_AND_VARIABLE_QUERY_STRING_INPUT: StaticSchema = (
    18,
    n1,
    _s84,
    {_s30: _s85, _s32: None},
    (_s86, _s87),
    ((3, {_s34: _s86}), (3, {_s34: _s87})),
)

CONSTANT_AND_VARIABLE_QUERY_STRING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s506,
    {_s30: _s505, _s95: None},
)

CONSTANT_AND_VARIABLE_QUERY_STRING: StaticOperationSchema = (
    23,
    n1,
    _s795,
    {
        _s794: MappingProxyType(
            {"uri": "/ConstantAndVariableQueryString?foo=bar", "method": "GET"}
        )
    },
    CONSTANT_AND_VARIABLE_QUERY_STRING_INPUT,
    CONSTANT_AND_VARIABLE_QUERY_STRING_OUTPUT,
    (),
)

CONSTANT_QUERY_STRING_INPUT: StaticSchema = (
    18,
    n1,
    _s88,
    {_s30: _s89, _s32: None},
    (_s90,),
    ((3, 9),),
)

CONSTANT_QUERY_STRING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s507,
    {_s30: _s505, _s95: None},
)

CONSTANT_QUERY_STRING: StaticOperationSchema = (
    23,
    n1,
    _s796,
    {
        _s794: MappingProxyType(
            {"uri": "/ConstantQueryString/{hello}?foo=bar&hello", "method": "GET"}
        )
    },
    CONSTANT_QUERY_STRING_INPUT,
    CONSTANT_QUERY_STRING_OUTPUT,
    (),
)

CONTENT_TYPE_PARAMETERS_INPUT: StaticSchema = (
    18,
    n1,
    _s91,
    {_s30: _s92, _s32: None},
    (_s28,),
    ((7, 0),),
)

CONTENT_TYPE_PARAMETERS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s93,
    {_s30: _s94, _s95: None},
)

CONTENT_TYPE_PARAMETERS: StaticOperationSchema = (
    23,
    n1,
    _s797,
    {_s794: MappingProxyType({"uri": "/ContentTypeParameters", "method": "POST"})},
    CONTENT_TYPE_PARAMETERS_INPUT,
    CONTENT_TYPE_PARAMETERS_OUTPUT,
    (),
)

DATE_TIME: StaticSchema = (
    4,
    n0,
    _s96,
    {_s97: _s98},
)

DATETIME_OFFSETS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s99,
    {_s30: _s100, _s95: None},
    (_s101,),
    ((DATE_TIME, 0),),
)

DATETIME_OFFSETS_INPUT: StaticSchema = (
    18,
    n1,
    _s508,
    {_s30: _s505, _s32: None},
)

DATETIME_OFFSETS: StaticOperationSchema = (
    23,
    n1,
    _s798,
    {_s794: MappingProxyType({"uri": "/DatetimeOffsets", "method": "POST"})},
    DATETIME_OFFSETS_INPUT,
    DATETIME_OFFSETS_OUTPUT,
    (),
)

TEST_STRING_LIST: StaticSchema = (
    16,
    n1,
    _s102,
    0,
    (_s1,),
    ((3, 0),),
)

TEST_STRING_MAP: StaticSchema = (
    17,
    n1,
    _s104,
    0,
    (_s27, _s28),
    ((3, 0), (3, 0)),
)

TEST_ENUM: StaticSchema = (
    14,
    n1,
    _s105,
    0,
    (_s9, _s14, _s12),
    ((-1, {_s10: _s9}), (-1, {_s10: _s14}), (-1, {_s10: _s12})),
)

TEST_INT_ENUM: StaticSchema = (
    15,
    n1,
    _s106,
    0,
    (_s16, _s107),
    ((-1, {_s10: 1}), (-1, {_s10: 2})),
)

DEFAULTS: StaticSchema = (
    18,
    n1,
    _s108,
    0,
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
        (TEST_STRING_LIST, {_s71: ()}),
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
        (TEST_STRING_MAP, {_s71: MappingProxyType[str, object]({})}),
        (TEST_ENUM, {_s71: _s9}),
        (TEST_INT_ENUM, {_s71: 1}),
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

DENSE_BOOLEAN_MAP: StaticSchema = (
    17,
    n1,
    _s140,
    0,
    (_s27, _s28),
    ((3, 0), (2, 0)),
)

DENSE_NUMBER_MAP: StaticSchema = (
    17,
    n1,
    _s141,
    0,
    (_s27, _s28),
    ((3, 0), (7, 0)),
)

DENSE_SET_MAP: StaticSchema = (
    17,
    n1,
    _s142,
    0,
    (_s27, _s28),
    ((3, 0), (STRING_SET, 0)),
)

DENSE_STRING_MAP: StaticSchema = (
    17,
    n1,
    _s143,
    0,
    (_s27, _s28),
    ((3, 0), (3, 0)),
)

GREETING_STRUCT: StaticSchema = (
    18,
    n0,
    _s144,
    0,
    (_s110,),
    ((3, 0),),
)

DENSE_STRUCT_MAP: StaticSchema = (
    17,
    n1,
    _s145,
    0,
    (_s27, _s28),
    ((3, 0), (GREETING_STRUCT, 0)),
)

FAREWELL: StaticSchema = (
    18,
    n1,
    _s146,
    0,
    (_s147,),
    ((3, {_s71: _s148}),),
)

DIALOG: StaticSchema = (
    18,
    n1,
    _s149,
    0,
    (_s150, _s151, _s152),
    ((3, 0), (3, {_s71: _s110}), (FAREWELL, 0)),
)

DIALOG_LIST: StaticSchema = (
    16,
    n1,
    _s153,
    0,
    (_s1,),
    ((DIALOG, 0),),
)

DIALOG_MAP: StaticSchema = (
    17,
    n1,
    _s154,
    0,
    (_s27, _s28),
    ((3, 0), (DIALOG, 0)),
)

DOCUMENT_VALUED_MAP: StaticSchema = (
    17,
    n1,
    _s155,
    0,
    (_s27, _s28),
    ((3, 0), (lambda: schemas.DOCUMENT, 0)),
)

HEADERS_EVENT: StaticSchema = (
    18,
    n1,
    _s156,
    0,
    (_s157, _s159, _s160, _s161, _s162, _s163, _s164, _s165),
    (
        (2, {_s158: None}),
        (5, {_s158: None}),
        (6, {_s158: None}),
        (7, {_s158: None}),
        (8, {_s158: None}),
        (1, {_s158: None}),
        (3, {_s158: None}),
        (DATE_TIME, {_s158: None}),
    ),
)

STRING_PAYLOAD_EVENT: StaticSchema = (
    18,
    n1,
    _s166,
    0,
    (_s67,),
    ((3, {_s68: None}),),
)

PAYLOAD_STRUCTURE: StaticSchema = (
    18,
    n1,
    _s167,
    0,
    (_s168,),
    ((3, 0),),
)

STRUCTURE_PAYLOAD_EVENT: StaticSchema = (
    18,
    n1,
    _s169,
    0,
    (_s67,),
    ((PAYLOAD_STRUCTURE, {_s68: None}),),
)

PAYLOAD_UNION: StaticSchema = (
    19,
    n1,
    _s170,
    0,
    (_s171,),
    ((3, 0),),
)

UNION_PAYLOAD_EVENT: StaticSchema = (
    18,
    n1,
    _s172,
    0,
    (_s67,),
    ((PAYLOAD_UNION, {_s68: None}),),
)

HEADERS_AND_EXPLICIT_PAYLOAD_EVENT: StaticSchema = (
    18,
    n1,
    _s173,
    0,
    (_s174, _s67),
    ((3, {_s158: None}), (PAYLOAD_STRUCTURE, {_s68: None})),
)

HEADERS_AND_IMPLICIT_PAYLOAD_EVENT: StaticSchema = (
    18,
    n1,
    _s175,
    0,
    (_s174, _s67),
    ((3, {_s158: None}), (3, 0)),
)

ERROR_EVENT: StaticSchema = (
    18,
    n1,
    _s176,
    {_s76: _s77},
    (_s177,),
    ((3, 0),),
)

EVENT_STREAM: StaticSchema = (
    19,
    n1,
    _s178,
    {_s179: None},
    (_s180, _s181, _s182, _s183, _s184, _s185, _s186, _s187),
    (
        (HEADERS_EVENT, 0),
        (BLOB_PAYLOAD_EVENT, 0),
        (STRING_PAYLOAD_EVENT, 0),
        (STRUCTURE_PAYLOAD_EVENT, 0),
        (UNION_PAYLOAD_EVENT, 0),
        (HEADERS_AND_EXPLICIT_PAYLOAD_EVENT, 0),
        (HEADERS_AND_IMPLICIT_PAYLOAD_EVENT, 0),
        (ERROR_EVENT, 0),
    ),
)

DUPLEX_STREAM_INPUT: StaticSchema = (
    18,
    n1,
    _s188,
    {_s30: _s189, _s32: None},
    (_s190,),
    ((EVENT_STREAM, 16),),
)

DUPLEX_STREAM_OUTPUT: StaticSchema = (
    18,
    n1,
    _s191,
    {_s30: _s192, _s95: None},
    (_s190,),
    ((EVENT_STREAM, 16),),
)

DUPLEX_STREAM: StaticOperationSchema = (
    23,
    n1,
    _s802,
    {_s794: MappingProxyType({"method": "POST", "uri": "/DuplexStream"})},
    DUPLEX_STREAM_INPUT,
    DUPLEX_STREAM_OUTPUT,
    (),
)

DUPLEX_STREAM_WITH_DISTINCT_STREAMS_INPUT: StaticSchema = (
    18,
    n1,
    _s193,
    {_s30: _s194, _s32: None},
    (_s190,),
    ((EVENT_STREAM, 16),),
)

DUPLEX_STREAM_WITH_DISTINCT_STREAMS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s198,
    {_s30: _s199, _s95: None},
    (_s190,),
    ((lambda: SINGLETON_EVENT_STREAM, 16),),
)

DUPLEX_STREAM_WITH_DISTINCT_STREAMS: StaticOperationSchema = (
    23,
    n1,
    _s803,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/DuplexStreamWithDistinctStreams"}
        )
    },
    DUPLEX_STREAM_WITH_DISTINCT_STREAMS_INPUT,
    DUPLEX_STREAM_WITH_DISTINCT_STREAMS_OUTPUT,
    (),
)

SINGLETON_EVENT: StaticSchema = (
    18,
    n1,
    _s195,
    0,
    (_s28,),
    ((3, 0),),
)

SINGLETON_EVENT_STREAM: StaticSchema = (
    19,
    n1,
    _s196,
    0,
    (_s197,),
    ((SINGLETON_EVENT, 0),),
)

DUPLEX_STREAM_WITH_INITIAL_MESSAGES_INPUT: StaticSchema = (
    18,
    n1,
    _s200,
    {_s30: _s201, _s32: None},
    (_s202, _s190),
    ((3, {_s80: _s203, _s204: None}), (EVENT_STREAM, 16)),
)

DUPLEX_STREAM_WITH_INITIAL_MESSAGES_OUTPUT: StaticSchema = (
    18,
    n1,
    _s205,
    {_s30: _s206, _s95: None},
    (_s207, _s190),
    ((3, {_s80: _s208, _s204: None}), (EVENT_STREAM, 16)),
)

DUPLEX_STREAM_WITH_INITIAL_MESSAGES: StaticOperationSchema = (
    23,
    n1,
    _s804,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/DuplexStreamWithInitialMessages"}
        )
    },
    DUPLEX_STREAM_WITH_INITIAL_MESSAGES_INPUT,
    DUPLEX_STREAM_WITH_INITIAL_MESSAGES_OUTPUT,
    (lambda: SERVICE_UNAVAILABLE_ERROR,),
)

EMPTY_INPUT_AND_EMPTY_OUTPUT_INPUT: StaticSchema = (
    18,
    n1,
    _s209,
    {_s30: _s210, _s32: None},
)

EMPTY_INPUT_AND_EMPTY_OUTPUT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s211,
    {_s30: _s212, _s95: None},
)

EMPTY_INPUT_AND_EMPTY_OUTPUT: StaticOperationSchema = (
    23,
    n1,
    _s805,
    {_s794: MappingProxyType({"uri": "/EmptyInputAndEmptyOutput", "method": "POST"})},
    EMPTY_INPUT_AND_EMPTY_OUTPUT_INPUT,
    EMPTY_INPUT_AND_EMPTY_OUTPUT_OUTPUT,
    (),
)

FINITE_STREAMING_BLOB: StaticSchema = (
    1,
    n1,
    _s213,
    {_s179: None, _s214: None},
)

FOO_ERROR: StaticSchema = (
    18,
    n1,
    _s215,
    {_s76: _s216, _s78: 500},
)

FRACTIONAL_SECONDS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s217,
    {_s30: _s218, _s95: None},
    (_s101,),
    ((DATE_TIME, 0),),
)

FRACTIONAL_SECONDS_INPUT: StaticSchema = (
    18,
    n1,
    _s526,
    {_s30: _s505, _s32: None},
)

FRACTIONAL_SECONDS: StaticOperationSchema = (
    23,
    n1,
    _s809,
    {_s794: MappingProxyType({"uri": "/FractionalSeconds", "method": "POST"})},
    FRACTIONAL_SECONDS_INPUT,
    FRACTIONAL_SECONDS_OUTPUT,
    (),
)

GREETING_WITH_ERRORS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s219,
    {_s30: _s220, _s95: None},
    (_s151,),
    ((3, {_s80: _s221}),),
)

GREETING_WITH_ERRORS_INPUT: StaticSchema = (
    18,
    n1,
    _s527,
    {_s30: _s505, _s32: None},
)

GREETING_WITH_ERRORS: StaticOperationSchema = (
    23,
    n1,
    _s810,
    {_s794: MappingProxyType({"uri": "/GreetingWithErrors", "method": "PUT"})},
    GREETING_WITH_ERRORS_INPUT,
    GREETING_WITH_ERRORS_OUTPUT,
    (COMPLEX_ERROR, FOO_ERROR, lambda: schemas.INVALID_GREETING),
)

STRING_MAP: StaticSchema = (
    17,
    n0,
    _s222,
    0,
    (_s27, _s28),
    ((3, 0), (3, 0)),
)

HTTP_EMPTY_PREFIX_HEADERS_INPUT: StaticSchema = (
    18,
    n1,
    _s223,
    {_s30: _s224, _s32: None},
    (_s225, _s227),
    ((STRING_MAP, {_s226: _s131}), (3, {_s80: _s90})),
)

HTTP_EMPTY_PREFIX_HEADERS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s228,
    {_s30: _s229, _s95: None},
    (_s225, _s227),
    ((STRING_MAP, {_s226: _s131}), (3, {_s80: _s90})),
)

HTTP_EMPTY_PREFIX_HEADERS: StaticOperationSchema = (
    23,
    n1,
    _s814,
    {_s794: MappingProxyType({"uri": "/HttpEmptyPrefixHeaders", "method": "GET"})},
    HTTP_EMPTY_PREFIX_HEADERS_INPUT,
    HTTP_EMPTY_PREFIX_HEADERS_OUTPUT,
    (),
)

HTTP_PREFIX_HEADERS_IN_RESPONSE_INPUT: StaticSchema = (
    18,
    n1,
    _s230,
    {_s30: _s231, _s32: None},
)

HTTP_PREFIX_HEADERS_IN_RESPONSE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s232,
    {_s30: _s233, _s95: None},
    (_s225,),
    ((STRING_MAP, {_s226: _s131}),),
)

HTTP_PREFIX_HEADERS_IN_RESPONSE: StaticOperationSchema = (
    23,
    n1,
    _s821,
    {_s794: MappingProxyType({"uri": "/HttpPrefixHeadersResponse", "method": "GET"})},
    HTTP_PREFIX_HEADERS_IN_RESPONSE_INPUT,
    HTTP_PREFIX_HEADERS_IN_RESPONSE_OUTPUT,
    (),
)

SERVICE_UNAVAILABLE_ERROR: StaticSchema = (
    18,
    n1,
    _s472,
    {_s76: _s216, _s78: 500},
    (_s177,),
    ((3, 0),),
)
