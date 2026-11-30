from types import MappingProxyType

from smithy_core._schema_compact import StaticOperationSchema, StaticSchema

from . import schemas

n1 = "aws.protocoltests.restjson"
_s30 = "smithy.synthetic#originalShapeId"
_s32 = "smithy.api#input"
_s71 = "smithy.api#default"
_s73 = "smithy.api#jsonName"
_s80 = "smithy.api#httpHeader"
_s95 = "smithy.api#output"
_s97 = "smithy.api#timestampFormat"
_s98 = "date-time"
_s110 = "hi"
_s131 = ""
_s236 = "foo"
_s249 = "epoch-seconds"
_s251 = "http-date"
_s254 = "memberEpochSeconds"
_s256 = "memberHttpDate"
_s257 = "memberDateTime"
_s258 = "defaultFormat"
_s259 = "targetEpochSeconds"
_s260 = "targetHttpDate"
_s261 = "targetDateTime"
_s296 = "blob"
_s395 = "stringValue"
_s439 = "data"
_s448 = "bar"
_s482 = "X-Foo"
_s483 = "smithy.api#httpPayload"
_s488 = "a"
_s489 = "b"
_s505 = "smithy.api#Unit"
_s544 = "nested"
_s625 = "JsonListsInput"
_s626 = "aws.protocoltests.restjson#JsonListsInputOutput"
_s627 = "stringList"
_s628 = "stringSet"
_s629 = "integerList"
_s630 = "booleanList"
_s631 = "timestampList"
_s632 = "enumList"
_s633 = "intEnumList"
_s634 = "nestedStringList"
_s635 = "structureList"
_s636 = "myStructureList"
_s637 = "JsonListsOutput"
_s638 = "JsonMapsInput"
_s639 = "aws.protocoltests.restjson#JsonMapsInputOutput"
_s640 = "denseStructMap"
_s641 = "denseNumberMap"
_s642 = "denseBooleanMap"
_s643 = "denseStringMap"
_s644 = "denseSetMap"
_s645 = "JsonMapsOutput"
_s646 = "JsonTimestampsInput"
_s647 = "aws.protocoltests.restjson#JsonTimestampsInputOutput"
_s648 = "normal"
_s649 = "dateTime"
_s650 = "dateTimeOnTarget"
_s651 = "epochSeconds"
_s652 = "epochSecondsOnTarget"
_s653 = "httpDate"
_s654 = "httpDateOnTarget"
_s655 = "JsonTimestampsOutput"
_s656 = "JsonUnionsInput"
_s657 = "aws.protocoltests.restjson#UnionInputOutput"
_s658 = "contents"
_s659 = "JsonUnionsOutput"
_s660 = "MalformedAcceptWithBodyInput"
_s661 = "MalformedAcceptWithBodyOutput"
_s662 = "aws.protocoltests.shared#GreetingStruct"
_s668 = "MalformedContentTypeWithBodyInput"
_s669 = "MalformedContentTypeWithBodyOutput"
_s672 = "MalformedContentTypeWithoutBodyInput"
_s673 = "MalformedContentTypeWithoutBodyOutput"
_s697 = "NoInputAndNoOutputInput"
_s698 = "NoInputAndNoOutputOutput"
_s700 = "NullAndEmptyHeadersClientInput"
_s701 = "aws.protocoltests.restjson#NullAndEmptyHeadersIO"
_s702 = "X-A"
_s703 = "X-B"
_s704 = "c"
_s705 = "X-C"
_s706 = "NullAndEmptyHeadersClientOutput"
_s707 = "NullAndEmptyHeadersServerInput"
_s708 = "NullAndEmptyHeadersServerOutput"
_s717 = "RecursiveShapesInput"
_s718 = "aws.protocoltests.restjson#RecursiveShapesInputOutput"
_s719 = "RecursiveShapesOutput"
_s720 = "ResponseCodeHttpFallbackInput"
_s721 = "aws.protocoltests.restjson#ResponseCodeHttpFallbackInputOutput"
_s722 = "ResponseCodeHttpFallbackOutput"
_s724 = "SimpleScalarPropertiesInput"
_s725 = "aws.protocoltests.restjson#SimpleScalarPropertiesInputOutput"
_s726 = "trueBooleanValue"
_s727 = "falseBooleanValue"
_s728 = "byteValue"
_s729 = "shortValue"
_s730 = "integerValue"
_s731 = "longValue"
_s732 = "floatValue"
_s733 = "doubleValue"
_s734 = "DoubleDribble"
_s735 = "SimpleScalarPropertiesOutput"
_s736 = "SparseJsonListsInput"
_s737 = "aws.protocoltests.restjson#SparseJsonListsInputOutput"
_s738 = "sparseStringList"
_s739 = "sparseShortList"
_s740 = "SparseJsonListsOutput"
_s741 = "SparseJsonMapsInput"
_s742 = "aws.protocoltests.restjson#SparseJsonMapsInputOutput"
_s743 = "sparseStructMap"
_s744 = "sparseNumberMap"
_s745 = "sparseBooleanMap"
_s746 = "sparseStringMap"
_s747 = "sparseSetMap"
_s748 = "SparseJsonMapsOutput"
_s749 = "StreamingTraitsInput"
_s750 = "aws.protocoltests.restjson#StreamingTraitsInputOutput"
_s751 = "StreamingTraitsOutput"
_s753 = "StreamingTraitsWithMediaTypeInput"
_s754 = "aws.protocoltests.restjson#StreamingTraitsWithMediaTypeInputOutput"
_s755 = "StreamingTraitsWithMediaTypeOutput"
_s756 = "TestBodyStructureInput"
_s757 = "aws.protocoltests.restjson#TestBodyStructureInputOutput"
_s758 = "testId"
_s759 = "x-amz-test-id"
_s760 = "testConfig"
_s761 = "TestBodyStructureOutput"
_s762 = "TestGetNoInputNoPayloadInput"
_s763 = "TestGetNoInputNoPayloadOutput"
_s764 = "aws.protocoltests.restjson#TestNoPayloadInputOutput"
_s765 = "X-Amz-Test-Id"
_s766 = "TestGetNoPayloadInput"
_s767 = "TestGetNoPayloadOutput"
_s768 = "TestPayloadBlobInput"
_s769 = "aws.protocoltests.restjson#TestPayloadBlobInputOutput"
_s770 = "contentType"
_s771 = "Content-Type"
_s772 = "TestPayloadBlobOutput"
_s773 = "TestPayloadStructureInput"
_s774 = "aws.protocoltests.restjson#TestPayloadStructureInputOutput"
_s775 = "payloadConfig"
_s776 = "TestPayloadStructureOutput"
_s777 = "TestPostNoInputNoPayloadInput"
_s778 = "TestPostNoInputNoPayloadOutput"
_s779 = "TestPostNoPayloadInput"
_s780 = "TestPostNoPayloadOutput"
_s781 = "TimestampFormatHeadersInput"
_s782 = "aws.protocoltests.restjson#TimestampFormatHeadersIO"
_s783 = "X-memberEpochSeconds"
_s784 = "X-memberHttpDate"
_s785 = "X-memberDateTime"
_s786 = "X-defaultFormat"
_s787 = "X-targetEpochSeconds"
_s788 = "X-targetHttpDate"
_s789 = "X-targetDateTime"
_s790 = "TimestampFormatHeadersOutput"
_s791 = "UnitInputAndOutputInput"
_s792 = "UnitInputAndOutputOutput"
_s794 = "smithy.api#http"
_s837 = "JsonLists"
_s838 = "JsonMaps"
_s839 = "JsonTimestamps"
_s840 = "JsonUnions"
_s841 = "MalformedAcceptWithBody"
_s847 = "MalformedContentTypeWithBody"
_s850 = "MalformedContentTypeWithoutBody"
_s875 = "NoInputAndNoOutput"
_s877 = "NullAndEmptyHeadersClient"
_s878 = "NullAndEmptyHeadersServer"
_s892 = "RecursiveShapes"
_s893 = "ResponseCodeHttpFallback"
_s895 = "SimpleScalarProperties"
_s896 = "SparseJsonLists"
_s897 = "SparseJsonMaps"
_s898 = "StreamingTraits"
_s900 = "StreamingTraitsWithMediaType"
_s901 = "TestBodyStructure"
_s902 = "TestGetNoInputNoPayload"
_s903 = "TestGetNoPayload"
_s904 = "TestPayloadBlob"
_s905 = "TestPayloadStructure"
_s906 = "TestPostNoInputNoPayload"
_s907 = "TestPostNoPayload"
_s908 = "TimestampFormatHeaders"
_s909 = "UnitInputAndOutput"
_s910 = "RestJson"
_s911 = "aws.api#service"
_s912 = "aws.auth#sigv4"
_s913 = "aws.protocols#restJson1"
_s914 = "RecursiveShapesInputOutputNested1"
_s915 = "RecursiveShapesInputOutputNested2"
_s916 = "recursiveMember"

