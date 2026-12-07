from dataclasses import dataclass
from typing import Self, TypedDict

from smithy_core.deserializers import ShapeDeserializer
from smithy_core.exceptions import ModeledError
from smithy_core.schemas import APIOperation
from smithy_core.serializers import ShapeSerializer

from ._private.models_0 import (
    AllQueryStringTypesInput,
    AllQueryStringTypesInputDict,
    AllQueryStringTypesOutput,
    AsyncStreamingTraitsInputDict,
    AsyncStreamingTraitsRequireLengthInputDict,
    AsyncStreamingTraitsWithMediaTypeInputDict,
    BlobPayloadEvent,
    ClientOptionalDefaults,
    ClientOptionalDefaultsDict,
    ComplexError,
    ComplexNestedErrorData,
    ConstantAndVariableQueryStringInput,
    ConstantAndVariableQueryStringInputDict,
    ConstantAndVariableQueryStringOutput,
    ConstantQueryStringInput,
    ConstantQueryStringInputDict,
    ConstantQueryStringOutput,
    ContentTypeParametersInput,
    ContentTypeParametersInputDict,
    ContentTypeParametersOutput,
    DatetimeOffsetsInput,
    DatetimeOffsetsInputDict,
    DatetimeOffsetsOutput,
    Defaults,
    DefaultsDict,
    Dialog,
    DialogDict,
    DocumentTypeAsMapValueInput,
    DocumentTypeAsMapValueInputDict,
    DocumentTypeAsMapValueOutput,
    DocumentTypeAsPayloadInput,
    DocumentTypeAsPayloadInputDict,
    DocumentTypeAsPayloadOutput,
    DocumentTypeInput,
    DocumentTypeInputDict,
    DocumentTypeOutput,
    DuplexStreamInput,
    DuplexStreamInputDict,
    DuplexStreamOutput,
    DuplexStreamWithDistinctStreamsInput,
    DuplexStreamWithDistinctStreamsInputDict,
    DuplexStreamWithDistinctStreamsOutput,
    DuplexStreamWithInitialMessagesInput,
    DuplexStreamWithInitialMessagesInputDict,
    DuplexStreamWithInitialMessagesOutput,
    EmptyInputAndEmptyOutputInput,
    EmptyInputAndEmptyOutputInputDict,
    EmptyInputAndEmptyOutputOutput,
    EndpointOperationInput,
    EndpointOperationInputDict,
    EndpointOperationOutput,
    EndpointWithHostLabelOperationInput,
    EndpointWithHostLabelOperationInputDict,
    EndpointWithHostLabelOperationOutput,
    ErrorEvent,
    EventStream,
    EventStreamBlobPayload,
    EventStreamError,
    EventStreamHeaders,
    EventStreamHeadersAndExplicitPayload,
    EventStreamHeadersAndImplicitPayload,
    EventStreamStringPayload,
    EventStreamStructurePayload,
    EventStreamUnionPayload,
    EventStreamUnknown,
    Farewell,
    FarewellDict,
    FooEnum,
    FooError,
    FractionalSecondsInput,
    FractionalSecondsInputDict,
    FractionalSecondsOutput,
    GreetingStruct,
    GreetingStructDict,
    GreetingWithErrorsInput,
    GreetingWithErrorsInputDict,
    GreetingWithErrorsOutput,
    HeadersAndExplicitPayloadEvent,
    HeadersAndImplicitPayloadEvent,
    HeadersEvent,
    HostWithPathOperationInput,
    HostWithPathOperationInputDict,
    HostWithPathOperationOutput,
    HttpChecksumRequiredInput,
    HttpChecksumRequiredInputDict,
    HttpChecksumRequiredOutput,
    HttpEmptyPrefixHeadersInput,
    HttpEmptyPrefixHeadersInputDict,
    HttpEmptyPrefixHeadersOutput,
    HttpEnumPayloadInput,
    HttpEnumPayloadInputDict,
    HttpEnumPayloadOutput,
    HttpPayloadTraitsInput,
    HttpPayloadTraitsInputDict,
    HttpPayloadTraitsOutput,
    HttpPayloadTraitsWithMediaTypeInput,
    HttpPayloadTraitsWithMediaTypeInputDict,
    HttpPayloadTraitsWithMediaTypeOutput,
    HttpPayloadWithStructureInput,
    HttpPayloadWithStructureInputDict,
    HttpPayloadWithStructureOutput,
    HttpPayloadWithUnionInput,
    HttpPayloadWithUnionInputDict,
    HttpPayloadWithUnionOutput,
    HttpPrefixHeadersInput,
    HttpPrefixHeadersInputDict,
    HttpPrefixHeadersInResponseInput,
    HttpPrefixHeadersInResponseInputDict,
    HttpPrefixHeadersInResponseOutput,
    HttpPrefixHeadersOutput,
    HttpQueryParamsOnlyOperationInput,
    HttpQueryParamsOnlyOperationInputDict,
    HttpQueryParamsOnlyOperationOutput,
    HttpRequestWithFloatLabelsInput,
    HttpRequestWithFloatLabelsInputDict,
    HttpRequestWithFloatLabelsOutput,
    HttpRequestWithGreedyLabelInPathInput,
    HttpRequestWithGreedyLabelInPathInputDict,
    HttpRequestWithGreedyLabelInPathOutput,
    HttpRequestWithLabelsAndTimestampFormatInput,
    HttpRequestWithLabelsAndTimestampFormatInputDict,
    HttpRequestWithLabelsAndTimestampFormatOutput,
    HttpRequestWithLabelsInput,
    HttpRequestWithLabelsInputDict,
    HttpRequestWithLabelsOutput,
    HttpRequestWithRegexLiteralInput,
    HttpRequestWithRegexLiteralInputDict,
    HttpRequestWithRegexLiteralOutput,
    HttpResponseCodeInput,
    HttpResponseCodeInputDict,
    HttpResponseCodeOutput,
    HttpStringPayloadInput,
    HttpStringPayloadInputDict,
    HttpStringPayloadOutput,
    IgnoreQueryParamsInResponseInput,
    IgnoreQueryParamsInResponseInputDict,
    IgnoreQueryParamsInResponseOutput,
    InputAndOutputWithHeadersInput,
    InputAndOutputWithHeadersInputDict,
    InputAndOutputWithHeadersOutput,
    InputStreamInput,
    InputStreamInputDict,
    InputStreamOutput,
    InputStreamWithInitialRequestInput,
    InputStreamWithInitialRequestInputDict,
    InputStreamWithInitialRequestOutput,
    IntegerEnum,
    InvalidGreeting,
    JsonBlobsInput,
    JsonBlobsInputDict,
    JsonBlobsOutput,
    JsonEnumsInput,
    JsonEnumsInputDict,
    JsonEnumsOutput,
    JsonIntEnumsInput,
    JsonIntEnumsInputDict,
    JsonIntEnumsOutput,
    JsonListsInput,
    JsonListsInputDict,
    JsonListsOutput,
    JsonMapsInput,
    JsonMapsInputDict,
    JsonMapsOutput,
    JsonTimestampsInput,
    JsonTimestampsInputDict,
    JsonTimestampsOutput,
    JsonUnionsInput,
    JsonUnionsInputDict,
    JsonUnionsOutput,
    MalformedAcceptWithBodyInput,
    MalformedAcceptWithBodyInputDict,
    MalformedAcceptWithBodyOutput,
    MalformedAcceptWithGenericStringInput,
    MalformedAcceptWithGenericStringInputDict,
    MalformedAcceptWithGenericStringOutput,
    MalformedAcceptWithPayloadInput,
    MalformedAcceptWithPayloadInputDict,
    MalformedAcceptWithPayloadOutput,
    MalformedBlobInput,
    MalformedBlobInputDict,
    MalformedBlobOutput,
    MalformedBooleanInput,
    MalformedBooleanInputDict,
    MalformedBooleanOutput,
    MalformedByteInput,
    MalformedByteInputDict,
    MalformedByteOutput,
    MalformedContentTypeWithBodyInput,
    MalformedContentTypeWithBodyInputDict,
    MalformedContentTypeWithBodyOutput,
    MalformedContentTypeWithGenericStringInput,
    MalformedContentTypeWithGenericStringInputDict,
    MalformedContentTypeWithGenericStringOutput,
    MalformedContentTypeWithoutBodyEmptyInputInput,
    MalformedContentTypeWithoutBodyEmptyInputInputDict,
    MalformedContentTypeWithoutBodyEmptyInputOutput,
    MalformedContentTypeWithoutBodyInput,
    MalformedContentTypeWithoutBodyInputDict,
    MalformedContentTypeWithoutBodyOutput,
    MalformedContentTypeWithPayloadInput,
    MalformedContentTypeWithPayloadInputDict,
    MalformedContentTypeWithPayloadOutput,
    MalformedDoubleInput,
    MalformedDoubleInputDict,
    MalformedDoubleOutput,
    MalformedFloatInput,
    MalformedFloatInputDict,
    MalformedFloatOutput,
    MalformedIntegerInput,
    MalformedIntegerInputDict,
    MalformedIntegerOutput,
    MalformedListInput,
    MalformedListInputDict,
    MalformedListOutput,
    MalformedLongInput,
    MalformedLongInputDict,
    MalformedLongOutput,
    MalformedMapInput,
    MalformedMapInputDict,
    MalformedMapOutput,
    MalformedRequestBodyInput,
    MalformedRequestBodyInputDict,
    MalformedRequestBodyOutput,
    MalformedShortInput,
    MalformedShortInputDict,
    MalformedShortOutput,
    MalformedStringInput,
    MalformedStringInputDict,
    MalformedStringOutput,
    MalformedTimestampBodyDateTimeInput,
    MalformedTimestampBodyDateTimeInputDict,
    MalformedTimestampBodyDateTimeOutput,
    MalformedTimestampBodyDefaultInput,
    MalformedTimestampBodyDefaultInputDict,
    MalformedTimestampBodyDefaultOutput,
    MalformedTimestampBodyHttpDateInput,
    MalformedTimestampBodyHttpDateInputDict,
    MalformedTimestampBodyHttpDateOutput,
    MalformedTimestampHeaderDateTimeInput,
    MalformedTimestampHeaderDateTimeInputDict,
    MalformedTimestampHeaderDateTimeOutput,
    MalformedTimestampHeaderDefaultInput,
    MalformedTimestampHeaderDefaultInputDict,
    MalformedTimestampHeaderDefaultOutput,
    MalformedTimestampHeaderEpochInput,
    MalformedTimestampHeaderEpochInputDict,
    MalformedTimestampHeaderEpochOutput,
    MalformedTimestampPathDefaultInput,
    MalformedTimestampPathDefaultInputDict,
    MalformedTimestampPathDefaultOutput,
    MalformedTimestampPathEpochInput,
    MalformedTimestampPathEpochInputDict,
    MalformedTimestampPathEpochOutput,
    MalformedTimestampPathHttpDateInput,
    MalformedTimestampPathHttpDateInputDict,
    MalformedTimestampPathHttpDateOutput,
    MalformedTimestampQueryDefaultInput,
    MalformedTimestampQueryDefaultInputDict,
    MalformedTimestampQueryDefaultOutput,
    MalformedTimestampQueryEpochInput,
    MalformedTimestampQueryEpochInputDict,
    MalformedTimestampQueryEpochOutput,
    MalformedTimestampQueryHttpDateInput,
    MalformedTimestampQueryHttpDateInputDict,
    MalformedTimestampQueryHttpDateOutput,
    MalformedUnionInput,
    MalformedUnionInputDict,
    MalformedUnionOutput,
    MediaTypeHeaderInput,
    MediaTypeHeaderInputDict,
    MediaTypeHeaderOutput,
    MyUnion,
    MyUnionBlobValue,
    MyUnionBlobValueDict,
    MyUnionBooleanValue,
    MyUnionBooleanValueDict,
    MyUnionDict,
    MyUnionEnumValue,
    MyUnionEnumValueDict,
    MyUnionListValue,
    MyUnionListValueDict,
    MyUnionMapValue,
    MyUnionMapValueDict,
    MyUnionNumberValue,
    MyUnionNumberValueDict,
    MyUnionRenamedStructureValue,
    MyUnionRenamedStructureValueDict,
    MyUnionStringValue,
    MyUnionStringValueDict,
    MyUnionStructureValue,
    MyUnionStructureValueDict,
    MyUnionTimestampValue,
    MyUnionTimestampValueDict,
    MyUnionUnionValue,
    MyUnionUnionValueDict,
    MyUnionUnknown,
    NestedPayload,
    NestedPayloadDict,
    NestedUnion,
    NestedUnionDict,
    NestedUnionStringValue,
    NestedUnionStringValueDict,
    NestedUnionUnknown,
    NoInputAndNoOutputInput,
    NoInputAndNoOutputInputDict,
    NoInputAndNoOutputOutput,
    NoInputAndOutputInput,
    NoInputAndOutputInputDict,
    NoInputAndOutputOutput,
    NullAndEmptyHeadersClientInput,
    NullAndEmptyHeadersClientInputDict,
    NullAndEmptyHeadersClientOutput,
    NullAndEmptyHeadersServerInput,
    NullAndEmptyHeadersServerInputDict,
    NullAndEmptyHeadersServerOutput,
    OmitsNullSerializesEmptyStringInput,
    OmitsNullSerializesEmptyStringInputDict,
    OmitsNullSerializesEmptyStringOutput,
    OmitsSerializingEmptyListsInput,
    OmitsSerializingEmptyListsInputDict,
    OmitsSerializingEmptyListsOutput,
    OperationWithDefaultsInput,
    OperationWithDefaultsInputDict,
    OperationWithDefaultsOutput,
    OperationWithNestedStructureInput,
    OperationWithNestedStructureInputDict,
    OperationWithNestedStructureOutput,
    OutputStreamInput,
    OutputStreamInputDict,
    OutputStreamOutput,
    OutputStreamWithInitialResponseInput,
    OutputStreamWithInitialResponseInputDict,
    OutputStreamWithInitialResponseOutput,
    PayloadConfig,
    PayloadConfigDict,
    PayloadStructure,
    PayloadUnion,
    PayloadUnionUnionMember,
    PayloadUnionUnknown,
    PlayerAction,
    PlayerActionDict,
    PlayerActionQuit,
    PlayerActionQuitDict,
    PlayerActionUnknown,
    PostPlayerActionInput,
    PostPlayerActionInputDict,
    PostPlayerActionOutput,
    PostUnionWithJsonNameInput,
    PostUnionWithJsonNameInputDict,
    PostUnionWithJsonNameOutput,
    PutWithContentEncodingInput,
    PutWithContentEncodingInputDict,
    PutWithContentEncodingOutput,
    QueryIdempotencyTokenAutoFillInput,
    QueryIdempotencyTokenAutoFillInputDict,
    QueryIdempotencyTokenAutoFillOutput,
    QueryParamsAsStringListMapInput,
    QueryParamsAsStringListMapInputDict,
    QueryParamsAsStringListMapOutput,
    QueryPrecedenceInput,
    QueryPrecedenceInputDict,
    QueryPrecedenceOutput,
    RecursiveShapesInput,
    RecursiveShapesInputDict,
    RecursiveShapesInputOutputNested1,
    RecursiveShapesInputOutputNested1Dict,
    RecursiveShapesInputOutputNested2,
    RecursiveShapesInputOutputNested2Dict,
    RecursiveShapesOutput,
    RenamedGreeting,
    RenamedGreetingDict,
    ResponseCodeHttpFallbackInput,
    ResponseCodeHttpFallbackInputDict,
    ResponseCodeHttpFallbackOutput,
    ResponseCodeRequiredInput,
    ResponseCodeRequiredInputDict,
    ResponseCodeRequiredOutput,
    ServiceUnavailableError,
    SimpleScalarPropertiesInput,
    SimpleScalarPropertiesInputDict,
    SimpleScalarPropertiesOutput,
    SimpleUnion,
    SimpleUnionDict,
    SimpleUnionInt,
    SimpleUnionIntDict,
    SimpleUnionString,
    SimpleUnionStringDict,
    SimpleUnionUnknown,
    SingletonEvent,
    SingletonEventStream,
    SingletonEventStreamSingleton,
    SingletonEventStreamUnknown,
    SparseJsonListsInput,
    SparseJsonListsInputDict,
    SparseJsonListsOutput,
    SparseJsonMapsInput,
    SparseJsonMapsInputDict,
    SparseJsonMapsOutput,
    StreamingTraitsInput,
    StreamingTraitsInputDict,
    StreamingTraitsOutput,
    StreamingTraitsRequireLengthInput,
    StreamingTraitsRequireLengthInputDict,
    StreamingTraitsRequireLengthOutput,
    StreamingTraitsWithMediaTypeInput,
    StreamingTraitsWithMediaTypeInputDict,
    StreamingTraitsWithMediaTypeOutput,
    StringEnum,
    StringPayloadEvent,
    StructureListMember,
    StructureListMemberDict,
    StructurePayloadEvent,
    TestConfig,
    TestConfigDict,
    TestEnum,
    TestIntEnum,
    TopLevel,
    TopLevelDict,
    UnionPayload,
    UnionPayloadDict,
    UnionPayloadEvent,
    UnionPayloadGreeting,
    UnionPayloadGreetingDict,
    UnionPayloadUnknown,
    UnionWithJsonName,
    UnionWithJsonNameBar,
    UnionWithJsonNameBarDict,
    UnionWithJsonNameBaz,
    UnionWithJsonNameBazDict,
    UnionWithJsonNameDict,
    UnionWithJsonNameFoo,
    UnionWithJsonNameFooDict,
    UnionWithJsonNameUnknown,
    _EventStreamDeserializer,  # pyright: ignore[reportPrivateUsage]
    _MyUnionDeserializer,  # pyright: ignore[reportPrivateUsage]
    _NestedUnionDeserializer,  # pyright: ignore[reportPrivateUsage]
    _PayloadUnionDeserializer,  # pyright: ignore[reportPrivateUsage]
    _PlayerActionDeserializer,  # pyright: ignore[reportPrivateUsage]
    _SimpleUnionDeserializer,  # pyright: ignore[reportPrivateUsage]
    _SingletonEventStreamDeserializer,  # pyright: ignore[reportPrivateUsage]
    _UnionPayloadDeserializer,  # pyright: ignore[reportPrivateUsage]
    _UnionWithJsonNameDeserializer,  # pyright: ignore[reportPrivateUsage]
)
from ._private.models_1 import (
    TestBodyStructureInput,
    TestBodyStructureInputDict,
    TestBodyStructureOutput,
    TestGetNoInputNoPayloadInput,
    TestGetNoInputNoPayloadInputDict,
    TestGetNoInputNoPayloadOutput,
    TestGetNoPayloadInput,
    TestGetNoPayloadInputDict,
    TestGetNoPayloadOutput,
    TestPayloadBlobInput,
    TestPayloadBlobInputDict,
    TestPayloadBlobOutput,
    TestPayloadStructureInput,
    TestPayloadStructureInputDict,
    TestPayloadStructureOutput,
    TestPostNoInputNoPayloadInput,
    TestPostNoInputNoPayloadInputDict,
    TestPostNoInputNoPayloadOutput,
    TestPostNoPayloadInput,
    TestPostNoPayloadInputDict,
    TestPostNoPayloadOutput,
    TimestampFormatHeadersInput,
    TimestampFormatHeadersInputDict,
    TimestampFormatHeadersOutput,
    UnitInputAndOutputInput,
    UnitInputAndOutputInputDict,
    UnitInputAndOutputOutput,
)

