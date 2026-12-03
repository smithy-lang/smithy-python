from types import MappingProxyType

from smithy_core._schema_compact import StaticOperationSchema, StaticSchema

from . import schemas

n0 = "aws.protocoltests.shared"
_s1 = "member"
_s10 = "smithy.api#enumValue"
_s27 = "key"
_s28 = "value"
n1 = "aws.protocoltests.restjson"
_s30 = "smithy.synthetic#originalShapeId"
_s32 = "smithy.api#input"
_s34 = "smithy.api#httpQuery"
_s67 = "payload"
_s71 = "smithy.api#default"
_s73 = "smithy.api#jsonName"
_s80 = "smithy.api#httpHeader"
_s86 = "baz"
_s95 = "smithy.api#output"
_s103 = "Document"
_s131 = ""
_s151 = "greeting"
_s179 = "smithy.api#streaming"
_s236 = "foo"
_s285 = "smithy.api#mediaType"
_s296 = "blob"
_s395 = "stringValue"
_s439 = "data"
_s448 = "bar"
_s462 = "QueryMap"
_s463 = "QueryParamsAsStringListMapInput"
_s464 = "aws.protocoltests.restjson#QueryParamsAsStringListMapInput"
_s465 = "qux"
_s466 = "corge"
_s467 = "QueryPrecedenceInput"
_s468 = "aws.protocoltests.restjson#QueryPrecedenceInput"
_s469 = "ResponseCodeRequiredOutput"
_s470 = "aws.protocoltests.restjson#ResponseCodeRequiredOutput"
_s471 = "responseCode"
_s473 = "SparseBooleanMap"
_s474 = "SparseNumberMap"
_s475 = "SparseSetMap"
_s476 = "SparseStructMap"
_s477 = "StreamingBlob"
_s478 = "StreamingTextPlainBlob"
_s479 = "text/plain"
_s480 = "StreamingTraitsRequireLengthInput"
_s481 = "aws.protocoltests.restjson#StreamingTraitsRequireLengthInput"
_s482 = "X-Foo"
_s483 = "smithy.api#httpPayload"
_s484 = "StringEnum"
_s485 = "V"
_s486 = "enumvalue"
_s487 = "StructureListMember"
_s488 = "a"
_s489 = "b"
_s490 = "other"
_s491 = "StructureList"
_s492 = "TestConfig"
_s493 = "timeout"
_s494 = "UnionPayload"
_s495 = "FooEnumMap"
_s496 = "FooEnumSet"
_s497 = "IntegerEnumMap"
_s498 = "IntegerEnumSet"
_s499 = "NestedStringList"
_s500 = "SparseShortList"
_s501 = "SparseStringList"
_s502 = "SparseStringMap"
_s503 = "TextPlainBlob"
_s505 = "smithy.api#Unit"
_s509 = "DocumentTypeInput"
_s510 = "aws.protocoltests.restjson#DocumentTypeInputOutput"
_s511 = "documentValue"
_s512 = "DocumentTypeOutput"
_s513 = "DocumentTypeAsMapValueInput"
_s514 = "aws.protocoltests.restjson#DocumentTypeAsMapValueInputOutput"
_s515 = "docValuedMap"
_s516 = "DocumentTypeAsMapValueOutput"
_s517 = "DocumentTypeAsPayloadInput"
_s518 = "aws.protocoltests.restjson#DocumentTypeAsPayloadInputOutput"
_s519 = "DocumentTypeAsPayloadOutput"
_s520 = "EndpointOperationInput"
_s521 = "EndpointOperationOutput"
_s522 = "EndpointWithHostLabelOperationInput"
_s523 = "aws.protocoltests.restjson#HostLabelInput"
_s524 = "label"
_s525 = "EndpointWithHostLabelOperationOutput"
_s528 = "HostWithPathOperationInput"
_s529 = "HostWithPathOperationOutput"
_s530 = "HttpChecksumRequiredInput"
_s531 = "aws.protocoltests.restjson#HttpChecksumRequiredInputOutput"
_s532 = "HttpChecksumRequiredOutput"
_s533 = "HttpEnumPayloadInput"
_s534 = "aws.protocoltests.restjson#EnumPayloadInput"
_s535 = "HttpEnumPayloadOutput"
_s536 = "HttpPayloadTraitsInput"
_s537 = "aws.protocoltests.restjson#HttpPayloadTraitsInputOutput"
_s538 = "HttpPayloadTraitsOutput"
_s539 = "HttpPayloadTraitsWithMediaTypeInput"
_s540 = "aws.protocoltests.restjson#HttpPayloadTraitsWithMediaTypeInputOutput"
_s541 = "HttpPayloadTraitsWithMediaTypeOutput"
_s542 = "HttpPayloadWithStructureInput"
_s543 = "aws.protocoltests.restjson#HttpPayloadWithStructureInputOutput"
_s544 = "nested"
_s545 = "HttpPayloadWithStructureOutput"
_s546 = "HttpPayloadWithUnionInput"
_s547 = "aws.protocoltests.restjson#HttpPayloadWithUnionInputOutput"
_s548 = "HttpPayloadWithUnionOutput"
_s549 = "HttpQueryParamsOnlyOperationInput"
_s550 = "aws.protocoltests.restjson#HttpQueryParamsOnlyInput"
_s551 = "queryMap"
_s552 = "HttpQueryParamsOnlyOperationOutput"
_s559 = "HttpStringPayloadInput"
_s560 = "aws.protocoltests.restjson#StringPayloadInput"
_s561 = "HttpStringPayloadOutput"
_s563 = "InputAndOutputWithHeadersInput"
_s564 = "aws.protocoltests.restjson#InputAndOutputWithHeadersIO"
_s565 = "headerString"
_s566 = "X-String"
_s567 = "headerByte"
_s568 = "X-Byte"
_s569 = "headerShort"
_s570 = "X-Short"
_s571 = "headerInteger"
_s572 = "X-Integer"
_s573 = "headerLong"
_s574 = "X-Long"
_s575 = "headerFloat"
_s576 = "X-Float"
_s577 = "headerDouble"
_s578 = "X-Double"
_s579 = "headerTrueBool"
_s580 = "X-Boolean1"
_s581 = "headerFalseBool"
_s582 = "X-Boolean2"
_s583 = "headerStringList"
_s584 = "X-StringList"
_s585 = "headerStringSet"
_s586 = "X-StringSet"
_s587 = "headerIntegerList"
_s588 = "X-IntegerList"
_s589 = "headerBooleanList"
_s590 = "X-BooleanList"
_s591 = "headerTimestampList"
_s592 = "X-TimestampList"
_s593 = "headerEnum"
_s594 = "X-Enum"
_s595 = "headerEnumList"
_s596 = "X-EnumList"
_s597 = "headerIntegerEnum"
_s598 = "X-IntegerEnum"
_s599 = "headerIntegerEnumList"
_s600 = "X-IntegerEnumList"
_s601 = "InputAndOutputWithHeadersOutput"
_s604 = "JsonBlobsInput"
_s605 = "aws.protocoltests.restjson#JsonBlobsInputOutput"
_s606 = "JsonBlobsOutput"
_s607 = "JsonEnumsInput"
_s608 = "aws.protocoltests.restjson#JsonEnumsInputOutput"
_s609 = "fooEnum1"
_s610 = "fooEnum2"
_s611 = "fooEnum3"
_s612 = "fooEnumList"
_s613 = "fooEnumSet"
_s614 = "fooEnumMap"
_s615 = "JsonEnumsOutput"
_s616 = "JsonIntEnumsInput"
_s617 = "aws.protocoltests.restjson#JsonIntEnumsInputOutput"
_s618 = "integerEnum1"
_s619 = "integerEnum2"
_s620 = "integerEnum3"
_s621 = "integerEnumList"
_s622 = "integerEnumSet"
_s623 = "integerEnumMap"
_s624 = "JsonIntEnumsOutput"
_s715 = "QueryParamsAsStringListMapOutput"
_s716 = "QueryPrecedenceOutput"
_s723 = "ResponseCodeRequiredInput"
_s752 = "StreamingTraitsRequireLengthOutput"
_s794 = "smithy.api#http"
_s799 = "DocumentType"
_s800 = "DocumentTypeAsMapValue"
_s801 = "DocumentTypeAsPayload"
_s806 = "EndpointOperation"
_s807 = "smithy.api#endpoint"
_s808 = "EndpointWithHostLabelOperation"
_s811 = "HostWithPathOperation"
_s812 = "HttpChecksumRequired"
_s813 = "smithy.api#httpChecksumRequired"
_s815 = "HttpEnumPayload"
_s816 = "HttpPayloadTraits"
_s817 = "HttpPayloadTraitsWithMediaType"
_s818 = "HttpPayloadWithStructure"
_s819 = "HttpPayloadWithUnion"
_s822 = "HttpQueryParamsOnlyOperation"
_s829 = "HttpStringPayload"
_s831 = "InputAndOutputWithHeaders"
_s834 = "JsonBlobs"
_s835 = "JsonEnums"
_s836 = "JsonIntEnums"
_s890 = "QueryParamsAsStringListMap"
_s891 = "QueryPrecedence"
_s894 = "ResponseCodeRequired"
_s899 = "StreamingTraitsRequireLength"