JSON_LISTS_INPUT: StaticSchema = (
    18,
    n1,
    _s625,
    {_s30: _s626, _s32: None},
    (_s627, _s628, _s629, _s630, _s631, _s632, _s633, _s634, _s635),
    (
        (lambda: schemas.STRING_LIST, 0),
        (lambda: schemas.STRING_SET, 0),
        (lambda: schemas.INTEGER_LIST, 0),
        (lambda: schemas.BOOLEAN_LIST, 0),
        (lambda: schemas.TIMESTAMP_LIST, 0),
        (lambda: schemas.FOO_ENUM_LIST, 0),
        (lambda: schemas.INTEGER_ENUM_LIST, 0),
        (lambda: schemas.NESTED_STRING_LIST, 0),
        (lambda: schemas.STRUCTURE_LIST, {_s73: _s636}),
    ),
)

JSON_LISTS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s637,
    {_s30: _s626, _s95: None},
    (_s627, _s628, _s629, _s630, _s631, _s632, _s633, _s634, _s635),
    (
        (lambda: schemas.STRING_LIST, 0),
        (lambda: schemas.STRING_SET, 0),
        (lambda: schemas.INTEGER_LIST, 0),
        (lambda: schemas.BOOLEAN_LIST, 0),
        (lambda: schemas.TIMESTAMP_LIST, 0),
        (lambda: schemas.FOO_ENUM_LIST, 0),
        (lambda: schemas.INTEGER_ENUM_LIST, 0),
        (lambda: schemas.NESTED_STRING_LIST, 0),
        (lambda: schemas.STRUCTURE_LIST, {_s73: _s636}),
    ),
)

