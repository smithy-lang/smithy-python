from types import MappingProxyType

from smithy_core._schema_compact import StaticOperationSchema, StaticSchema

from . import schemas

n0 = "aws.protocoltests.shared"
_s1 = "member"
_s27 = "key"
_s28 = "value"
n1 = "aws.protocoltests.restjson"
_s30 = "smithy.synthetic#originalShapeId"
_s32 = "smithy.api#input"
_s34 = "smithy.api#httpQuery"
_s67 = "payload"
_s76 = "smithy.api#error"
_s77 = "client"
_s78 = "smithy.api#httpError"
_s80 = "smithy.api#httpHeader"
_s86 = "baz"
_s95 = "smithy.api#output"
_s97 = "smithy.api#timestampFormat"
_s98 = "date-time"
_s174 = "header"
_s190 = "stream"
_s202 = "initialRequestMember"
_s203 = "initial-request-member"
_s204 = "smithy.api#required"
_s226 = "smithy.api#httpPrefixHeaders"
_s234 = "HttpPrefixHeadersInput"
_s235 = "aws.protocoltests.restjson#HttpPrefixHeadersInput"
_s236 = "foo"
_s237 = "x-foo"
_s238 = "fooMap"
_s239 = "x-foo-"
_s240 = "HttpPrefixHeadersOutput"
_s241 = "aws.protocoltests.restjson#HttpPrefixHeadersOutput"
_s242 = "HttpRequestWithFloatLabelsInput"
_s243 = "aws.protocoltests.restjson#HttpRequestWithFloatLabelsInput"
_s244 = "float"
_s245 = "double"
_s246 = "HttpRequestWithGreedyLabelInPathInput"
_s247 = "aws.protocoltests.restjson#HttpRequestWithGreedyLabelInPathInput"
_s248 = "EpochSeconds"
_s249 = "epoch-seconds"
_s250 = "HttpDate"
_s251 = "http-date"
_s252 = "HttpRequestWithLabelsAndTimestampFormatInput"
_s253 = "aws.protocoltests.restjson#HttpRequestWithLabelsAndTimestampFormatInput"
_s254 = "memberEpochSeconds"
_s255 = "smithy.api#httpLabel"
_s256 = "memberHttpDate"
_s257 = "memberDateTime"
_s258 = "defaultFormat"
_s259 = "targetEpochSeconds"
_s260 = "targetHttpDate"
_s261 = "targetDateTime"
_s262 = "HttpRequestWithLabelsInput"
_s263 = "aws.protocoltests.restjson#HttpRequestWithLabelsInput"
_s264 = "string"
_s265 = "short"
_s266 = "integer"
_s267 = "long"
_s268 = "boolean"
_s269 = "timestamp"
_s270 = "HttpRequestWithRegexLiteralInput"
_s271 = "aws.protocoltests.restjson#HttpRequestWithRegexLiteralInput"
_s272 = "str"
_s273 = "HttpResponseCodeOutput"
_s274 = "aws.protocoltests.restjson#HttpResponseCodeOutput"
_s275 = "Status"
_s276 = "IgnoreQueryParamsInResponseOutput"
_s277 = "aws.protocoltests.restjson#IgnoreQueryParamsInResponseOutput"
_s278 = "InputStreamInput"
_s279 = "aws.protocoltests.restjson#InputStreamInput"
_s280 = "InputStreamWithInitialRequestInput"
_s281 = "aws.protocoltests.restjson#InputStreamWithInitialRequestInput"
_s282 = "InvalidGreeting"
_s283 = "Message"
_s284 = "JsonHeaderString"
_s285 = "smithy.api#mediaType"
_s286 = "application/json"
_s287 = "JsonValue"
_s288 = "MalformedAcceptWithGenericStringOutput"
_s289 = "aws.protocoltests.restjson#MalformedAcceptWithGenericStringOutput"
_s290 = "JpegBlob"
_s291 = "image/jpeg"
_s292 = "MalformedAcceptWithPayloadOutput"
_s293 = "aws.protocoltests.restjson#MalformedAcceptWithPayloadOutput"
_s294 = "MalformedBlobInput"
_s295 = "aws.protocoltests.restjson#MalformedBlobInput"
_s296 = "blob"
_s297 = "MalformedBooleanInput"
_s298 = "aws.protocoltests.restjson#MalformedBooleanInput"
_s299 = "booleanInBody"
_s300 = "booleanInPath"
_s301 = "booleanInQuery"
_s302 = "booleanInHeader"
_s303 = "MalformedByteInput"
_s304 = "aws.protocoltests.restjson#MalformedByteInput"
_s305 = "byteInBody"
_s306 = "byteInPath"
_s307 = "byteInQuery"
_s308 = "byteInHeader"
_s309 = "MalformedContentTypeWithGenericStringInput"
_s310 = "aws.protocoltests.restjson#MalformedContentTypeWithGenericStringInput"
_s311 = "MalformedContentTypeWithPayloadInput"
_s312 = "aws.protocoltests.restjson#MalformedContentTypeWithPayloadInput"
_s313 = "MalformedContentTypeWithoutBodyEmptyInputInput"
_s314 = "aws.protocoltests.restjson#MalformedContentTypeWithoutBodyEmptyInputInput"
_s315 = "MalformedDoubleInput"
_s316 = "aws.protocoltests.restjson#MalformedDoubleInput"
_s317 = "doubleInBody"
_s318 = "doubleInPath"
_s319 = "doubleInQuery"
_s320 = "doubleInHeader"
_s321 = "MalformedFloatInput"
_s322 = "aws.protocoltests.restjson#MalformedFloatInput"
_s323 = "floatInBody"
_s324 = "floatInPath"
_s325 = "floatInQuery"
_s326 = "floatInHeader"
_s327 = "MalformedIntegerInput"
_s328 = "aws.protocoltests.restjson#MalformedIntegerInput"
_s329 = "integerInBody"
_s330 = "integerInPath"
_s331 = "integerInQuery"
_s332 = "integerInHeader"
_s333 = "SimpleList"
_s334 = "MalformedListInput"
_s335 = "aws.protocoltests.restjson#MalformedListInput"
_s336 = "bodyList"
_s337 = "MalformedLongInput"
_s338 = "aws.protocoltests.restjson#MalformedLongInput"
_s339 = "longInBody"
_s340 = "longInPath"
_s341 = "longInQuery"
_s342 = "longInHeader"
_s343 = "SimpleMap"
_s344 = "MalformedMapInput"
_s345 = "aws.protocoltests.restjson#MalformedMapInput"
_s346 = "bodyMap"
_s347 = "MalformedRequestBodyInput"
_s348 = "aws.protocoltests.restjson#MalformedRequestBodyInput"
_s349 = "int"
_s350 = "MalformedShortInput"
_s351 = "aws.protocoltests.restjson#MalformedShortInput"
_s352 = "shortInBody"
_s353 = "shortInPath"
_s354 = "shortInQuery"
_s355 = "shortInHeader"
_s356 = "MalformedStringInput"
_s357 = "aws.protocoltests.restjson#MalformedStringInput"
_s358 = "amz-media-typed-header"
_s359 = "MalformedTimestampBodyDateTimeInput"
_s360 = "aws.protocoltests.restjson#MalformedTimestampBodyDateTimeInput"
_s505 = "smithy.api#Unit"
_s553 = "HttpRequestWithFloatLabelsOutput"
_s554 = "HttpRequestWithGreedyLabelInPathOutput"
_s555 = "HttpRequestWithLabelsOutput"
_s556 = "HttpRequestWithLabelsAndTimestampFormatOutput"
_s557 = "HttpRequestWithRegexLiteralOutput"
_s558 = "HttpResponseCodeInput"
_s562 = "IgnoreQueryParamsInResponseInput"
_s602 = "InputStreamOutput"
_s603 = "InputStreamWithInitialRequestOutput"
_s663 = "MalformedAcceptWithGenericStringInput"
_s664 = "MalformedAcceptWithPayloadInput"
_s665 = "MalformedBlobOutput"
_s666 = "MalformedBooleanOutput"
_s667 = "MalformedByteOutput"
_s670 = "MalformedContentTypeWithGenericStringOutput"
_s671 = "MalformedContentTypeWithPayloadOutput"
_s674 = "MalformedContentTypeWithoutBodyEmptyInputOutput"
_s675 = "MalformedDoubleOutput"
_s676 = "MalformedFloatOutput"
_s677 = "MalformedIntegerOutput"
_s678 = "MalformedListOutput"
_s679 = "MalformedLongOutput"
_s680 = "MalformedMapOutput"
_s681 = "MalformedRequestBodyOutput"
_s682 = "MalformedShortOutput"
_s683 = "MalformedStringOutput"
_s684 = "MalformedTimestampBodyDateTimeOutput"
_s794 = "smithy.api#http"
_s820 = "HttpPrefixHeaders"
_s823 = "HttpRequestWithFloatLabels"
_s824 = "HttpRequestWithGreedyLabelInPath"
_s825 = "HttpRequestWithLabels"
_s826 = "HttpRequestWithLabelsAndTimestampFormat"
_s827 = "HttpRequestWithRegexLiteral"
_s828 = "HttpResponseCode"
_s830 = "IgnoreQueryParamsInResponse"
_s832 = "InputStream"
_s833 = "InputStreamWithInitialRequest"
_s842 = "MalformedAcceptWithGenericString"
_s843 = "MalformedAcceptWithPayload"
_s844 = "MalformedBlob"
_s845 = "MalformedBoolean"
_s846 = "MalformedByte"
_s848 = "MalformedContentTypeWithGenericString"
_s849 = "MalformedContentTypeWithPayload"
_s851 = "MalformedContentTypeWithoutBodyEmptyInput"
_s852 = "MalformedDouble"
_s853 = "MalformedFloat"
_s854 = "MalformedInteger"
_s855 = "MalformedList"
_s856 = "MalformedLong"
_s857 = "MalformedMap"
_s858 = "MalformedRequestBody"
_s859 = "MalformedShort"
_s860 = "MalformedString"
_s861 = "MalformedTimestampBodyDateTime"