DOCUMENT: StaticSchema = (
    13,
    n1,
    _s103,
    0,
)

QUERY_MAP: StaticSchema = (
    17,
    n1,
    _s462,
    0,
    (_s27, _s28),
    ((3, 0), (3, 0)),
)

QUERY_PARAMS_AS_STRING_LIST_MAP_INPUT: StaticSchema = (
    18,
    n1,
    _s463,
    {_s30: _s464, _s32: None},
    (_s465, _s236),
    ((3, {_s34: _s466}), (lambda: schemas.STRING_LIST_MAP, 1024)),
)

QUERY_PARAMS_AS_STRING_LIST_MAP_OUTPUT: StaticSchema = (
    18,
    n1,
    _s715,
    {_s30: _s505, _s95: None},
)

QUERY_PARAMS_AS_STRING_LIST_MAP: StaticOperationSchema = (
    23,
    n1,
    _s890,
    {_s794: MappingProxyType({"uri": "/StringListMap", "method": "POST"})},
    QUERY_PARAMS_AS_STRING_LIST_MAP_INPUT,
    QUERY_PARAMS_AS_STRING_LIST_MAP_OUTPUT,
    (),
)

QUERY_PRECEDENCE_INPUT: StaticSchema = (
    18,
    n1,
    _s467,
    {_s30: _s468, _s32: None},
    (_s236, _s86),
    ((3, {_s34: _s448}), (lambda: schemas.STRING_MAP, 1024)),
)