JSON_LISTS: StaticOperationSchema = (
    23,
    n1,
    _s837,
    {_s794: MappingProxyType({"uri": "/JsonLists", "method": "PUT"})},
    JSON_LISTS_INPUT,
    JSON_LISTS_OUTPUT,
    (),
)

JSON_MAPS_INPUT: StaticSchema = (
    18,
    n1,
    _s638,
    {_s30: _s639, _s32: None},
    (_s640, _s641, _s642, _s643, _s644),
    (
        (lambda: schemas.DENSE_STRUCT_MAP, 0),
        (lambda: schemas.DENSE_NUMBER_MAP, 0),
        (lambda: schemas.DENSE_BOOLEAN_MAP, 0),
        (lambda: schemas.DENSE_STRING_MAP, 0),
        (lambda: schemas.DENSE_SET_MAP, 0),
    ),
)

JSON_MAPS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s645,
    {_s30: _s639, _s95: None},
    (_s640, _s641, _s642, _s643, _s644),
    (
        (lambda: schemas.DENSE_STRUCT_MAP, 0),
        (lambda: schemas.DENSE_NUMBER_MAP, 0),
        (lambda: schemas.DENSE_BOOLEAN_MAP, 0),
        (lambda: schemas.DENSE_STRING_MAP, 0),
        (lambda: schemas.DENSE_SET_MAP, 0),
    ),
)

JSON_MAPS: StaticOperationSchema = (
    23,
    n1,
    _s838,
    {_s794: MappingProxyType({"uri": "/JsonMaps", "method": "POST"})},
    JSON_MAPS_INPUT,
    JSON_MAPS_OUTPUT,
    (),
)

JSON_TIMESTAMPS_INPUT: StaticSchema = (
    18,
    n1,
    _s646,
    {_s30: _s647, _s32: None},
    (_s648, _s649, _s650, _s651, _s652, _s653, _s654),
    (
        (4, 0),
        (4, {_s97: _s98}),
        (lambda: schemas.DATE_TIME, 0),
        (4, {_s97: _s249}),
        (lambda: schemas.EPOCH_SECONDS, 0),
        (4, {_s97: _s251}),
        (lambda: schemas.HTTP_DATE, 0),
    ),
)

JSON_TIMESTAMPS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s655,
    {_s30: _s647, _s95: None},
    (_s648, _s649, _s650, _s651, _s652, _s653, _s654),
    (
        (4, 0),
        (4, {_s97: _s98}),
        (lambda: schemas.DATE_TIME, 0),
        (4, {_s97: _s249}),
        (lambda: schemas.EPOCH_SECONDS, 0),
        (4, {_s97: _s251}),
        (lambda: schemas.HTTP_DATE, 0),
    ),
)