HTTP_PREFIX_HEADERS_INPUT: StaticSchema = (
    18,
    n1,
    _s234,
    {_s30: _s235, _s32: None},
    (_s236, _s238),
    ((3, {_s80: _s237}), (lambda: schemas.STRING_MAP, {_s226: _s239})),
)

HTTP_PREFIX_HEADERS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s240,
    {_s30: _s241, _s95: None},
    (_s236, _s238),
    ((3, {_s80: _s237}), (lambda: schemas.STRING_MAP, {_s226: _s239})),
)

HTTP_PREFIX_HEADERS: StaticOperationSchema = (
    23,
    n1,
    _s820,
    {_s794: MappingProxyType({"uri": "/HttpPrefixHeaders", "method": "GET"})},
    HTTP_PREFIX_HEADERS_INPUT,
    HTTP_PREFIX_HEADERS_OUTPUT,
    (),
)

HTTP_REQUEST_WITH_FLOAT_LABELS_INPUT: StaticSchema = (
    18,
    n1,
    _s242,
    {_s30: _s243, _s32: None},
    (_s244, _s245),
    ((9, 9), (10, 9)),
)

HTTP_REQUEST_WITH_FLOAT_LABELS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s553,
    {_s30: _s505, _s95: None},
)

HTTP_REQUEST_WITH_FLOAT_LABELS: StaticOperationSchema = (
    23,
    n1,
    _s823,
    {
        _s794: MappingProxyType(
            {"method": "GET", "uri": "/FloatHttpLabels/{float}/{double}"}
        )
    },
    HTTP_REQUEST_WITH_FLOAT_LABELS_INPUT,
    HTTP_REQUEST_WITH_FLOAT_LABELS_OUTPUT,
    (),
)

HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH_INPUT: StaticSchema = (
    18,
    n1,
    _s246,
    {_s30: _s247, _s32: None},
    (_s236, _s86),
    ((3, 9), (3, 9)),
)

HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH_OUTPUT: StaticSchema = (
    18,
    n1,
    _s554,
    {_s30: _s505, _s95: None},
)

HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH: StaticOperationSchema = (
    23,
    n1,
    _s824,
    {
        _s794: MappingProxyType(
            {
                "method": "GET",
                "uri": "/HttpRequestWithGreedyLabelInPath/foo/{foo}/baz/{baz+}",
            }
        )
    },
    HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH_INPUT,
    HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH_OUTPUT,
    (),
)

EPOCH_SECONDS: StaticSchema = (
    4,
    n0,
    _s248,
    {_s97: _s249},
)

HTTP_DATE: StaticSchema = (
    4,
    n0,
    _s250,
    {_s97: _s251},
)

HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT_INPUT: StaticSchema = (
    18,
    n1,
    _s252,
    {_s30: _s253, _s32: None},
    (_s254, _s256, _s257, _s258, _s259, _s260, _s261),
    (
        (4, {_s97: _s249, _s255: None, _s204: None}),
        (4, {_s97: _s251, _s255: None, _s204: None}),
        (4, {_s97: _s98, _s255: None, _s204: None}),
        (4, 9),
        (EPOCH_SECONDS, 9),
        (HTTP_DATE, 9),
        (lambda: schemas.DATE_TIME, 9),
    ),
)

HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s556,
    {_s30: _s505, _s95: None},
)

HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT: StaticOperationSchema = (
    23,
    n1,
    _s826,
    {
        _s794: MappingProxyType(
            {
                "method": "GET",
                "uri": "/HttpRequestWithLabelsAndTimestampFormat/{memberEpochSeconds}/{memberHttpDate}/{memberDateTime}/{defaultFormat}/{targetEpochSeconds}/{targetHttpDate}/{targetDateTime}",
            }
        )
    },
    HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT_INPUT,
    HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT_OUTPUT,
    (),
)

HTTP_REQUEST_WITH_LABELS_INPUT: StaticSchema = (
    18,
    n1,
    _s262,
    {_s30: _s263, _s32: None},
    (_s264, _s265, _s266, _s267, _s244, _s245, _s268, _s269),
    ((3, 9), (6, 9), (7, 9), (8, 9), (9, 9), (10, 9), (2, 9), (4, 9)),
)

HTTP_REQUEST_WITH_LABELS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s555,
    {_s30: _s505, _s95: None},
)

HTTP_REQUEST_WITH_LABELS: StaticOperationSchema = (
    23,
    n1,
    _s825,
    {
        _s794: MappingProxyType(
            {
                "method": "GET",
                "uri": "/HttpRequestWithLabels/{string}/{short}/{integer}/{long}/{float}/{double}/{boolean}/{timestamp}",
            }
        )
    },
    HTTP_REQUEST_WITH_LABELS_INPUT,
    HTTP_REQUEST_WITH_LABELS_OUTPUT,
    (),
)

HTTP_REQUEST_WITH_REGEX_LITERAL_INPUT: StaticSchema = (
    18,
    n1,
    _s270,
    {_s30: _s271, _s32: None},
    (_s272,),
    ((3, 9),),
)

HTTP_REQUEST_WITH_REGEX_LITERAL_OUTPUT: StaticSchema = (
    18,
    n1,
    _s557,
    {_s30: _s505, _s95: None},
)

HTTP_REQUEST_WITH_REGEX_LITERAL: StaticOperationSchema = (
    23,
    n1,
    _s827,
    {_s794: MappingProxyType({"method": "GET", "uri": "/ReDosLiteral/{str}/(a+)+"})},
    HTTP_REQUEST_WITH_REGEX_LITERAL_INPUT,
    HTTP_REQUEST_WITH_REGEX_LITERAL_OUTPUT,
    (),
)

HTTP_RESPONSE_CODE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s273,
    {_s30: _s274, _s95: None},
    (_s275,),
    ((7, 128),),
)