QUERY_PRECEDENCE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s716,
    {_s30: _s505, _s95: None},
)

QUERY_PRECEDENCE: StaticOperationSchema = (
    23,
    n1,
    _s891,
    {_s794: MappingProxyType({"uri": "/Precedence", "method": "POST"})},
    QUERY_PRECEDENCE_INPUT,
    QUERY_PRECEDENCE_OUTPUT,
    (),
)

RESPONSE_CODE_REQUIRED_OUTPUT: StaticSchema = (
    18,
    n1,
    _s469,
    {_s30: _s470, _s95: None},
    (_s471,),
    ((7, 129),),
)

RESPONSE_CODE_REQUIRED_INPUT: StaticSchema = (
    18,
    n1,
    _s723,
    {_s30: _s505, _s32: None},
)

RESPONSE_CODE_REQUIRED: StaticOperationSchema = (
    23,
    n1,
    _s894,
    {
        _s794: MappingProxyType(
            {"method": "GET", "uri": "/responseCodeRequired", "code": 200}
        )
    },
    RESPONSE_CODE_REQUIRED_INPUT,
    RESPONSE_CODE_REQUIRED_OUTPUT,
    (),
)

SPARSE_BOOLEAN_MAP: StaticSchema = (
    17,
    n1,
    _s473,
    64,
    (_s27, _s28),
    ((3, 0), (2, 0)),
)

SPARSE_NUMBER_MAP: StaticSchema = (
    17,
    n1,
    _s474,
    64,
    (_s27, _s28),
    ((3, 0), (7, 0)),
)

SPARSE_SET_MAP: StaticSchema = (
    17,
    n1,
    _s475,
    64,
    (_s27, _s28),
    ((3, 0), (lambda: schemas.STRING_SET, 0)),
)