__all__ = [
    "ALL_QUERY_STRING_TYPES",
    "CONSTANT_AND_VARIABLE_QUERY_STRING",
    "CONSTANT_QUERY_STRING",
    "CONTENT_TYPE_PARAMETERS",
    "DATETIME_OFFSETS",
    "DOCUMENT_TYPE",
    "DOCUMENT_TYPE_AS_MAP_VALUE",
    "DOCUMENT_TYPE_AS_PAYLOAD",
    "DUPLEX_STREAM",
    "DUPLEX_STREAM_WITH_DISTINCT_STREAMS",
    "DUPLEX_STREAM_WITH_INITIAL_MESSAGES",
    "EMPTY_INPUT_AND_EMPTY_OUTPUT",
    "ENDPOINT_OPERATION",
    "ENDPOINT_WITH_HOST_LABEL_OPERATION",
    "FRACTIONAL_SECONDS",
    "GREETING_WITH_ERRORS",
    "HOST_WITH_PATH_OPERATION",
    "HTTP_CHECKSUM_REQUIRED",
    "HTTP_EMPTY_PREFIX_HEADERS",
    "HTTP_ENUM_PAYLOAD",
    "HTTP_PAYLOAD_TRAITS",
    "HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE",
    "HTTP_PAYLOAD_WITH_STRUCTURE",
    "HTTP_PAYLOAD_WITH_UNION",
    "HTTP_PREFIX_HEADERS",
    "HTTP_PREFIX_HEADERS_IN_RESPONSE",
    "HTTP_QUERY_PARAMS_ONLY_OPERATION",
    "HTTP_REQUEST_WITH_FLOAT_LABELS",
    "HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH",
    "HTTP_REQUEST_WITH_LABELS",
    "HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT",
    "HTTP_REQUEST_WITH_REGEX_LITERAL",
    "HTTP_RESPONSE_CODE",
    "HTTP_STRING_PAYLOAD",
    "IGNORE_QUERY_PARAMS_IN_RESPONSE",
    "INPUT_AND_OUTPUT_WITH_HEADERS",
    "INPUT_STREAM",
    "INPUT_STREAM_WITH_INITIAL_REQUEST",
    "JSON_BLOBS",
    "JSON_ENUMS",
    "JSON_INT_ENUMS",
    "JSON_LISTS",
    "JSON_MAPS",
    "JSON_TIMESTAMPS",
    "JSON_UNIONS",
    "MALFORMED_ACCEPT_WITH_BODY",
    "MALFORMED_ACCEPT_WITH_GENERIC_STRING",
    "MALFORMED_ACCEPT_WITH_PAYLOAD",
    "MALFORMED_BLOB",
    "MALFORMED_BOOLEAN",
    "MALFORMED_BYTE",
    "MALFORMED_CONTENT_TYPE_WITHOUT_BODY",
    "MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT",
    "MALFORMED_CONTENT_TYPE_WITH_BODY",
    "MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING",
    "MALFORMED_CONTENT_TYPE_WITH_PAYLOAD",
    "MALFORMED_DOUBLE",
    "MALFORMED_FLOAT",
    "MALFORMED_INTEGER",
    "MALFORMED_LIST",
    "MALFORMED_LONG",
    "MALFORMED_MAP",
    "MALFORMED_REQUEST_BODY",
    "MALFORMED_SHORT",
    "MALFORMED_STRING",
    "MALFORMED_TIMESTAMP_BODY_DATE_TIME",
    "MALFORMED_TIMESTAMP_BODY_DEFAULT",
    "MALFORMED_TIMESTAMP_BODY_HTTP_DATE",
    "MALFORMED_TIMESTAMP_HEADER_DATE_TIME",
    "MALFORMED_TIMESTAMP_HEADER_DEFAULT",
    "MALFORMED_TIMESTAMP_HEADER_EPOCH",
    "MALFORMED_TIMESTAMP_PATH_DEFAULT",
    "MALFORMED_TIMESTAMP_PATH_EPOCH",
    "MALFORMED_TIMESTAMP_PATH_HTTP_DATE",
    "MALFORMED_TIMESTAMP_QUERY_DEFAULT",
    "MALFORMED_TIMESTAMP_QUERY_EPOCH",
    "MALFORMED_TIMESTAMP_QUERY_HTTP_DATE",
    "MALFORMED_UNION",
    "MEDIA_TYPE_HEADER",
    "NO_INPUT_AND_NO_OUTPUT",
    "NO_INPUT_AND_OUTPUT",
    "NULL_AND_EMPTY_HEADERS_CLIENT",
    "NULL_AND_EMPTY_HEADERS_SERVER",
    "OMITS_NULL_SERIALIZES_EMPTY_STRING",
    "OMITS_SERIALIZING_EMPTY_LISTS",
    "OPERATION_WITH_DEFAULTS",
    "OPERATION_WITH_NESTED_STRUCTURE",
    "OUTPUT_STREAM",
    "OUTPUT_STREAM_WITH_INITIAL_RESPONSE",
    "POST_PLAYER_ACTION",
    "POST_UNION_WITH_JSON_NAME",
    "PUT_WITH_CONTENT_ENCODING",
    "QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL",
    "QUERY_PARAMS_AS_STRING_LIST_MAP",
    "QUERY_PRECEDENCE",
    "RECURSIVE_SHAPES",
    "RESPONSE_CODE_HTTP_FALLBACK",
    "RESPONSE_CODE_REQUIRED",
    "SIMPLE_SCALAR_PROPERTIES",
    "SPARSE_JSON_LISTS",
    "SPARSE_JSON_MAPS",
    "STREAMING_TRAITS",
    "STREAMING_TRAITS_REQUIRE_LENGTH",
    "STREAMING_TRAITS_WITH_MEDIA_TYPE",
    "TEST_BODY_STRUCTURE",
    "TEST_GET_NO_INPUT_NO_PAYLOAD",
    "TEST_GET_NO_PAYLOAD",
    "TEST_PAYLOAD_BLOB",
    "TEST_PAYLOAD_STRUCTURE",
    "TEST_POST_NO_INPUT_NO_PAYLOAD",
    "TEST_POST_NO_PAYLOAD",
    "TIMESTAMP_FORMAT_HEADERS",
    "UNIT_INPUT_AND_OUTPUT",
    "AllQueryStringTypesInput",
    "AllQueryStringTypesInputDict",
    "AllQueryStringTypesOutput",
    "AsyncStreamingTraitsInputDict",
    "AsyncStreamingTraitsRequireLengthInputDict",
    "AsyncStreamingTraitsWithMediaTypeInputDict",
    "BlobPayloadEvent",
    "ClientOptionalDefaults",
    "ClientOptionalDefaultsDict",
    "ComplexError",
    "ComplexNestedErrorData",
    "ConstantAndVariableQueryStringInput",
    "ConstantAndVariableQueryStringInputDict",
    "ConstantAndVariableQueryStringOutput",
    "ConstantQueryStringInput",
    "ConstantQueryStringInputDict",
    "ConstantQueryStringOutput",
    "ContentTypeParametersInput",
    "ContentTypeParametersInputDict",
    "ContentTypeParametersOutput",
    "DatetimeOffsetsInput",
    "DatetimeOffsetsInputDict",
    "DatetimeOffsetsOutput",
    "Defaults",
    "DefaultsDict",
    "Dialog",
    "DialogDict",
    "DocumentTypeAsMapValueInput",
    "DocumentTypeAsMapValueInputDict",
    "DocumentTypeAsMapValueOutput",
    "DocumentTypeAsPayloadInput",
    "DocumentTypeAsPayloadInputDict",
    "DocumentTypeAsPayloadOutput",
    "DocumentTypeInput",
    "DocumentTypeInputDict",
    "DocumentTypeOutput",
    "DuplexStreamInput",
    "DuplexStreamInputDict",
    "DuplexStreamOutput",
    "DuplexStreamWithDistinctStreamsInput",
    "DuplexStreamWithDistinctStreamsInputDict",
    "DuplexStreamWithDistinctStreamsOutput",
    "DuplexStreamWithInitialMessagesInput",
    "DuplexStreamWithInitialMessagesInputDict",
    "DuplexStreamWithInitialMessagesOutput",
    "EmptyInputAndEmptyOutputInput",
    "EmptyInputAndEmptyOutputInputDict",
    "EmptyInputAndEmptyOutputOutput",
    "EndpointOperationInput",
    "EndpointOperationInputDict",
    "EndpointOperationOutput",
    "EndpointWithHostLabelOperationInput",
    "EndpointWithHostLabelOperationInputDict",
    "EndpointWithHostLabelOperationOutput",
    "ErrorEvent",
    "EventStream",
    "EventStreamBlobPayload",
    "EventStreamError",
    "EventStreamHeaders",
    "EventStreamHeadersAndExplicitPayload",
    "EventStreamHeadersAndImplicitPayload",
    "EventStreamStringPayload",
    "EventStreamStructurePayload",
    "EventStreamUnionPayload",
    "EventStreamUnknown",
    "Farewell",
    "FarewellDict",
    "FooEnum",
    "FooError",
    "FractionalSecondsInput",
    "FractionalSecondsInputDict",
    "FractionalSecondsOutput",
    "GreetingStruct",
    "GreetingStructDict",
    "GreetingWithErrorsInput",
    "GreetingWithErrorsInputDict",
    "GreetingWithErrorsOutput",
    "HeadersAndExplicitPayloadEvent",
    "HeadersAndImplicitPayloadEvent",
    "HeadersEvent",
    "HostWithPathOperationInput",
    "HostWithPathOperationInputDict",
    "HostWithPathOperationOutput",
    "HttpChecksumRequiredInput",
    "HttpChecksumRequiredInputDict",
    "HttpChecksumRequiredOutput",
    "HttpEmptyPrefixHeadersInput",
    "HttpEmptyPrefixHeadersInputDict",
    "HttpEmptyPrefixHeadersOutput",
    "HttpEnumPayloadInput",
    "HttpEnumPayloadInputDict",
    "HttpEnumPayloadOutput",
    "HttpPayloadTraitsInput",
    "HttpPayloadTraitsInputDict",
    "HttpPayloadTraitsOutput",
    "HttpPayloadTraitsWithMediaTypeInput",
    "HttpPayloadTraitsWithMediaTypeInputDict",
    "HttpPayloadTraitsWithMediaTypeOutput",
    "HttpPayloadWithStructureInput",
    "HttpPayloadWithStructureInputDict",
    "HttpPayloadWithStructureOutput",
    "HttpPayloadWithUnionInput",
    "HttpPayloadWithUnionInputDict",
    "HttpPayloadWithUnionOutput",
    "HttpPrefixHeadersInResponseInput",
    "HttpPrefixHeadersInResponseInputDict",
    "HttpPrefixHeadersInResponseOutput",
    "HttpPrefixHeadersInput",
    "HttpPrefixHeadersInputDict",
    "HttpPrefixHeadersOutput",
    "HttpQueryParamsOnlyOperationInput",
    "HttpQueryParamsOnlyOperationInputDict",
    "HttpQueryParamsOnlyOperationOutput",
    "HttpRequestWithFloatLabelsInput",
    "HttpRequestWithFloatLabelsInputDict",
    "HttpRequestWithFloatLabelsOutput",
    "HttpRequestWithGreedyLabelInPathInput",
    "HttpRequestWithGreedyLabelInPathInputDict",
    "HttpRequestWithGreedyLabelInPathOutput",
    "HttpRequestWithLabelsAndTimestampFormatInput",
    "HttpRequestWithLabelsAndTimestampFormatInputDict",
    "HttpRequestWithLabelsAndTimestampFormatOutput",
    "HttpRequestWithLabelsInput",
    "HttpRequestWithLabelsInputDict",
    "HttpRequestWithLabelsOutput",
    "HttpRequestWithRegexLiteralInput",
    "HttpRequestWithRegexLiteralInputDict",
    "HttpRequestWithRegexLiteralOutput",
    "HttpResponseCodeInput",
    "HttpResponseCodeInputDict",
    "HttpResponseCodeOutput",
    "HttpStringPayloadInput",
    "HttpStringPayloadInputDict",
    "HttpStringPayloadOutput",
    "IgnoreQueryParamsInResponseInput",
    "IgnoreQueryParamsInResponseInputDict",
    "IgnoreQueryParamsInResponseOutput",
    "InputAndOutputWithHeadersInput",
    "InputAndOutputWithHeadersInputDict",
    "InputAndOutputWithHeadersOutput",
    "InputStreamInput",
    "InputStreamInputDict",
    "InputStreamOutput",
    "InputStreamWithInitialRequestInput",
    "InputStreamWithInitialRequestInputDict",
    "InputStreamWithInitialRequestOutput",
    "IntegerEnum",
    "InvalidGreeting",
    "JsonBlobsInput",
    "JsonBlobsInputDict",
    "JsonBlobsOutput",
    "JsonEnumsInput",
    "JsonEnumsInputDict",
    "JsonEnumsOutput",
    "JsonIntEnumsInput",
    "JsonIntEnumsInputDict",
    "JsonIntEnumsOutput",
    "JsonListsInput",
    "JsonListsInputDict",
    "JsonListsOutput",
    "JsonMapsInput",
    "JsonMapsInputDict",
    "JsonMapsOutput",
    "JsonTimestampsInput",
    "JsonTimestampsInputDict",
    "JsonTimestampsOutput",
    "JsonUnionsInput",
    "JsonUnionsInputDict",
    "JsonUnionsOutput",
    "MalformedAcceptWithBodyInput",
    "MalformedAcceptWithBodyInputDict",
    "MalformedAcceptWithBodyOutput",
    "MalformedAcceptWithGenericStringInput",
    "MalformedAcceptWithGenericStringInputDict",
    "MalformedAcceptWithGenericStringOutput",
    "MalformedAcceptWithPayloadInput",
    "MalformedAcceptWithPayloadInputDict",
    "MalformedAcceptWithPayloadOutput",
    "MalformedBlobInput",
    "MalformedBlobInputDict",
    "MalformedBlobOutput",
    "MalformedBooleanInput",
    "MalformedBooleanInputDict",
    "MalformedBooleanOutput",
    "MalformedByteInput",
    "MalformedByteInputDict",
    "MalformedByteOutput",
    "MalformedContentTypeWithBodyInput",
    "MalformedContentTypeWithBodyInputDict",
    "MalformedContentTypeWithBodyOutput",
    "MalformedContentTypeWithGenericStringInput",
    "MalformedContentTypeWithGenericStringInputDict",
    "MalformedContentTypeWithGenericStringOutput",
    "MalformedContentTypeWithPayloadInput",
    "MalformedContentTypeWithPayloadInputDict",
    "MalformedContentTypeWithPayloadOutput",
    "MalformedContentTypeWithoutBodyEmptyInputInput",
    "MalformedContentTypeWithoutBodyEmptyInputInputDict",
    "MalformedContentTypeWithoutBodyEmptyInputOutput",
    "MalformedContentTypeWithoutBodyInput",
    "MalformedContentTypeWithoutBodyInputDict",
    "MalformedContentTypeWithoutBodyOutput",
    "MalformedDoubleInput",
    "MalformedDoubleInputDict",
    "MalformedDoubleOutput",
    "MalformedFloatInput",
    "MalformedFloatInputDict",
    "MalformedFloatOutput",
    "MalformedIntegerInput",
    "MalformedIntegerInputDict",
    "MalformedIntegerOutput",
    "MalformedListInput",
    "MalformedListInputDict",
    "MalformedListOutput",
    "MalformedLongInput",
    "MalformedLongInputDict",
    "MalformedLongOutput",
    "MalformedMapInput",
    "MalformedMapInputDict",
    "MalformedMapOutput",
    "MalformedRequestBodyInput",
    "MalformedRequestBodyInputDict",
    "MalformedRequestBodyOutput",
    "MalformedShortInput",
    "MalformedShortInputDict",
    "MalformedShortOutput",
    "MalformedStringInput",
    "MalformedStringInputDict",
    "MalformedStringOutput",
    "MalformedTimestampBodyDateTimeInput",
    "MalformedTimestampBodyDateTimeInputDict",
    "MalformedTimestampBodyDateTimeOutput",
    "MalformedTimestampBodyDefaultInput",
    "MalformedTimestampBodyDefaultInputDict",
    "MalformedTimestampBodyDefaultOutput",
    "MalformedTimestampBodyHttpDateInput",
    "MalformedTimestampBodyHttpDateInputDict",
    "MalformedTimestampBodyHttpDateOutput",
    "MalformedTimestampHeaderDateTimeInput",
    "MalformedTimestampHeaderDateTimeInputDict",
    "MalformedTimestampHeaderDateTimeOutput",
    "MalformedTimestampHeaderDefaultInput",
    "MalformedTimestampHeaderDefaultInputDict",
    "MalformedTimestampHeaderDefaultOutput",
    "MalformedTimestampHeaderEpochInput",
    "MalformedTimestampHeaderEpochInputDict",
    "MalformedTimestampHeaderEpochOutput",
    "MalformedTimestampPathDefaultInput",
    "MalformedTimestampPathDefaultInputDict",
    "MalformedTimestampPathDefaultOutput",
    "MalformedTimestampPathEpochInput",
    "MalformedTimestampPathEpochInputDict",
    "MalformedTimestampPathEpochOutput",
    "MalformedTimestampPathHttpDateInput",
    "MalformedTimestampPathHttpDateInputDict",
    "MalformedTimestampPathHttpDateOutput",
    "MalformedTimestampQueryDefaultInput",
    "MalformedTimestampQueryDefaultInputDict",
    "MalformedTimestampQueryDefaultOutput",
    "MalformedTimestampQueryEpochInput",
    "MalformedTimestampQueryEpochInputDict",
    "MalformedTimestampQueryEpochOutput",
    "MalformedTimestampQueryHttpDateInput",
    "MalformedTimestampQueryHttpDateInputDict",
    "MalformedTimestampQueryHttpDateOutput",
    "MalformedUnionInput",
    "MalformedUnionInputDict",
    "MalformedUnionOutput",
    "MediaTypeHeaderInput",
    "MediaTypeHeaderInputDict",
    "MediaTypeHeaderOutput",
    "MyUnion",
    "MyUnionBlobValue",
    "MyUnionBlobValueDict",
    "MyUnionBooleanValue",
    "MyUnionBooleanValueDict",
    "MyUnionDict",
    "MyUnionEnumValue",
    "MyUnionEnumValueDict",
    "MyUnionListValue",
    "MyUnionListValueDict",
    "MyUnionMapValue",
    "MyUnionMapValueDict",
    "MyUnionNumberValue",
    "MyUnionNumberValueDict",
    "MyUnionRenamedStructureValue",
    "MyUnionRenamedStructureValueDict",
    "MyUnionStringValue",
    "MyUnionStringValueDict",
    "MyUnionStructureValue",
    "MyUnionStructureValueDict",
    "MyUnionTimestampValue",
    "MyUnionTimestampValueDict",
    "MyUnionUnionValue",
    "MyUnionUnionValueDict",
    "MyUnionUnknown",
    "NestedPayload",
    "NestedPayloadDict",
    "NestedUnion",
    "NestedUnionDict",
    "NestedUnionStringValue",
    "NestedUnionStringValueDict",
    "NestedUnionUnknown",
    "NoInputAndNoOutputInput",
    "NoInputAndNoOutputInputDict",
    "NoInputAndNoOutputOutput",
    "NoInputAndOutputInput",
    "NoInputAndOutputInputDict",
    "NoInputAndOutputOutput",
    "NullAndEmptyHeadersClientInput",
    "NullAndEmptyHeadersClientInputDict",
    "NullAndEmptyHeadersClientOutput",
    "NullAndEmptyHeadersServerInput",
    "NullAndEmptyHeadersServerInputDict",
    "NullAndEmptyHeadersServerOutput",
    "OmitsNullSerializesEmptyStringInput",
    "OmitsNullSerializesEmptyStringInputDict",
    "OmitsNullSerializesEmptyStringOutput",
    "OmitsSerializingEmptyListsInput",
    "OmitsSerializingEmptyListsInputDict",
    "OmitsSerializingEmptyListsOutput",
    "OperationWithDefaultsInput",
    "OperationWithDefaultsInputDict",
    "OperationWithDefaultsOutput",
    "OperationWithNestedStructureInput",
    "OperationWithNestedStructureInputDict",
    "OperationWithNestedStructureOutput",
    "OutputStreamInput",
    "OutputStreamInputDict",
    "OutputStreamOutput",
    "OutputStreamWithInitialResponseInput",
    "OutputStreamWithInitialResponseInputDict",
    "OutputStreamWithInitialResponseOutput",
    "PayloadConfig",
    "PayloadConfigDict",
    "PayloadStructure",
    "PayloadUnion",
    "PayloadUnionUnionMember",
    "PayloadUnionUnknown",
    "PlayerAction",
    "PlayerActionDict",
    "PlayerActionQuit",
    "PlayerActionQuitDict",
    "PlayerActionUnknown",
    "PostPlayerActionInput",
    "PostPlayerActionInputDict",
    "PostPlayerActionOutput",
    "PostUnionWithJsonNameInput",
    "PostUnionWithJsonNameInputDict",
    "PostUnionWithJsonNameOutput",
    "PutWithContentEncodingInput",
    "PutWithContentEncodingInputDict",
    "PutWithContentEncodingOutput",
    "QueryIdempotencyTokenAutoFillInput",
    "QueryIdempotencyTokenAutoFillInputDict",
    "QueryIdempotencyTokenAutoFillOutput",
    "QueryParamsAsStringListMapInput",
    "QueryParamsAsStringListMapInputDict",
    "QueryParamsAsStringListMapOutput",
    "QueryPrecedenceInput",
    "QueryPrecedenceInputDict",
    "QueryPrecedenceOutput",
    "RecursiveShapesInput",
    "RecursiveShapesInputDict",
    "RecursiveShapesInputOutputNested1",
    "RecursiveShapesInputOutputNested1Dict",
    "RecursiveShapesInputOutputNested2",
    "RecursiveShapesInputOutputNested2Dict",
    "RecursiveShapesOutput",
    "RenamedGreeting",
    "RenamedGreetingDict",
    "ResponseCodeHttpFallbackInput",
    "ResponseCodeHttpFallbackInputDict",
    "ResponseCodeHttpFallbackOutput",
    "ResponseCodeRequiredInput",
    "ResponseCodeRequiredInputDict",
    "ResponseCodeRequiredOutput",
    "ServiceError",
    "ServiceUnavailableError",
    "SimpleScalarPropertiesInput",
    "SimpleScalarPropertiesInputDict",
    "SimpleScalarPropertiesOutput",
    "SimpleUnion",
    "SimpleUnionDict",
    "SimpleUnionInt",
    "SimpleUnionIntDict",
    "SimpleUnionString",
    "SimpleUnionStringDict",
    "SimpleUnionUnknown",
    "SingletonEvent",
    "SingletonEventStream",
    "SingletonEventStreamSingleton",
    "SingletonEventStreamUnknown",
    "SparseJsonListsInput",
    "SparseJsonListsInputDict",
    "SparseJsonListsOutput",
    "SparseJsonMapsInput",
    "SparseJsonMapsInputDict",
    "SparseJsonMapsOutput",
    "StreamingTraitsInput",
    "StreamingTraitsInputDict",
    "StreamingTraitsOutput",
    "StreamingTraitsRequireLengthInput",
    "StreamingTraitsRequireLengthInputDict",
    "StreamingTraitsRequireLengthOutput",
    "StreamingTraitsWithMediaTypeInput",
    "StreamingTraitsWithMediaTypeInputDict",
    "StreamingTraitsWithMediaTypeOutput",
    "StringEnum",
    "StringPayloadEvent",
    "StructureListMember",
    "StructureListMemberDict",
    "StructurePayloadEvent",
    "TestBodyStructureInput",
    "TestBodyStructureInputDict",
    "TestBodyStructureOutput",
    "TestConfig",
    "TestConfigDict",
    "TestEnum",
    "TestGetNoInputNoPayloadInput",
    "TestGetNoInputNoPayloadInputDict",
    "TestGetNoInputNoPayloadOutput",
    "TestGetNoPayloadInput",
    "TestGetNoPayloadInputDict",
    "TestGetNoPayloadOutput",
    "TestIntEnum",
    "TestPayloadBlobInput",
    "TestPayloadBlobInputDict",
    "TestPayloadBlobOutput",
    "TestPayloadStructureInput",
    "TestPayloadStructureInputDict",
    "TestPayloadStructureOutput",
    "TestPostNoInputNoPayloadInput",
    "TestPostNoInputNoPayloadInputDict",
    "TestPostNoInputNoPayloadOutput",
    "TestPostNoPayloadInput",
    "TestPostNoPayloadInputDict",
    "TestPostNoPayloadOutput",
    "TimestampFormatHeadersInput",
    "TimestampFormatHeadersInputDict",
    "TimestampFormatHeadersOutput",
    "TopLevel",
    "TopLevelDict",
    "UnionPayload",
    "UnionPayloadDict",
    "UnionPayloadEvent",
    "UnionPayloadGreeting",
    "UnionPayloadGreetingDict",
    "UnionPayloadUnknown",
    "UnionWithJsonName",
    "UnionWithJsonNameBar",
    "UnionWithJsonNameBarDict",
    "UnionWithJsonNameBaz",
    "UnionWithJsonNameBazDict",
    "UnionWithJsonNameDict",
    "UnionWithJsonNameFoo",
    "UnionWithJsonNameFooDict",
    "UnionWithJsonNameUnknown",
    "Unit",
    "UnitInputAndOutputInput",
    "UnitInputAndOutputInputDict",
    "UnitInputAndOutputOutput",
    "_EventStreamDeserializer",
    "_MyUnionDeserializer",
    "_NestedUnionDeserializer",
    "_PayloadUnionDeserializer",
    "_PlayerActionDeserializer",
    "_SimpleUnionDeserializer",
    "_SingletonEventStreamDeserializer",
    "_UnionPayloadDeserializer",
    "_UnionWithJsonNameDeserializer",
]