HTTP_RESPONSE_CODE_INPUT: StaticSchema = (
    18,
    n1,
    _s558,
    {_s30: _s505, _s32: None},
)

HTTP_RESPONSE_CODE: StaticOperationSchema = (
    23,
    n1,
    _s828,
    {_s794: MappingProxyType({"uri": "/HttpResponseCode", "method": "PUT"})},
    HTTP_RESPONSE_CODE_INPUT,
    HTTP_RESPONSE_CODE_OUTPUT,
    (),
)

IGNORE_QUERY_PARAMS_IN_RESPONSE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s276,
    {_s30: _s277, _s95: None},
    (_s86,),
    ((3, {_s34: _s86}),),
)

IGNORE_QUERY_PARAMS_IN_RESPONSE_INPUT: StaticSchema = (
    18,
    n1,
    _s562,
    {_s30: _s505, _s32: None},
)

IGNORE_QUERY_PARAMS_IN_RESPONSE: StaticOperationSchema = (
    23,
    n1,
    _s830,
    {_s794: MappingProxyType({"uri": "/IgnoreQueryParamsInResponse", "method": "GET"})},
    IGNORE_QUERY_PARAMS_IN_RESPONSE_INPUT,
    IGNORE_QUERY_PARAMS_IN_RESPONSE_OUTPUT,
    (),
)

INPUT_STREAM_INPUT: StaticSchema = (
    18,
    n1,
    _s278,
    {_s30: _s279, _s32: None},
    (_s190,),
    ((lambda: schemas.EVENT_STREAM, 16),),
)

INPUT_STREAM_OUTPUT: StaticSchema = (
    18,
    n1,
    _s602,
    {_s30: _s505, _s95: None},
)

INPUT_STREAM: StaticOperationSchema = (
    23,
    n1,
    _s832,
    {_s794: MappingProxyType({"method": "POST", "uri": "/InputStream"})},
    INPUT_STREAM_INPUT,
    INPUT_STREAM_OUTPUT,
    (),
)

INPUT_STREAM_WITH_INITIAL_REQUEST_INPUT: StaticSchema = (
    18,
    n1,
    _s280,
    {_s30: _s281, _s32: None},
    (_s202, _s190),
    ((3, {_s80: _s203, _s204: None}), (lambda: schemas.EVENT_STREAM, 16)),
)

INPUT_STREAM_WITH_INITIAL_REQUEST_OUTPUT: StaticSchema = (
    18,
    n1,
    _s603,
    {_s30: _s505, _s95: None},
)

INPUT_STREAM_WITH_INITIAL_REQUEST: StaticOperationSchema = (
    23,
    n1,
    _s833,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/InputStreamWithInitialRequest"}
        )
    },
    INPUT_STREAM_WITH_INITIAL_REQUEST_INPUT,
    INPUT_STREAM_WITH_INITIAL_REQUEST_OUTPUT,
    (),
)

INVALID_GREETING: StaticSchema = (
    18,
    n1,
    _s282,
    {_s76: _s77, _s78: 400},
    (_s283,),
    ((3, 0),),
)

JSON_HEADER_STRING: StaticSchema = (
    3,
    n1,
    _s284,
    {_s285: _s286},
)

JSON_VALUE: StaticSchema = (
    3,
    n1,
    _s287,
    {_s285: _s286},
)

MALFORMED_ACCEPT_WITH_GENERIC_STRING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s288,
    {_s30: _s289, _s95: None},
    (_s67,),
    ((3, 16),),
)

MALFORMED_ACCEPT_WITH_GENERIC_STRING_INPUT: StaticSchema = (
    18,
    n1,
    _s663,
    {_s30: _s505, _s32: None},
)

MALFORMED_ACCEPT_WITH_GENERIC_STRING: StaticOperationSchema = (
    23,
    n1,
    _s842,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/MalformedAcceptWithGenericString"}
        )
    },
    MALFORMED_ACCEPT_WITH_GENERIC_STRING_INPUT,
    MALFORMED_ACCEPT_WITH_GENERIC_STRING_OUTPUT,
    (),
)