SPARSE_STRUCT_MAP: StaticSchema = (
    17,
    n1,
    _s476,
    64,
    (_s27, _s28),
    ((3, 0), (lambda: schemas.GREETING_STRUCT, 0)),
)

STREAMING_BLOB: StaticSchema = (
    1,
    n1,
    _s477,
    {_s179: None},
)

STREAMING_TEXT_PLAIN_BLOB: StaticSchema = (
    1,
    n1,
    _s478,
    {_s285: _s479, _s179: None},
)

STREAMING_TRAITS_REQUIRE_LENGTH_INPUT: StaticSchema = (
    18,
    n1,
    _s480,
    {_s30: _s481, _s32: None},
    (_s236, _s296),
    (
        (3, {_s80: _s482}),
        (lambda: schemas.FINITE_STREAMING_BLOB, {_s71: _s131, _s483: None}),
    ),
)

STREAMING_TRAITS_REQUIRE_LENGTH_OUTPUT: StaticSchema = (
    18,
    n1,
    _s752,
    {_s30: _s505, _s95: None},
)

STREAMING_TRAITS_REQUIRE_LENGTH: StaticOperationSchema = (
    23,
    n1,
    _s899,
    {
        _s794: MappingProxyType(
            {"uri": "/StreamingTraitsRequireLength", "method": "POST"}
        )
    },
    STREAMING_TRAITS_REQUIRE_LENGTH_INPUT,
    STREAMING_TRAITS_REQUIRE_LENGTH_OUTPUT,
    (),
)

STRING_ENUM: StaticSchema = (
    14,
    n1,
    _s484,
    0,
    (_s485,),
    ((-1, {_s10: _s486}),),
)

STRUCTURE_LIST_MEMBER: StaticSchema = (
    18,
    n1,
    _s487,
    0,
    (_s488, _s489),
    ((3, {_s73: _s28}), (3, {_s73: _s490})),
)

STRUCTURE_LIST: StaticSchema = (
    16,
    n1,
    _s491,
    0,
    (_s1,),
    ((STRUCTURE_LIST_MEMBER, 0),),
)

TEST_CONFIG: StaticSchema = (
    18,
    n1,
    _s492,
    0,
    (_s493,),
    ((7, 0),),
)

UNION_PAYLOAD: StaticSchema = (
    19,
    n1,
    _s494,
    0,
    (_s151,),
    ((3, 0),),
)

FOO_ENUM_MAP: StaticSchema = (
    17,
    n0,
    _s495,
    0,
    (_s27, _s28),
    ((3, 0), (lambda: schemas.FOO_ENUM, 0)),
)

FOO_ENUM_SET: StaticSchema = (
    16,
    n0,
    _s496,
    0,
    (_s1,),
    ((lambda: schemas.FOO_ENUM, 0),),
)

INTEGER_ENUM_MAP: StaticSchema = (
    17,
    n0,
    _s497,
    0,
    (_s27, _s28),
    ((3, 0), (lambda: schemas.INTEGER_ENUM, 0)),
)

INTEGER_ENUM_SET: StaticSchema = (
    16,
    n0,
    _s498,
    0,
    (_s1,),
    ((lambda: schemas.INTEGER_ENUM, 0),),
)

NESTED_STRING_LIST: StaticSchema = (
    16,
    n0,
    _s499,
    0,
    (_s1,),
    ((lambda: schemas.STRING_LIST, 0),),
)

SPARSE_SHORT_LIST: StaticSchema = (
    16,
    n0,
    _s500,
    64,
    (_s1,),
    ((6, 0),),
)

SPARSE_STRING_LIST: StaticSchema = (
    16,
    n0,
    _s501,
    64,
    (_s1,),
    ((3, 0),),
)

SPARSE_STRING_MAP: StaticSchema = (
    17,
    n0,
    _s502,
    64,
    (_s27, _s28),
    ((3, 0), (3, 0)),
)

TEXT_PLAIN_BLOB: StaticSchema = (
    1,
    n0,
    _s503,
    {_s285: _s479},
)

DOCUMENT_TYPE_INPUT: StaticSchema = (
    18,
    n1,
    _s509,
    {_s30: _s510, _s32: None},
    (_s395, _s511),
    ((3, 0), (DOCUMENT, 0)),
)