class _SerdeShape:
    def serialize(self, serializer: ShapeSerializer) -> None: ...
    def serialize_members(self, serializer: ShapeSerializer) -> None: ...
    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> Self: ...

class ServiceError(ModeledError):
    """
    Base error for all errors in the service.

    Some exceptions do not extend from this class, including synthetic,
    implicit, and shared exception types.
    """

@dataclass(kw_only=True)
class Unit(_SerdeShape):
    pass

class UnitDict(TypedDict, total=False):
    "Dictionary form of `Unit`."

ALL_QUERY_STRING_TYPES: APIOperation[
    AllQueryStringTypesInput, AllQueryStringTypesOutput
]
CONSTANT_AND_VARIABLE_QUERY_STRING: APIOperation[
    ConstantAndVariableQueryStringInput, ConstantAndVariableQueryStringOutput
]
CONSTANT_QUERY_STRING: APIOperation[ConstantQueryStringInput, ConstantQueryStringOutput]
CONTENT_TYPE_PARAMETERS: APIOperation[
    ContentTypeParametersInput, ContentTypeParametersOutput
]
DATETIME_OFFSETS: APIOperation[DatetimeOffsetsInput, DatetimeOffsetsOutput]
DOCUMENT_TYPE: APIOperation[DocumentTypeInput, DocumentTypeOutput]
DOCUMENT_TYPE_AS_MAP_VALUE: APIOperation[
    DocumentTypeAsMapValueInput, DocumentTypeAsMapValueOutput
]
DOCUMENT_TYPE_AS_PAYLOAD: APIOperation[
    DocumentTypeAsPayloadInput, DocumentTypeAsPayloadOutput
]
DUPLEX_STREAM: APIOperation[DuplexStreamInput, DuplexStreamOutput]
DUPLEX_STREAM_WITH_DISTINCT_STREAMS: APIOperation[
    DuplexStreamWithDistinctStreamsInput, DuplexStreamWithDistinctStreamsOutput
]
DUPLEX_STREAM_WITH_INITIAL_MESSAGES: APIOperation[
    DuplexStreamWithInitialMessagesInput, DuplexStreamWithInitialMessagesOutput
]
EMPTY_INPUT_AND_EMPTY_OUTPUT: APIOperation[
    EmptyInputAndEmptyOutputInput, EmptyInputAndEmptyOutputOutput
]
ENDPOINT_OPERATION: APIOperation[EndpointOperationInput, EndpointOperationOutput]
ENDPOINT_WITH_HOST_LABEL_OPERATION: APIOperation[
    EndpointWithHostLabelOperationInput, EndpointWithHostLabelOperationOutput
]
FRACTIONAL_SECONDS: APIOperation[FractionalSecondsInput, FractionalSecondsOutput]
GREETING_WITH_ERRORS: APIOperation[GreetingWithErrorsInput, GreetingWithErrorsOutput]
HOST_WITH_PATH_OPERATION: APIOperation[
    HostWithPathOperationInput, HostWithPathOperationOutput
]
HTTP_CHECKSUM_REQUIRED: APIOperation[
    HttpChecksumRequiredInput, HttpChecksumRequiredOutput
]
HTTP_EMPTY_PREFIX_HEADERS: APIOperation[
    HttpEmptyPrefixHeadersInput, HttpEmptyPrefixHeadersOutput
]
HTTP_ENUM_PAYLOAD: APIOperation[HttpEnumPayloadInput, HttpEnumPayloadOutput]
HTTP_PAYLOAD_TRAITS: APIOperation[HttpPayloadTraitsInput, HttpPayloadTraitsOutput]
HTTP_PAYLOAD_TRAITS_WITH_MEDIA_TYPE: APIOperation[
    HttpPayloadTraitsWithMediaTypeInput, HttpPayloadTraitsWithMediaTypeOutput
]
HTTP_PAYLOAD_WITH_STRUCTURE: APIOperation[
    HttpPayloadWithStructureInput, HttpPayloadWithStructureOutput
]
HTTP_PAYLOAD_WITH_UNION: APIOperation[
    HttpPayloadWithUnionInput, HttpPayloadWithUnionOutput
]
HTTP_PREFIX_HEADERS: APIOperation[HttpPrefixHeadersInput, HttpPrefixHeadersOutput]
HTTP_PREFIX_HEADERS_IN_RESPONSE: APIOperation[
    HttpPrefixHeadersInResponseInput, HttpPrefixHeadersInResponseOutput
]
HTTP_QUERY_PARAMS_ONLY_OPERATION: APIOperation[
    HttpQueryParamsOnlyOperationInput, HttpQueryParamsOnlyOperationOutput
]
HTTP_REQUEST_WITH_FLOAT_LABELS: APIOperation[
    HttpRequestWithFloatLabelsInput, HttpRequestWithFloatLabelsOutput
]
HTTP_REQUEST_WITH_GREEDY_LABEL_IN_PATH: APIOperation[
    HttpRequestWithGreedyLabelInPathInput, HttpRequestWithGreedyLabelInPathOutput
]
HTTP_REQUEST_WITH_LABELS: APIOperation[
    HttpRequestWithLabelsInput, HttpRequestWithLabelsOutput
]
HTTP_REQUEST_WITH_LABELS_AND_TIMESTAMP_FORMAT: APIOperation[
    HttpRequestWithLabelsAndTimestampFormatInput,
    HttpRequestWithLabelsAndTimestampFormatOutput,
]
HTTP_REQUEST_WITH_REGEX_LITERAL: APIOperation[
    HttpRequestWithRegexLiteralInput, HttpRequestWithRegexLiteralOutput
]
HTTP_RESPONSE_CODE: APIOperation[HttpResponseCodeInput, HttpResponseCodeOutput]
HTTP_STRING_PAYLOAD: APIOperation[HttpStringPayloadInput, HttpStringPayloadOutput]
IGNORE_QUERY_PARAMS_IN_RESPONSE: APIOperation[
    IgnoreQueryParamsInResponseInput, IgnoreQueryParamsInResponseOutput
]
INPUT_AND_OUTPUT_WITH_HEADERS: APIOperation[
    InputAndOutputWithHeadersInput, InputAndOutputWithHeadersOutput
]
INPUT_STREAM: APIOperation[InputStreamInput, InputStreamOutput]
INPUT_STREAM_WITH_INITIAL_REQUEST: APIOperation[
    InputStreamWithInitialRequestInput, InputStreamWithInitialRequestOutput
]
JSON_BLOBS: APIOperation[JsonBlobsInput, JsonBlobsOutput]
JSON_ENUMS: APIOperation[JsonEnumsInput, JsonEnumsOutput]
JSON_INT_ENUMS: APIOperation[JsonIntEnumsInput, JsonIntEnumsOutput]
JSON_LISTS: APIOperation[JsonListsInput, JsonListsOutput]
JSON_MAPS: APIOperation[JsonMapsInput, JsonMapsOutput]
JSON_TIMESTAMPS: APIOperation[JsonTimestampsInput, JsonTimestampsOutput]
JSON_UNIONS: APIOperation[JsonUnionsInput, JsonUnionsOutput]
MALFORMED_ACCEPT_WITH_BODY: APIOperation[
    MalformedAcceptWithBodyInput, MalformedAcceptWithBodyOutput
]
MALFORMED_ACCEPT_WITH_GENERIC_STRING: APIOperation[
    MalformedAcceptWithGenericStringInput, MalformedAcceptWithGenericStringOutput
]
MALFORMED_ACCEPT_WITH_PAYLOAD: APIOperation[
    MalformedAcceptWithPayloadInput, MalformedAcceptWithPayloadOutput
]
MALFORMED_BLOB: APIOperation[MalformedBlobInput, MalformedBlobOutput]
MALFORMED_BOOLEAN: APIOperation[MalformedBooleanInput, MalformedBooleanOutput]
MALFORMED_BYTE: APIOperation[MalformedByteInput, MalformedByteOutput]
MALFORMED_CONTENT_TYPE_WITH_BODY: APIOperation[
    MalformedContentTypeWithBodyInput, MalformedContentTypeWithBodyOutput
]
MALFORMED_CONTENT_TYPE_WITH_GENERIC_STRING: APIOperation[
    MalformedContentTypeWithGenericStringInput,
    MalformedContentTypeWithGenericStringOutput,
]
MALFORMED_CONTENT_TYPE_WITH_PAYLOAD: APIOperation[
    MalformedContentTypeWithPayloadInput, MalformedContentTypeWithPayloadOutput
]
MALFORMED_CONTENT_TYPE_WITHOUT_BODY: APIOperation[
    MalformedContentTypeWithoutBodyInput, MalformedContentTypeWithoutBodyOutput
]
MALFORMED_CONTENT_TYPE_WITHOUT_BODY_EMPTY_INPUT: APIOperation[
    MalformedContentTypeWithoutBodyEmptyInputInput,
    MalformedContentTypeWithoutBodyEmptyInputOutput,
]
MALFORMED_DOUBLE: APIOperation[MalformedDoubleInput, MalformedDoubleOutput]
MALFORMED_FLOAT: APIOperation[MalformedFloatInput, MalformedFloatOutput]
MALFORMED_INTEGER: APIOperation[MalformedIntegerInput, MalformedIntegerOutput]
MALFORMED_LIST: APIOperation[MalformedListInput, MalformedListOutput]
MALFORMED_LONG: APIOperation[MalformedLongInput, MalformedLongOutput]
MALFORMED_MAP: APIOperation[MalformedMapInput, MalformedMapOutput]
MALFORMED_REQUEST_BODY: APIOperation[
    MalformedRequestBodyInput, MalformedRequestBodyOutput
]
MALFORMED_SHORT: APIOperation[MalformedShortInput, MalformedShortOutput]
MALFORMED_STRING: APIOperation[MalformedStringInput, MalformedStringOutput]
MALFORMED_TIMESTAMP_BODY_DATE_TIME: APIOperation[
    MalformedTimestampBodyDateTimeInput, MalformedTimestampBodyDateTimeOutput
]
MALFORMED_TIMESTAMP_BODY_DEFAULT: APIOperation[
    MalformedTimestampBodyDefaultInput, MalformedTimestampBodyDefaultOutput
]
MALFORMED_TIMESTAMP_BODY_HTTP_DATE: APIOperation[
    MalformedTimestampBodyHttpDateInput, MalformedTimestampBodyHttpDateOutput
]
MALFORMED_TIMESTAMP_HEADER_DATE_TIME: APIOperation[
    MalformedTimestampHeaderDateTimeInput, MalformedTimestampHeaderDateTimeOutput
]
MALFORMED_TIMESTAMP_HEADER_DEFAULT: APIOperation[
    MalformedTimestampHeaderDefaultInput, MalformedTimestampHeaderDefaultOutput
]
MALFORMED_TIMESTAMP_HEADER_EPOCH: APIOperation[
    MalformedTimestampHeaderEpochInput, MalformedTimestampHeaderEpochOutput
]
MALFORMED_TIMESTAMP_PATH_DEFAULT: APIOperation[
    MalformedTimestampPathDefaultInput, MalformedTimestampPathDefaultOutput
]
MALFORMED_TIMESTAMP_PATH_EPOCH: APIOperation[
    MalformedTimestampPathEpochInput, MalformedTimestampPathEpochOutput
]
MALFORMED_TIMESTAMP_PATH_HTTP_DATE: APIOperation[
    MalformedTimestampPathHttpDateInput, MalformedTimestampPathHttpDateOutput
]
MALFORMED_TIMESTAMP_QUERY_DEFAULT: APIOperation[
    MalformedTimestampQueryDefaultInput, MalformedTimestampQueryDefaultOutput
]
MALFORMED_TIMESTAMP_QUERY_EPOCH: APIOperation[
    MalformedTimestampQueryEpochInput, MalformedTimestampQueryEpochOutput
]
MALFORMED_TIMESTAMP_QUERY_HTTP_DATE: APIOperation[
    MalformedTimestampQueryHttpDateInput, MalformedTimestampQueryHttpDateOutput
]
MALFORMED_UNION: APIOperation[MalformedUnionInput, MalformedUnionOutput]
MEDIA_TYPE_HEADER: APIOperation[MediaTypeHeaderInput, MediaTypeHeaderOutput]
NO_INPUT_AND_NO_OUTPUT: APIOperation[NoInputAndNoOutputInput, NoInputAndNoOutputOutput]
NO_INPUT_AND_OUTPUT: APIOperation[NoInputAndOutputInput, NoInputAndOutputOutput]
NULL_AND_EMPTY_HEADERS_CLIENT: APIOperation[
    NullAndEmptyHeadersClientInput, NullAndEmptyHeadersClientOutput
]
NULL_AND_EMPTY_HEADERS_SERVER: APIOperation[
    NullAndEmptyHeadersServerInput, NullAndEmptyHeadersServerOutput
]
OMITS_NULL_SERIALIZES_EMPTY_STRING: APIOperation[
    OmitsNullSerializesEmptyStringInput, OmitsNullSerializesEmptyStringOutput
]
OMITS_SERIALIZING_EMPTY_LISTS: APIOperation[
    OmitsSerializingEmptyListsInput, OmitsSerializingEmptyListsOutput
]
OPERATION_WITH_DEFAULTS: APIOperation[
    OperationWithDefaultsInput, OperationWithDefaultsOutput
]
OPERATION_WITH_NESTED_STRUCTURE: APIOperation[
    OperationWithNestedStructureInput, OperationWithNestedStructureOutput
]
OUTPUT_STREAM: APIOperation[OutputStreamInput, OutputStreamOutput]
OUTPUT_STREAM_WITH_INITIAL_RESPONSE: APIOperation[
    OutputStreamWithInitialResponseInput, OutputStreamWithInitialResponseOutput
]
POST_PLAYER_ACTION: APIOperation[PostPlayerActionInput, PostPlayerActionOutput]
POST_UNION_WITH_JSON_NAME: APIOperation[
    PostUnionWithJsonNameInput, PostUnionWithJsonNameOutput
]
PUT_WITH_CONTENT_ENCODING: APIOperation[
    PutWithContentEncodingInput, PutWithContentEncodingOutput
]
QUERY_IDEMPOTENCY_TOKEN_AUTO_FILL: APIOperation[
    QueryIdempotencyTokenAutoFillInput, QueryIdempotencyTokenAutoFillOutput
]
QUERY_PARAMS_AS_STRING_LIST_MAP: APIOperation[
    QueryParamsAsStringListMapInput, QueryParamsAsStringListMapOutput
]
QUERY_PRECEDENCE: APIOperation[QueryPrecedenceInput, QueryPrecedenceOutput]
RECURSIVE_SHAPES: APIOperation[RecursiveShapesInput, RecursiveShapesOutput]
RESPONSE_CODE_HTTP_FALLBACK: APIOperation[
    ResponseCodeHttpFallbackInput, ResponseCodeHttpFallbackOutput
]
RESPONSE_CODE_REQUIRED: APIOperation[
    ResponseCodeRequiredInput, ResponseCodeRequiredOutput
]
SIMPLE_SCALAR_PROPERTIES: APIOperation[
    SimpleScalarPropertiesInput, SimpleScalarPropertiesOutput
]
SPARSE_JSON_LISTS: APIOperation[SparseJsonListsInput, SparseJsonListsOutput]
SPARSE_JSON_MAPS: APIOperation[SparseJsonMapsInput, SparseJsonMapsOutput]
STREAMING_TRAITS: APIOperation[StreamingTraitsInput, StreamingTraitsOutput]
STREAMING_TRAITS_REQUIRE_LENGTH: APIOperation[
    StreamingTraitsRequireLengthInput, StreamingTraitsRequireLengthOutput
]
STREAMING_TRAITS_WITH_MEDIA_TYPE: APIOperation[
    StreamingTraitsWithMediaTypeInput, StreamingTraitsWithMediaTypeOutput
]
TEST_BODY_STRUCTURE: APIOperation[TestBodyStructureInput, TestBodyStructureOutput]
TEST_GET_NO_INPUT_NO_PAYLOAD: APIOperation[
    TestGetNoInputNoPayloadInput, TestGetNoInputNoPayloadOutput
]
TEST_GET_NO_PAYLOAD: APIOperation[TestGetNoPayloadInput, TestGetNoPayloadOutput]
TEST_PAYLOAD_BLOB: APIOperation[TestPayloadBlobInput, TestPayloadBlobOutput]
TEST_PAYLOAD_STRUCTURE: APIOperation[
    TestPayloadStructureInput, TestPayloadStructureOutput
]
TEST_POST_NO_INPUT_NO_PAYLOAD: APIOperation[
    TestPostNoInputNoPayloadInput, TestPostNoInputNoPayloadOutput
]
TEST_POST_NO_PAYLOAD: APIOperation[TestPostNoPayloadInput, TestPostNoPayloadOutput]
TIMESTAMP_FORMAT_HEADERS: APIOperation[
    TimestampFormatHeadersInput, TimestampFormatHeadersOutput
]
UNIT_INPUT_AND_OUTPUT: APIOperation[UnitInputAndOutputInput, UnitInputAndOutputOutput]