JSON_TIMESTAMPS: StaticOperationSchema = (
    23,
    n1,
    _s839,
    {_s794: MappingProxyType({"uri": "/JsonTimestamps", "method": "POST"})},
    JSON_TIMESTAMPS_INPUT,
    JSON_TIMESTAMPS_OUTPUT,
    (),
)

JSON_UNIONS_INPUT: StaticSchema = (
    18,
    n1,
    _s656,
    {_s30: _s657, _s32: None},
    (_s658,),
    ((lambda: schemas.MY_UNION, 0),),
)

JSON_UNIONS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s659,
    {_s30: _s657, _s95: None},
    (_s658,),
    ((lambda: schemas.MY_UNION, 0),),
)

JSON_UNIONS: StaticOperationSchema = (
    23,
    n1,
    _s840,
    {_s794: MappingProxyType({"uri": "/JsonUnions", "method": "PUT"})},
    JSON_UNIONS_INPUT,
    JSON_UNIONS_OUTPUT,
    (),
)

MALFORMED_ACCEPT_WITH_BODY_INPUT: StaticSchema = (
    18,
    n1,
    _s660,
    {_s30: _s505, _s32: None},
)

MALFORMED_ACCEPT_WITH_BODY_OUTPUT: StaticSchema = (
    18,
    n1,
    _s661,
    {_s30: _s662, _s95: None},
    (_s110,),
    ((3, 0),),
)

MALFORMED_ACCEPT_WITH_BODY: StaticOperationSchema = (
    23,
    n1,
    _s841,
    {_s794: MappingProxyType({"method": "POST", "uri": "/MalformedAcceptWithBody"})},
    MALFORMED_ACCEPT_WITH_BODY_INPUT,
    MALFORMED_ACCEPT_WITH_BODY_OUTPUT,
    (),
)

MALFORMED_CONTENT_TYPE_WITH_BODY_INPUT: StaticSchema = (
    18,
    n1,
    _s668,
    {_s30: _s662, _s32: None},
    (_s110,),
    ((3, 0),),
)

MALFORMED_CONTENT_TYPE_WITH_BODY_OUTPUT: StaticSchema = (
    18,
    n1,
    _s669,
    {_s30: _s505, _s95: None},
)

MALFORMED_CONTENT_TYPE_WITH_BODY: StaticOperationSchema = (
    23,
    n1,
    _s847,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/MalformedContentTypeWithBody"}
        )
    },
    MALFORMED_CONTENT_TYPE_WITH_BODY_INPUT,
    MALFORMED_CONTENT_TYPE_WITH_BODY_OUTPUT,
    (),
)

MALFORMED_CONTENT_TYPE_WITHOUT_BODY_INPUT: StaticSchema = (
    18,
    n1,
    _s672,
    {_s30: _s505, _s32: None},
)

MALFORMED_CONTENT_TYPE_WITHOUT_BODY_OUTPUT: StaticSchema = (
    18,
    n1,
    _s673,
    {_s30: _s505, _s95: None},
)

MALFORMED_CONTENT_TYPE_WITHOUT_BODY: StaticOperationSchema = (
    23,
    n1,
    _s850,
    {
        _s794: MappingProxyType(
            {"method": "POST", "uri": "/MalformedContentTypeWithoutBody"}
        )
    },
    MALFORMED_CONTENT_TYPE_WITHOUT_BODY_INPUT,
    MALFORMED_CONTENT_TYPE_WITHOUT_BODY_OUTPUT,
    (),
)

NO_INPUT_AND_NO_OUTPUT_INPUT: StaticSchema = (
    18,
    n1,
    _s697,
    {_s30: _s505, _s32: None},
)

NO_INPUT_AND_NO_OUTPUT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s698,
    {_s30: _s505, _s95: None},
)

NO_INPUT_AND_NO_OUTPUT: StaticOperationSchema = (
    23,
    n1,
    _s875,
    {_s794: MappingProxyType({"uri": "/NoInputAndNoOutput", "method": "POST"})},
    NO_INPUT_AND_NO_OUTPUT_INPUT,
    NO_INPUT_AND_NO_OUTPUT_OUTPUT,
    (),
)

NULL_AND_EMPTY_HEADERS_CLIENT_INPUT: StaticSchema = (
    18,
    n1,
    _s700,
    {_s30: _s701, _s32: None},
    (_s488, _s489, _s704),
    (
        (3, {_s80: _s702}),
        (3, {_s80: _s703}),
        (lambda: schemas.STRING_LIST, {_s80: _s705}),
    ),
)