DOCUMENT_TYPE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s512,
    {_s30: _s510, _s95: None},
    (_s395, _s511),
    ((3, 0), (DOCUMENT, 0)),
)

DOCUMENT_TYPE: StaticOperationSchema = (
    23,
    n1,
    _s799,
    {_s794: MappingProxyType({"uri": "/DocumentType", "method": "PUT"})},
    DOCUMENT_TYPE_INPUT,
    DOCUMENT_TYPE_OUTPUT,
    (),
)

DOCUMENT_TYPE_AS_MAP_VALUE_INPUT: StaticSchema = (
    18,
    n1,
    _s513,
    {_s30: _s514, _s32: None},
    (_s515,),
    ((lambda: schemas.DOCUMENT_VALUED_MAP, 0),),
)

DOCUMENT_TYPE_AS_MAP_VALUE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s516,
    {_s30: _s514, _s95: None},
    (_s515,),
    ((lambda: schemas.DOCUMENT_VALUED_MAP, 0),),
)

DOCUMENT_TYPE_AS_MAP_VALUE: StaticOperationSchema = (
    23,
    n1,
    _s800,
    {_s794: MappingProxyType({"uri": "/DocumentTypeAsMapValue", "method": "PUT"})},
    DOCUMENT_TYPE_AS_MAP_VALUE_INPUT,
    DOCUMENT_TYPE_AS_MAP_VALUE_OUTPUT,
    (),
)

DOCUMENT_TYPE_AS_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s517,
    {_s30: _s518, _s32: None},
    (_s511,),
    ((DOCUMENT, 16),),
)

DOCUMENT_TYPE_AS_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s519,
    {_s30: _s518, _s95: None},
    (_s511,),
    ((DOCUMENT, 16),),
)

DOCUMENT_TYPE_AS_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s801,
    {_s794: MappingProxyType({"uri": "/DocumentTypeAsPayload", "method": "PUT"})},
    DOCUMENT_TYPE_AS_PAYLOAD_INPUT,
    DOCUMENT_TYPE_AS_PAYLOAD_OUTPUT,
    (),
)

ENDPOINT_OPERATION_INPUT: StaticSchema = (
    18,
    n1,
    _s520,
    {_s30: _s505, _s32: None},
)

ENDPOINT_OPERATION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s521,
    {_s30: _s505, _s95: None},
)

ENDPOINT_OPERATION: StaticOperationSchema = (
    23,
    n1,
    _s806,
    {
        _s807: MappingProxyType({"hostPrefix": "foo."}),
        _s794: MappingProxyType({"uri": "/EndpointOperation", "method": "POST"}),
    },
    ENDPOINT_OPERATION_INPUT,
    ENDPOINT_OPERATION_OUTPUT,
    (),
)

ENDPOINT_WITH_HOST_LABEL_OPERATION_INPUT: StaticSchema = (
    18,
    n1,
    _s522,
    {_s30: _s523, _s32: None},
    (_s524,),
    ((3, 257),),
)

ENDPOINT_WITH_HOST_LABEL_OPERATION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s525,
    {_s30: _s505, _s95: None},
)

ENDPOINT_WITH_HOST_LABEL_OPERATION: StaticOperationSchema = (
    23,
    n1,
    _s808,
    {
        _s807: MappingProxyType({"hostPrefix": "foo.{label}."}),
        _s794: MappingProxyType(
            {"uri": "/EndpointWithHostLabelOperation", "method": "POST"}
        ),
    },
    ENDPOINT_WITH_HOST_LABEL_OPERATION_INPUT,
    ENDPOINT_WITH_HOST_LABEL_OPERATION_OUTPUT,
    (),
)

HOST_WITH_PATH_OPERATION_INPUT: StaticSchema = (
    18,
    n1,
    _s528,
    {_s30: _s505, _s32: None},
)

HOST_WITH_PATH_OPERATION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s529,
    {_s30: _s505, _s95: None},
)

HOST_WITH_PATH_OPERATION: StaticOperationSchema = (
    23,
    n1,
    _s811,
    {_s794: MappingProxyType({"uri": "/HostWithPathOperation", "method": "GET"})},
    HOST_WITH_PATH_OPERATION_INPUT,
    HOST_WITH_PATH_OPERATION_OUTPUT,
    (),
)