JPEG_BLOB: StaticSchema = (
    1,
    n0,
    _s290,
    {_s285: _s291},
)

MALFORMED_ACCEPT_WITH_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s292,
    {_s30: _s293, _s95: None},
    (_s67,),
    ((JPEG_BLOB, 16),),
)

MALFORMED_ACCEPT_WITH_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s664,
    {_s30: _s505, _s32: None},
)

MALFORMED_ACCEPT_WITH_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s843,
    {_s794: MappingProxyType({"method": "POST", "uri": "/MalformedAcceptWithPayload"})},
    MALFORMED_ACCEPT_WITH_PAYLOAD_INPUT,
    MALFORMED_ACCEPT_WITH_PAYLOAD_OUTPUT,
    (),
)

MALFORMED_BLOB_INPUT: StaticSchema = (
    18,
    n1,
    _s294,
    {_s30: _s295, _s32: None},
    (_s296,),
    ((1, 0),),
)

MALFORMED_BLOB_OUTPUT: StaticSchema = (
    18,
    n1,
    _s665,
    {_s30: _s505, _s95: None},
)

MALFORMED_BLOB: StaticOperationSchema = (
    23,
    n1,
    _s844,
    {_s794: MappingProxyType({"uri": "/MalformedBlob", "method": "POST"})},
    MALFORMED_BLOB_INPUT,
    MALFORMED_BLOB_OUTPUT,
    (),
)

MALFORMED_BOOLEAN_INPUT: StaticSchema = (
    18,
    n1,
    _s297,
    {_s30: _s298, _s32: None},
    (_s299, _s300, _s301, _s302),
    ((2, 0), (2, 9), (2, {_s34: _s301}), (2, {_s80: _s302})),
)

MALFORMED_BOOLEAN_OUTPUT: StaticSchema = (
    18,
    n1,
    _s666,
    {_s30: _s505, _s95: None},
)

MALFORMED_BOOLEAN: StaticOperationSchema = (
    23,
    n1,
    _s845,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedBoolean/{booleanInPath}", "method": "POST"}
        )
    },
    MALFORMED_BOOLEAN_INPUT,
    MALFORMED_BOOLEAN_OUTPUT,
    (),
)

MALFORMED_BYTE_INPUT: StaticSchema = (
    18,
    n1,
    _s303,
    {_s30: _s304, _s32: None},
    (_s305, _s306, _s307, _s308),
    ((5, 0), (5, 9), (5, {_s34: _s307}), (5, {_s80: _s308})),
)

MALFORMED_BYTE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s667,
    {_s30: _s505, _s95: None},
)

MALFORMED_BYTE: StaticOperationSchema = (
    23,
    n1,
    _s846,
    {_s794: MappingProxyType({"uri": "/MalformedByte/{byteInPath}", "method": "POST"})},
    MALFORMED_BYTE_INPUT,
    MALFORMED_BYTE_OUTPUT,
    (),
)

MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING_INPUT: StaticSchema = (
    18,
    n1,
    _s309,
    {_s30: _s310, _s32: None},
    (_s67,),
    ((3, 16),),
)

MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s670,
    {_s30: _s505, _s95: None},
)

MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING: StaticOperationSchema = (
    23,
    n1,
    _s848,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/MalformedContentTypeWithGenericString"}
        )
    },
    MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING_INPUT,
    MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING_OUTPUT,
    (),
)

MALFORMED_CONTENT_TYPE_WITH_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s311,
    {_s30: _s312, _s32: None},
    (_s67,),
    ((JPEG_BLOB, 16),),
)

MALFORMED_CONTENT_TYPE_WITH_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s671,
    {_s30: _s505, _s95: None},
)

MALFORMED_CONTENT_TYPE_WITH_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s849,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/MalformedContentTypeWithPayload"}
        )
    },
    MALFORMED_CONTENT_TYPE_WITH_PAYLOAD_INPUT,
    MALFORMED_CONTENT_TYPE_WITH_PAYLOAD_OUTPUT,
    (),
)

MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT_INPUT: StaticSchema = (
    18,
    n1,
    _s313,
    {_s30: _s314, _s32: None},
    (_s174,),
    ((3, {_s80: _s174}),),
)

MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s674,
    {_s30: _s505, _s95: None},
)

MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT: StaticOperationSchema = (
    23,
    n1,
    _s851,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/MalformedContentTypeWithoutBodyEmptyInput"}
        )
    },
    MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT_INPUT,
    MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT_OUTPUT,
    (),
)

MALFORMED_DOUBLE_INPUT: StaticSchema = (
    18,
    n1,
    _s315,
    {_s30: _s316, _s32: None},
    (_s317, _s318, _s319, _s320),
    ((10, 0), (10, 9), (10, {_s34: _s319}), (10, {_s80: _s320})),
)

MALFORMED_DOUBLE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s675,
    {_s30: _s505, _s95: None},
)

MALFORMED_DOUBLE: StaticOperationSchema = (
    23,
    n1,
    _s852,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedDouble/{doubleInPath}", "method": "POST"}
        )
    },
    MALFORMED_DOUBLE_INPUT,
    MALFORMED_DOUBLE_OUTPUT,
    (),
)

MALFORMED_FLOAT_INPUT: StaticSchema = (
    18,
    n1,
    _s321,
    {_s30: _s322, _s32: None},
    (_s323, _s324, _s325, _s326),
    ((9, 0), (9, 9), (9, {_s34: _s325}), (9, {_s80: _s326})),
)

MALFORMED_FLOAT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s676,
    {_s30: _s505, _s95: None},
)

MALFORMED_FLOAT: StaticOperationSchema = (
    23,
    n1,
    _s853,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedFloat/{floatInPath}", "method": "POST"}
        )
    },
    MALFORMED_FLOAT_INPUT,
    MALFORMED_FLOAT_OUTPUT,
    (),
)

MALFORMED_INTEGER_INPUT: StaticSchema = (
    18,
    n1,
    _s327,
    {_s30: _s328, _s32: None},
    (_s329, _s330, _s331, _s332),
    ((7, 0), (7, 9), (7, {_s34: _s331}), (7, {_s80: _s332})),
)

MALFORMED_INTEGER_OUTPUT: StaticSchema = (
    18,
    n1,
    _s677,
    {_s30: _s505, _s95: None},
)

MALFORMED_INTEGER: StaticOperationSchema = (
    23,
    n1,
    _s854,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedInteger/{integerInPath}", "method": "POST"}
        )
    },
    MALFORMED_INTEGER_INPUT,
    MALFORMED_INTEGER_OUTPUT,
    (),
)

SIMPLE_LIST: StaticSchema = (
    16,
    n1,
    _s333,
    0,
    (_s1,),
    ((3, 0),),
)

MALFORMED_LIST_INPUT: StaticSchema = (
    18,
    n1,
    _s334,
    {_s30: _s335, _s32: None},
    (_s336,),
    ((SIMPLE_LIST, 0),),
)

MALFORMED_LIST_OUTPUT: StaticSchema = (
    18,
    n1,
    _s678,
    {_s30: _s505, _s95: None},
)

MALFORMED_LIST: StaticOperationSchema = (
    23,
    n1,
    _s855,
    {_s794: MappingProxyType({"uri": "/MalformedList", "method": "POST"})},
    MALFORMED_LIST_INPUT,
    MALFORMED_LIST_OUTPUT,
    (),
)

MALFORMED_LONG_INPUT: StaticSchema = (
    18,
    n1,
    _s337,
    {_s30: _s338, _s32: None},
    (_s339, _s340, _s341, _s342),
    ((8, 0), (8, 9), (8, {_s34: _s341}), (8, {_s80: _s342})),
)

MALFORMED_LONG_OUTPUT: StaticSchema = (
    18,
    n1,
    _s679,
    {_s30: _s505, _s95: None},
)

MALFORMED_LONG: StaticOperationSchema = (
    23,
    n1,
    _s856,
    {_s794: MappingProxyType({"uri": "/MalformedLong/{longInPath}", "method": "POST"})},
    MALFORMED_LONG_INPUT,
    MALFORMED_LONG_OUTPUT,
    (),
)