NULL_AND_EMPTY_HEADERS_CLIENT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s706,
    {_s30: _s701, _s95: None},
    (_s488, _s489, _s704),
    (
        (3, {_s80: _s702}),
        (3, {_s80: _s703}),
        (lambda: schemas.STRING_LIST, {_s80: _s705}),
    ),
)

NULL_AND_EMPTY_HEADERS_CLIENT: StaticOperationSchema = (
    23,
    n1,
    _s877,
    {_s794: MappingProxyType({"uri": "/NullAndEmptyHeadersClient", "method": "GET"})},
    NULL_AND_EMPTY_HEADERS_CLIENT_INPUT,
    NULL_AND_EMPTY_HEADERS_CLIENT_OUTPUT,
    (),
)

NULL_AND_EMPTY_HEADERS_SERVER_INPUT: StaticSchema = (
    18,
    n1,
    _s707,
    {_s30: _s701, _s32: None},
    (_s488, _s489, _s704),
    (
        (3, {_s80: _s702}),
        (3, {_s80: _s703}),
        (lambda: schemas.STRING_LIST, {_s80: _s705}),
    ),
)

NULL_AND_EMPTY_HEADERS_SERVER_OUTPUT: StaticSchema = (
    18,
    n1,
    _s708,
    {_s30: _s701, _s95: None},
    (_s488, _s489, _s704),
    (
        (3, {_s80: _s702}),
        (3, {_s80: _s703}),
        (lambda: schemas.STRING_LIST, {_s80: _s705}),
    ),
)

NULL_AND_EMPTY_HEADERS_SERVER: StaticOperationSchema = (
    23,
    n1,
    _s878,
    {_s794: MappingProxyType({"uri": "/NullAndEmptyHeadersServer", "method": "GET"})},
    NULL_AND_EMPTY_HEADERS_SERVER_INPUT,
    NULL_AND_EMPTY_HEADERS_SERVER_OUTPUT,
    (),
)

RECURSIVE_SHAPES_INPUT: StaticSchema = (
    18,
    n1,
    _s717,
    {_s30: _s718, _s32: None},
    (_s544,),
    ((lambda: RECURSIVE_SHAPES_INPUT_OUTPUT_NESTED1, 0),),
)

RECURSIVE_SHAPES_OUTPUT: StaticSchema = (
    18,
    n1,
    _s719,
    {_s30: _s718, _s95: None},
    (_s544,),
    ((lambda: RECURSIVE_SHAPES_INPUT_OUTPUT_NESTED1, 0),),
)

RECURSIVE_SHAPES: StaticOperationSchema = (
    23,
    n1,
    _s892,
    {_s794: MappingProxyType({"uri": "/RecursiveShapes", "method": "PUT"})},
    RECURSIVE_SHAPES_INPUT,
    RECURSIVE_SHAPES_OUTPUT,
    (),
)

RESPONSE_CODE_HTTP_FALLBACK_INPUT: StaticSchema = (
    18,
    n1,
    _s720,
    {_s30: _s721, _s32: None},
)

RESPONSE_CODE_HTTP_FALLBACK_OUTPUT: StaticSchema = (
    18,
    n1,
    _s722,
    {_s30: _s721, _s95: None},
)

RESPONSE_CODE_HTTP_FALLBACK: StaticOperationSchema = (
    23,
    n1,
    _s893,
    {
        _s794: MappingProxyType(
            {"method": "GET", "uri": "/responseCodeHttpFallback", "code": 201}
        )
    },
    RESPONSE_CODE_HTTP_FALLBACK_INPUT,
    RESPONSE_CODE_HTTP_FALLBACK_OUTPUT,
    (),
)

SIMPLE_SCALAR_PROPERTIES_INPUT: StaticSchema = (
    18,
    n1,
    _s724,
    {_s30: _s725, _s32: None},
    (_s236, _s395, _s726, _s727, _s728, _s729, _s730, _s731, _s732, _s733),
    (
        (3, {_s80: _s482}),
        (3, 0),
        (2, 0),
        (2, 0),
        (5, 0),
        (6, 0),
        (7, 0),
        (8, 0),
        (9, 0),
        (10, {_s73: _s734}),
    ),
)

SIMPLE_SCALAR_PROPERTIES_OUTPUT: StaticSchema = (
    18,
    n1,
    _s735,
    {_s30: _s725, _s95: None},
    (_s236, _s395, _s726, _s727, _s728, _s729, _s730, _s731, _s732, _s733),
    (
        (3, {_s80: _s482}),
        (3, 0),
        (2, 0),
        (2, 0),
        (5, 0),
        (6, 0),
        (7, 0),
        (8, 0),
        (9, 0),
        (10, {_s73: _s734}),
    ),
)