HTTP_CHECKSUM_REQUIRED_INPUT: StaticSchema = (
    18,
    n1,
    _s530,
    {_s30: _s531, _s32: None},
    (_s236,),
    ((3, 0),),
)

HTTP_CHECKSUM_REQUIRED_OUTPUT: StaticSchema = (
    18,
    n1,
    _s532,
    {_s30: _s531, _s95: None},
    (_s236,),
    ((3, 0),),
)

HTTP_CHECKSUM_REQUIRED: StaticOperationSchema = (
    23,
    n1,
    _s812,
    {
        _s794: MappingProxyType({"uri": "/HttpChecksumRequired", "method": "POST"}),
        _s813: None,
    },
    HTTP_CHECKSUM_REQUIRED_INPUT,
    HTTP_CHECKSUM_REQUIRED_OUTPUT,
    (),
)

HTTP_ENUM_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s533,
    {_s30: _s534, _s32: None},
    (_s67,),
    ((STRING_ENUM, 16),),
)

HTTP_ENUM_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s535,
    {_s30: _s534, _s95: None},
    (_s67,),
    ((STRING_ENUM, 16),),
)

HTTP_ENUM_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s815,
    {_s794: MappingProxyType({"uri": "/EnumPayload", "method": "POST"})},
    HTTP_ENUM_PAYLOAD_INPUT,
    HTTP_ENUM_PAYLOAD_OUTPUT,
    (),
)

HTTP_PAYLOAD_TRAITS_INPUT: StaticSchema = (
    18,
    n1,
    _s536,
    {_s30: _s537, _s32: None},
    (_s236, _s296),
    ((3, {_s80: _s482}), (1, 16)),
)

HTTP_PAYLOAD_TRAITS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s538,
    {_s30: _s537, _s95: None},
    (_s236, _s296),
    ((3, {_s80: _s482}), (1, 16)),
)

HTTP_PAYLOAD_TRAITS: StaticOperationSchema = (
    23,
    n1,
    _s816,
    {_s794: MappingProxyType({"uri": "/HttpPayloadTraits", "method": "POST"})},
    HTTP_PAYLOAD_TRAITS_INPUT,
    HTTP_PAYLOAD_TRAITS_OUTPUT,
    (),
)

HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE_INPUT: StaticSchema = (
    18,
    n1,
    _s539,
    {_s30: _s540, _s32: None},
    (_s236, _s296),
    ((3, {_s80: _s482}), (TEXT_PLAIN_BLOB, 16)),
)

HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s541,
    {_s30: _s540, _s95: None},
    (_s236, _s296),
    ((3, {_s80: _s482}), (TEXT_PLAIN_BLOB, 16)),
)

HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE: StaticOperationSchema = (
    23,
    n1,
    _s817,
    {
        _s794: MappingProxyType(
            {"uri": "/HttpPayloadTraitsWithMediaType", "method": "POST"}
        )
    },
    HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE_INPUT,
    HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE_OUTPUT,
    (),
)

HTTP_PAYLOAD_WITH_STRUCTURE_INPUT: StaticSchema = (
    18,
    n1,
    _s542,
    {_s30: _s543, _s32: None},
    (_s544,),
    ((lambda: schemas.NESTED_PAYLOAD, 16),),
)

HTTP_PAYLOAD_WITH_STRUCTURE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s545,
    {_s30: _s543, _s95: None},
    (_s544,),
    ((lambda: schemas.NESTED_PAYLOAD, 16),),
)

HTTP_PAYLOAD_WITH_STRUCTURE: StaticOperationSchema = (
    23,
    n1,
    _s818,
    {_s794: MappingProxyType({"uri": "/HttpPayloadWithStructure", "method": "PUT"})},
    HTTP_PAYLOAD_WITH_STRUCTURE_INPUT,
    HTTP_PAYLOAD_WITH_STRUCTURE_OUTPUT,
    (),
)

HTTP_PAYLOAD_WITH_UNION_INPUT: StaticSchema = (
    18,
    n1,
    _s546,
    {_s30: _s547, _s32: None},
    (_s544,),
    ((UNION_PAYLOAD, 16),),
)