SIMPLE_MAP: StaticSchema = (
    17,
    n1,
    _s343,
    0,
    (_s27, _s28),
    ((3, 0), (3, 0)),
)

MALFORMED_MAP_INPUT: StaticSchema = (
    18,
    n1,
    _s344,
    {_s30: _s345, _s32: None},
    (_s346,),
    ((SIMPLE_MAP, 0),),
)

MALFORMED_MAP_OUTPUT: StaticSchema = (
    18,
    n1,
    _s680,
    {_s30: _s505, _s95: None},
)

MALFORMED_MAP: StaticOperationSchema = (
    23,
    n1,
    _s857,
    {_s794: MappingProxyType({"uri": "/MalformedMap", "method": "POST"})},
    MALFORMED_MAP_INPUT,
    MALFORMED_MAP_OUTPUT,
    (),
)

MALFORMED_REQUEST_BODY_INPUT: StaticSchema = (
    18,
    n1,
    _s347,
    {_s30: _s348, _s32: None},
    (_s349, _s244),
    ((7, 0), (9, 0)),
)

MALFORMED_REQUEST_BODY_OUTPUT: StaticSchema = (
    18,
    n1,
    _s681,
    {_s30: _s505, _s95: None},
)

MALFORMED_REQUEST_BODY: StaticOperationSchema = (
    23,
    n1,
    _s858,
    {_s794: MappingProxyType({"uri": "/MalformedRequestBody", "method": "POST"})},
    MALFORMED_REQUEST_BODY_INPUT,
    MALFORMED_REQUEST_BODY_OUTPUT,
    (),
)

MALFORMED_SHORT_INPUT: StaticSchema = (
    18,
    n1,
    _s350,
    {_s30: _s351, _s32: None},
    (_s352, _s353, _s354, _s355),
    ((6, 0), (6, 9), (6, {_s34: _s354}), (6, {_s80: _s355})),
)

MALFORMED_SHORT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s682,
    {_s30: _s505, _s95: None},
)

MALFORMED_SHORT: StaticOperationSchema = (
    23,
    n1,
    _s859,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedShort/{shortInPath}", "method": "POST"}
        )
    },
    MALFORMED_SHORT_INPUT,
    MALFORMED_SHORT_OUTPUT,
    (),
)

MALFORMED_STRING_INPUT: StaticSchema = (
    18,
    n1,
    _s356,
    {_s30: _s357, _s32: None},
    (_s296,),
    ((JSON_HEADER_STRING, {_s80: _s358}),),
)

MALFORMED_STRING_OUTPUT: StaticSchema = (
    18,
    n1,
    _s683,
    {_s30: _s505, _s95: None},
)

MALFORMED_STRING: StaticOperationSchema = (
    23,
    n1,
    _s860,
    {_s794: MappingProxyType({"uri": "/MalformedString", "method": "POST"})},
    MALFORMED_STRING_INPUT,
    MALFORMED_STRING_OUTPUT,
    (),
)

MALFORMED_TIMESTAMP_BODY_DATE_TIME_INPUT: StaticSchema = (
    18,
    n1,
    _s359,
    {_s30: _s360, _s32: None},
    (_s269,),
    ((4, {_s97: _s98, _s204: None}),),
)

MALFORMED_TIMESTAMP_BODY_DATE_TIME_OUTPUT: StaticSchema = (
    18,
    n1,
    _s684,
    {_s30: _s505, _s95: None},
)

MALFORMED_TIMESTAMP_BODY_DATE_TIME: StaticOperationSchema = (
    23,
    n1,
    _s861,
    {
        _s794: MappingProxyType(
            {"uri": "/MalformedTimestampBodyDateTime", "method": "POST"}
        )
    },
    MALFORMED_TIMESTAMP_BODY_DATE_TIME_INPUT,
    MALFORMED_TIMESTAMP_BODY_DATE_TIME_OUTPUT,
    (),
)