SIMPLE_SCALAR_PROPERTIES: StaticOperationSchema = (
    23,
    n1,
    _s895,
    {_s794: MappingProxyType({"uri": "/SimpleScalarProperties", "method": "PUT"})},
    SIMPLE_SCALAR_PROPERTIES_INPUT,
    SIMPLE_SCALAR_PROPERTIES_OUTPUT,
    (),
)

SPARSE_JSON_LISTS_INPUT: StaticSchema = (
    18,
    n1,
    _s736,
    {_s30: _s737, _s32: None},
    (_s738, _s739),
    ((lambda: schemas.SPARSE_STRING_LIST, 0), (lambda: schemas.SPARSE_SHORT_LIST, 0)),
)

SPARSE_JSON_LISTS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s740,
    {_s30: _s737, _s95: None},
    (_s738, _s739),
    ((lambda: schemas.SPARSE_STRING_LIST, 0), (lambda: schemas.SPARSE_SHORT_LIST, 0)),
)

SPARSE_JSON_LISTS: StaticOperationSchema = (
    23,
    n1,
    _s896,
    {_s794: MappingProxyType({"uri": "/SparseJsonLists", "method": "PUT"})},
    SPARSE_JSON_LISTS_INPUT,
    SPARSE_JSON_LISTS_OUTPUT,
    (),
)

SPARSE_JSON_MAPS_INPUT: StaticSchema = (
    18,
    n1,
    _s741,
    {_s30: _s742, _s32: None},
    (_s743, _s744, _s745, _s746, _s747),
    (
        (lambda: schemas.SPARSE_STRUCT_MAP, 0),
        (lambda: schemas.SPARSE_NUMBER_MAP, 0),
        (lambda: schemas.SPARSE_BOOLEAN_MAP, 0),
        (lambda: schemas.SPARSE_STRING_MAP, 0),
        (lambda: schemas.SPARSE_SET_MAP, 0),
    ),
)

SPARSE_JSON_MAPS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s748,
    {_s30: _s742, _s95: None},
    (_s743, _s744, _s745, _s746, _s747),
    (
        (lambda: schemas.SPARSE_STRUCT_MAP, 0),
        (lambda: schemas.SPARSE_NUMBER_MAP, 0),
        (lambda: schemas.SPARSE_BOOLEAN_MAP, 0),
        (lambda: schemas.SPARSE_STRING_MAP, 0),
        (lambda: schemas.SPARSE_SET_MAP, 0),
    ),
)

SPARSE_JSON_MAPS: StaticOperationSchema = (
    23,
    n1,
    _s897,
    {_s794: MappingProxyType({"uri": "/SparseJsonMaps", "method": "POST"})},
    SPARSE_JSON_MAPS_INPUT,
    SPARSE_JSON_MAPS_OUTPUT,
    (),
)

STREAMING_TRAITS_INPUT: StaticSchema = (
    18,
    n1,
    _s749,
    {_s30: _s750, _s32: None},
    (_s236, _s296),
    ((3, {_s80: _s482}), (lambda: schemas.STREAMING_BLOB, {_s71: _s131, _s483: None})),
)

STREAMING_TRAITS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s751,
    {_s30: _s750, _s95: None},
    (_s236, _s296),
    ((3, {_s80: _s482}), (lambda: schemas.STREAMING_BLOB, {_s71: _s131, _s483: None})),
)

STREAMING_TRAITS: StaticOperationSchema = (
    23,
    n1,
    _s898,
    {_s794: MappingProxyType({"uri": "/StreamingTraits", "method": "POST"})},
    STREAMING_TRAITS_INPUT,
    STREAMING_TRAITS_OUTPUT,
    (),
)

STREAMING_TRAITS_WITH_MEDIA_TYPE_INPUT: StaticSchema = (
    18,
    n1,
    _s753,
    {_s30: _s754, _s32: None},
    (_s236, _s296),
    (
        (3, {_s80: _s482}),
        (lambda: schemas.STREAMING_TEXT_PLAIN_BLOB, {_s71: _s131, _s483: None}),
    ),
)

STREAMING_TRAITS_WITH_MEDIA_TYPE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s755,
    {_s30: _s754, _s95: None},
    (_s236, _s296),
    (
        (3, {_s80: _s482}),
        (lambda: schemas.STREAMING_TEXT_PLAIN_BLOB, {_s71: _s131, _s483: None}),
    ),
)