HTTP_PAYLOAD_WITH_UNION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s548,
    {_s30: _s547, _s95: None},
    (_s544,),
    ((UNION_PAYLOAD, 16),),
)

HTTP_PAYLOAD_WITH_UNION: StaticOperationSchema = (
    23,
    n1,
    _s819,
    {_s794: MappingProxyType({"uri": "/HttpPayloadWithUnion", "method": "PUT"})},
    HTTP_PAYLOAD_WITH_UNION_INPUT,
    HTTP_PAYLOAD_WITH_UNION_OUTPUT,
    (),
)

HTTP_QUERY_PARAMS_ONLY_OPERATION_INPUT: StaticSchema = (
    18,
    n1,
    _s549,
    {_s30: _s550, _s32: None},
    (_s551,),
    ((QUERY_MAP, 1024),),
)

HTTP_QUERY_PARAMS_ONLY_OPERATION_OUTPUT: StaticSchema = (
    18,
    n1,
    _s552,
    {_s30: _s505, _s95: None},
)

HTTP_QUERY_PARAMS_ONLY_OPERATION: StaticOperationSchema = (
    23,
    n1,
    _s822,
    {_s794: MappingProxyType({"uri": "/http-query-params-only", "method": "GET"})},
    HTTP_QUERY_PARAMS_ONLY_OPERATION_INPUT,
    HTTP_QUERY_PARAMS_ONLY_OPERATION_OUTPUT,
    (),
)

HTTP_STRING_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s559,
    {_s30: _s560, _s32: None},
    (_s67,),
    ((3, 16),),
)

HTTP_STRING_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s561,
    {_s30: _s560, _s95: None},
    (_s67,),
    ((3, 16),),
)

HTTP_STRING_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s829,
    {_s794: MappingProxyType({"uri": "/StringPayload", "method": "POST"})},
    HTTP_STRING_PAYLOAD_INPUT,
    HTTP_STRING_PAYLOAD_OUTPUT,
    (),
)

INPUT_AND_OUTPUT_WITH_HEADERS_INPUT: StaticSchema = (
    18,
    n1,
    _s563,
    {_s30: _s564, _s32: None},
    (
        _s565,
        _s567,
        _s569,
        _s571,
        _s573,
        _s575,
        _s577,
        _s579,
        _s581,
        _s583,
        _s585,
        _s587,
        _s589,
        _s591,
        _s593,
        _s595,
        _s597,
        _s599,
    ),
    (
        (3, {_s80: _s566}),
        (5, {_s80: _s568}),
        (6, {_s80: _s570}),
        (7, {_s80: _s572}),
        (8, {_s80: _s574}),
        (9, {_s80: _s576}),
        (10, {_s80: _s578}),
        (2, {_s80: _s580}),
        (2, {_s80: _s582}),
        (lambda: schemas.STRING_LIST, {_s80: _s584}),
        (lambda: schemas.STRING_SET, {_s80: _s586}),
        (lambda: schemas.INTEGER_LIST, {_s80: _s588}),
        (lambda: schemas.BOOLEAN_LIST, {_s80: _s590}),
        (lambda: schemas.TIMESTAMP_LIST, {_s80: _s592}),
        (lambda: schemas.FOO_ENUM, {_s80: _s594}),
        (lambda: schemas.FOO_ENUM_LIST, {_s80: _s596}),
        (lambda: schemas.INTEGER_ENUM, {_s80: _s598}),
        (lambda: schemas.INTEGER_ENUM_LIST, {_s80: _s600}),
    ),
)

INPUT_AND_OUTPUT_WITH_HEADERS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s601,
    {_s30: _s564, _s95: None},
    (
        _s565,
        _s567,
        _s569,
        _s571,
        _s573,
        _s575,
        _s577,
        _s579,
        _s581,
        _s583,
        _s585,
        _s587,
        _s589,
        _s591,
        _s593,
        _s595,
        _s597,
        _s599,
    ),
    (
        (3, {_s80: _s566}),
        (5, {_s80: _s568}),
        (6, {_s80: _s570}),
        (7, {_s80: _s572}),
        (8, {_s80: _s574}),
        (9, {_s80: _s576}),
        (10, {_s80: _s578}),
        (2, {_s80: _s580}),
        (2, {_s80: _s582}),
        (lambda: schemas.STRING_LIST, {_s80: _s584}),
        (lambda: schemas.STRING_SET, {_s80: _s586}),
        (lambda: schemas.INTEGER_LIST, {_s80: _s588}),
        (lambda: schemas.BOOLEAN_LIST, {_s80: _s590}),
        (lambda: schemas.TIMESTAMP_LIST, {_s80: _s592}),
        (lambda: schemas.FOO_ENUM, {_s80: _s594}),
        (lambda: schemas.FOO_ENUM_LIST, {_s80: _s596}),
        (lambda: schemas.INTEGER_ENUM, {_s80: _s598}),
        (lambda: schemas.INTEGER_ENUM_LIST, {_s80: _s600}),
    ),
)