STREAMING_TRAITS_WITH_MEDIA_TYPE: StaticOperationSchema = (
    23,
    n1,
    _s900,
    {
        _s794: MappingProxyType(
            {"uri": "/StreamingTraitsWithMediaType", "method": "POST"}
        )
    },
    STREAMING_TRAITS_WITH_MEDIA_TYPE_INPUT,
    STREAMING_TRAITS_WITH_MEDIA_TYPE_OUTPUT,
    (),
)

TEST_BODY_STRUCTURE_INPUT: StaticSchema = (
    18,
    n1,
    _s756,
    {_s30: _s757, _s32: None},
    (_s758, _s760),
    ((3, {_s80: _s759}), (lambda: schemas.TEST_CONFIG, 0)),
)

TEST_BODY_STRUCTURE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s761,
    {_s30: _s757, _s95: None},
    (_s758, _s760),
    ((3, {_s80: _s759}), (lambda: schemas.TEST_CONFIG, 0)),
)

TEST_BODY_STRUCTURE: StaticOperationSchema = (
    23,
    n1,
    _s901,
    {_s794: MappingProxyType({"uri": "/body", "method": "POST"})},
    TEST_BODY_STRUCTURE_INPUT,
    TEST_BODY_STRUCTURE_OUTPUT,
    (),
)

TEST_GET_NO_INPUT_NO_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s762,
    {_s30: _s505, _s32: None},
)

TEST_GET_NO_INPUT_NO_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s763,
    {_s30: _s764, _s95: None},
    (_s758,),
    ((3, {_s80: _s765}),),
)

TEST_GET_NO_INPUT_NO_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s902,
    {_s794: MappingProxyType({"uri": "/no_input_no_payload", "method": "GET"})},
    TEST_GET_NO_INPUT_NO_PAYLOAD_INPUT,
    TEST_GET_NO_INPUT_NO_PAYLOAD_OUTPUT,
    (),
)

TEST_GET_NO_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s766,
    {_s30: _s764, _s32: None},
    (_s758,),
    ((3, {_s80: _s765}),),
)

TEST_GET_NO_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s767,
    {_s30: _s764, _s95: None},
    (_s758,),
    ((3, {_s80: _s765}),),
)

TEST_GET_NO_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s903,
    {_s794: MappingProxyType({"uri": "/no_payload", "method": "GET"})},
    TEST_GET_NO_PAYLOAD_INPUT,
    TEST_GET_NO_PAYLOAD_OUTPUT,
    (),
)

TEST_PAYLOAD_BLOB_INPUT: StaticSchema = (
    18,
    n1,
    _s768,
    {_s30: _s769, _s32: None},
    (_s770, _s439),
    ((3, {_s80: _s771}), (1, 16)),
)

TEST_PAYLOAD_BLOB_OUTPUT: StaticSchema = (
    18,
    n1,
    _s772,
    {_s30: _s769, _s95: None},
    (_s770, _s439),
    ((3, {_s80: _s771}), (1, 16)),
)

TEST_PAYLOAD_BLOB: StaticOperationSchema = (
    23,
    n1,
    _s904,
    {_s794: MappingProxyType({"uri": "/blob_payload", "method": "POST"})},
    TEST_PAYLOAD_BLOB_INPUT,
    TEST_PAYLOAD_BLOB_OUTPUT,
    (),
)

TEST_PAYLOAD_STRUCTURE_INPUT: StaticSchema = (
    18,
    n1,
    _s773,
    {_s30: _s774, _s32: None},
    (_s758, _s775),
    ((3, {_s80: _s759}), (lambda: schemas.PAYLOAD_CONFIG, 16)),
)

TEST_PAYLOAD_STRUCTURE_OUTPUT: StaticSchema = (
    18,
    n1,
    _s776,
    {_s30: _s774, _s95: None},
    (_s758, _s775),
    ((3, {_s80: _s759}), (lambda: schemas.PAYLOAD_CONFIG, 16)),
)

TEST_PAYLOAD_STRUCTURE: StaticOperationSchema = (
    23,
    n1,
    _s905,
    {_s794: MappingProxyType({"uri": "/payload", "method": "POST"})},
    TEST_PAYLOAD_STRUCTURE_INPUT,
    TEST_PAYLOAD_STRUCTURE_OUTPUT,
    (),
)

TEST_POST_NO_INPUT_NO_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s777,
    {_s30: _s505, _s32: None},
)

TEST_POST_NO_INPUT_NO_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s778,
    {_s30: _s764, _s95: None},
    (_s758,),
    ((3, {_s80: _s765}),),
)