INPUT_AND_OUTPUT_WITH_HEADERS: StaticOperationSchema = (
    23,
    n1,
    _s831,
    {_s794: MappingProxyType({"uri": "/InputAndOutputWithHeaders", "method": "POST"})},
    INPUT_AND_OUTPUT_WITH_HEADERS_INPUT,
    INPUT_AND_OUTPUT_WITH_HEADERS_OUTPUT,
    (),
)

JSON_BLOBS_INPUT: StaticSchema = (
    18,
    n1,
    _s604,
    {_s30: _s605, _s32: None},
    (_s439,),
    ((1, 0),),
)

JSON_BLOBS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s606,
    {_s30: _s605, _s95: None},
    (_s439,),
    ((1, 0),),
)

JSON_BLOBS: StaticOperationSchema = (
    23,
    n1,
    _s834,
    {_s794: MappingProxyType({"uri": "/JsonBlobs", "method": "POST"})},
    JSON_BLOBS_INPUT,
    JSON_BLOBS_OUTPUT,
    (),
)

JSON_ENUMS_INPUT: StaticSchema = (
    18,
    n1,
    _s607,
    {_s30: _s608, _s32: None},
    (_s609, _s610, _s611, _s612, _s613, _s614),
    (
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.FOO_ENUM_LIST, 0),
        (FOO_ENUM_SET, 0),
        (FOO_ENUM_MAP, 0),
    ),
)

JSON_ENUMS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s615,
    {_s30: _s608, _s95: None},
    (_s609, _s610, _s611, _s612, _s613, _s614),
    (
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.FOO_ENUM, 0),
        (lambda: schemas.FOO_ENUM_LIST, 0),
        (FOO_ENUM_SET, 0),
        (FOO_ENUM_MAP, 0),
    ),
)

JSON_ENUMS: StaticOperationSchema = (
    23,
    n1,
    _s835,
    {_s794: MappingProxyType({"uri": "/JsonEnums", "method": "PUT"})},
    JSON_ENUMS_INPUT,
    JSON_ENUMS_OUTPUT,
    (),
)

JSON_INT_ENUMS_INPUT: StaticSchema = (
    18,
    n1,
    _s616,
    {_s30: _s617, _s32: None},
    (_s618, _s619, _s620, _s621, _s622, _s623),
    (
        (lambda: schemas.INTEGER_ENUM, 0),
        (lambda: schemas.INTEGER_ENUM, 0),
        (lambda: schemas.INTEGER_ENUM, 0),
        (lambda: schemas.INTEGER_ENUM_LIST, 0),
        (INTEGER_ENUM_SET, 0),
        (INTEGER_ENUM_MAP, 0),
    ),
)

JSON_INT_ENUMS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s624,
    {_s30: _s617, _s95: None},
    (_s618, _s619, _s620, _s621, _s622, _s623),
    (
        (lambda: schemas.INTEGER_ENUM, 0),
        (lambda: schemas.INTEGER_ENUM, 0),
        (lambda: schemas.INTEGER_ENUM, 0),
        (lambda: schemas.INTEGER_ENUM_LIST, 0),
        (INTEGER_ENUM_SET, 0),
        (INTEGER_ENUM_MAP, 0),
    ),
)

JSON_INT_ENUMS: StaticOperationSchema = (
    23,
    n1,
    _s836,
    {_s794: MappingProxyType({"uri": "/JsonIntEnums", "method": "PUT"})},
    JSON_INT_ENUMS_INPUT,
    JSON_INT_ENUMS_OUTPUT,
    (),
)