TEST_POST_NO_INPUT_NO_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s906,
    {_s794: MappingProxyType({"uri": "/no_input_no_payload", "method": "POST"})},
    TEST_POST_NO_INPUT_NO_PAYLOAD_INPUT,
    TEST_POST_NO_INPUT_NO_PAYLOAD_OUTPUT,
    (),
)

TEST_POST_NO_PAYLOAD_INPUT: StaticSchema = (
    18,
    n1,
    _s779,
    {_s30: _s764, _s32: None},
    (_s758,),
    ((3, {_s80: _s765}),),
)

TEST_POST_NO_PAYLOAD_OUTPUT: StaticSchema = (
    18,
    n1,
    _s780,
    {_s30: _s764, _s95: None},
    (_s758,),
    ((3, {_s80: _s765}),),
)

TEST_POST_NO_PAYLOAD: StaticOperationSchema = (
    23,
    n1,
    _s907,
    {_s794: MappingProxyType({"uri": "/no_payload", "method": "POST"})},
    TEST_POST_NO_PAYLOAD_INPUT,
    TEST_POST_NO_PAYLOAD_OUTPUT,
    (),
)

TIMESTAMP_FORMAT_HEADERS_INPUT: StaticSchema = (
    18,
    n1,
    _s781,
    {_s30: _s782, _s32: None},
    (_s254, _s256, _s257, _s258, _s259, _s260, _s261),
    (
        (4, {_s80: _s783, _s97: _s249}),
        (4, {_s80: _s784, _s97: _s251}),
        (4, {_s80: _s785, _s97: _s98}),
        (4, {_s80: _s786}),
        (lambda: schemas.EPOCH_SECONDS, {_s80: _s787}),
        (lambda: schemas.HTTP_DATE, {_s80: _s788}),
        (lambda: schemas.DATE_TIME, {_s80: _s789}),
    ),
)

TIMESTAMP_FORMAT_HEADERS_OUTPUT: StaticSchema = (
    18,
    n1,
    _s790,
    {_s30: _s782, _s95: None},
    (_s254, _s256, _s257, _s258, _s259, _s260, _s261),
    (
        (4, {_s80: _s783, _s97: _s249}),
        (4, {_s80: _s784, _s97: _s251}),
        (4, {_s80: _s785, _s97: _s98}),
        (4, {_s80: _s786}),
        (lambda: schemas.EPOCH_SECONDS, {_s80: _s787}),
        (lambda: schemas.HTTP_DATE, {_s80: _s788}),
        (lambda: schemas.DATE_TIME, {_s80: _s789}),
    ),
)

TIMESTAMP_FORMAT_HEADERS: StaticOperationSchema = (
    23,
    n1,
    _s908,
    {_s794: MappingProxyType({"uri": "/TimestampFormatHeaders", "method": "POST"})},
    TIMESTAMP_FORMAT_HEADERS_INPUT,
    TIMESTAMP_FORMAT_HEADERS_OUTPUT,
    (),
)

UNIT_INPUT_AND_OUTPUT_INPUT: StaticSchema = (
    18,
    n1,
    _s791,
    {_s30: _s505, _s32: None},
)

UNIT_INPUT_AND_OUTPUT_OUTPUT: StaticSchema = (
    18,
    n1,
    _s792,
    {_s30: _s505, _s95: None},
)

UNIT_INPUT_AND_OUTPUT: StaticOperationSchema = (
    23,
    n1,
    _s909,
    {_s794: MappingProxyType({"uri": "/UnitInputAndOutput", "method": "POST"})},
    UNIT_INPUT_AND_OUTPUT_INPUT,
    UNIT_INPUT_AND_OUTPUT_OUTPUT,
    (),
)

REST_JSON: StaticSchema = (
    21,
    n1,
    _s910,
    {
        _s911: MappingProxyType({"sdkId": "Rest Json Protocol"}),
        _s912: MappingProxyType({"name": "restjson"}),
        _s913: None,
    },
)

RECURSIVE_SHAPES_INPUT_OUTPUT_NESTED1: StaticSchema = (
    18,
    n1,
    _s914,
    0,
    (_s236, _s544),
    ((3, 0), (lambda: RECURSIVE_SHAPES_INPUT_OUTPUT_NESTED2, 0)),
)

RECURSIVE_SHAPES_INPUT_OUTPUT_NESTED2: StaticSchema = (
    18,
    n1,
    _s915,
    0,
    (_s448, _s916),
    ((3, 0), (RECURSIVE_SHAPES_INPUT_OUTPUT_NESTED1, 0)),
)
