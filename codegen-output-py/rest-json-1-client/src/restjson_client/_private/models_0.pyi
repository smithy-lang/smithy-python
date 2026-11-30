from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum, StrEnum
from typing import Required, TypedDict

from smithy_core.aio.interfaces import (
    StreamingBlob as _smithy_core_aio_interfaces_StreamingBlob,
)
from smithy_core.deserializers import ShapeDeserializer
from smithy_core.documents import Document
from smithy_core.interfaces import (
    StreamingBlob as _smithy_core_interfaces_StreamingBlob,
)
from smithy_core.response import ErrorResponseMetadata, ResponseMetadata
from smithy_core.types import UnknownEnumMixin

from ..models import (
    BlobPayloadEvent as ___models_BlobPayloadEvent,
)
from ..models import (
    ClientOptionalDefaults as ___models_ClientOptionalDefaults,
)
from ..models import (
    ClientOptionalDefaultsDict as ___models_ClientOptionalDefaultsDict,
)
from ..models import (
    ComplexNestedErrorData as ___models_ComplexNestedErrorData,
)
from ..models import (
    Defaults as ___models_Defaults,
)
from ..models import (
    DefaultsDict as ___models_DefaultsDict,
)
from ..models import (
    Dialog as ___models_Dialog,
)
from ..models import (
    DialogDict as ___models_DialogDict,
)
from ..models import (
    ErrorEvent as ___models_ErrorEvent,
)
from ..models import (
    EventStream as ___models_EventStream,
)
from ..models import (
    EventStreamBlobPayload as ___models_EventStreamBlobPayload,
)
from ..models import (
    EventStreamError as ___models_EventStreamError,
)
from ..models import (
    EventStreamHeaders as ___models_EventStreamHeaders,
)
from ..models import (
    EventStreamHeadersAndExplicitPayload as ___models_EventStreamHeadersAndExplicitPayload,
)
from ..models import (
    EventStreamHeadersAndImplicitPayload as ___models_EventStreamHeadersAndImplicitPayload,
)
from ..models import (
    EventStreamStringPayload as ___models_EventStreamStringPayload,
)
from ..models import (
    EventStreamStructurePayload as ___models_EventStreamStructurePayload,
)
from ..models import (
    EventStreamUnionPayload as ___models_EventStreamUnionPayload,
)
from ..models import (
    EventStreamUnknown as ___models_EventStreamUnknown,
)
from ..models import (
    Farewell as ___models_Farewell,
)
from ..models import (
    FarewellDict as ___models_FarewellDict,
)
from ..models import (
    GreetingStruct as ___models_GreetingStruct,
)
from ..models import (
    GreetingStructDict as ___models_GreetingStructDict,
)
from ..models import (
    HeadersAndExplicitPayloadEvent as ___models_HeadersAndExplicitPayloadEvent,
)
from ..models import (
    HeadersAndImplicitPayloadEvent as ___models_HeadersAndImplicitPayloadEvent,
)
from ..models import (
    HeadersEvent as ___models_HeadersEvent,
)
from ..models import (
    MyUnion as ___models_MyUnion,
)
from ..models import (
    MyUnionBlobValue as ___models_MyUnionBlobValue,
)
from ..models import (
    MyUnionBlobValueDict as ___models_MyUnionBlobValueDict,
)
from ..models import (
    MyUnionBooleanValue as ___models_MyUnionBooleanValue,
)
from ..models import (
    MyUnionBooleanValueDict as ___models_MyUnionBooleanValueDict,
)
from ..models import (
    MyUnionDict as ___models_MyUnionDict,
)
from ..models import (
    MyUnionEnumValue as ___models_MyUnionEnumValue,
)
from ..models import (
    MyUnionEnumValueDict as ___models_MyUnionEnumValueDict,
)
from ..models import (
    MyUnionListValue as ___models_MyUnionListValue,
)
from ..models import (
    MyUnionListValueDict as ___models_MyUnionListValueDict,
)
from ..models import (
    MyUnionMapValue as ___models_MyUnionMapValue,
)
from ..models import (
    MyUnionMapValueDict as ___models_MyUnionMapValueDict,
)
from ..models import (
    MyUnionNumberValue as ___models_MyUnionNumberValue,
)
from ..models import (
    MyUnionNumberValueDict as ___models_MyUnionNumberValueDict,
)
from ..models import (
    MyUnionRenamedStructureValue as ___models_MyUnionRenamedStructureValue,
)
from ..models import (
    MyUnionRenamedStructureValueDict as ___models_MyUnionRenamedStructureValueDict,
)
from ..models import (
    MyUnionStringValue as ___models_MyUnionStringValue,
)
from ..models import (
    MyUnionStringValueDict as ___models_MyUnionStringValueDict,
)
from ..models import (
    MyUnionStructureValue as ___models_MyUnionStructureValue,
)
from ..models import (
    MyUnionStructureValueDict as ___models_MyUnionStructureValueDict,
)
from ..models import (
    MyUnionTimestampValue as ___models_MyUnionTimestampValue,
)
from ..models import (
    MyUnionTimestampValueDict as ___models_MyUnionTimestampValueDict,
)
from ..models import (
    MyUnionUnionValue as ___models_MyUnionUnionValue,
)
from ..models import (
    MyUnionUnionValueDict as ___models_MyUnionUnionValueDict,
)
from ..models import (
    MyUnionUnknown as ___models_MyUnionUnknown,
)
from ..models import (
    NestedPayload as ___models_NestedPayload,
)
from ..models import (
    NestedPayloadDict as ___models_NestedPayloadDict,
)
from ..models import (
    NestedUnion as ___models_NestedUnion,
)
from ..models import (
    NestedUnionDict as ___models_NestedUnionDict,
)
from ..models import (
    NestedUnionStringValue as ___models_NestedUnionStringValue,
)
from ..models import (
    NestedUnionStringValueDict as ___models_NestedUnionStringValueDict,
)
from ..models import (
    NestedUnionUnknown as ___models_NestedUnionUnknown,
)
from ..models import (
    PayloadStructure as ___models_PayloadStructure,
)
from ..models import (
    PayloadUnion as ___models_PayloadUnion,
)
from ..models import (
    PayloadUnionUnionMember as ___models_PayloadUnionUnionMember,
)
from ..models import (
    PayloadUnionUnknown as ___models_PayloadUnionUnknown,
)
from ..models import (
    PlayerAction as ___models_PlayerAction,
)
from ..models import (
    PlayerActionDict as ___models_PlayerActionDict,
)
from ..models import (
    PlayerActionQuit as ___models_PlayerActionQuit,
)
from ..models import (
    PlayerActionQuitDict as ___models_PlayerActionQuitDict,
)
from ..models import (
    PlayerActionUnknown as ___models_PlayerActionUnknown,
)
from ..models import (
    RecursiveShapesInputOutputNested1 as ___models_RecursiveShapesInputOutputNested1,
)
from ..models import (
    RecursiveShapesInputOutputNested1Dict as ___models_RecursiveShapesInputOutputNested1Dict,
)
from ..models import (
    RecursiveShapesInputOutputNested2 as ___models_RecursiveShapesInputOutputNested2,
)
from ..models import (
    RecursiveShapesInputOutputNested2Dict as ___models_RecursiveShapesInputOutputNested2Dict,
)
from ..models import (
    RenamedGreeting as ___models_RenamedGreeting,
)
from ..models import (
    RenamedGreetingDict as ___models_RenamedGreetingDict,
)
from ..models import (
    ServiceError,
    Unit,
    UnitDict,
    _SerdeShape,  # pyright: ignore[reportPrivateUsage]
)
from ..models import (
    SimpleUnion as ___models_SimpleUnion,
)
from ..models import (
    SimpleUnionDict as ___models_SimpleUnionDict,
)
from ..models import (
    SimpleUnionInt as ___models_SimpleUnionInt,
)
from ..models import (
    SimpleUnionIntDict as ___models_SimpleUnionIntDict,
)
from ..models import (
    SimpleUnionString as ___models_SimpleUnionString,
)
from ..models import (
    SimpleUnionStringDict as ___models_SimpleUnionStringDict,
)
from ..models import (
    SimpleUnionUnknown as ___models_SimpleUnionUnknown,
)
from ..models import (
    SingletonEvent as ___models_SingletonEvent,
)
from ..models import (
    SingletonEventStream as ___models_SingletonEventStream,
)
from ..models import (
    SingletonEventStreamSingleton as ___models_SingletonEventStreamSingleton,
)
from ..models import (
    SingletonEventStreamUnknown as ___models_SingletonEventStreamUnknown,
)
from ..models import (
    StringPayloadEvent as ___models_StringPayloadEvent,
)
from ..models import (
    StructureListMember as ___models_StructureListMember,
)
from ..models import (
    StructureListMemberDict as ___models_StructureListMemberDict,
)
from ..models import (
    StructurePayloadEvent as ___models_StructurePayloadEvent,
)
from ..models import (
    TopLevel as ___models_TopLevel,
)
from ..models import (
    TopLevelDict as ___models_TopLevelDict,
)
from ..models import (
    UnionPayload as ___models_UnionPayload,
)
from ..models import (
    UnionPayloadDict as ___models_UnionPayloadDict,
)
from ..models import (
    UnionPayloadEvent as ___models_UnionPayloadEvent,
)
from ..models import (
    UnionPayloadGreeting as ___models_UnionPayloadGreeting,
)
from ..models import (
    UnionPayloadGreetingDict as ___models_UnionPayloadGreetingDict,
)
from ..models import (
    UnionPayloadUnknown as ___models_UnionPayloadUnknown,
)
from ..models import (
    UnionWithJsonName as ___models_UnionWithJsonName,
)
from ..models import (
    UnionWithJsonNameBar as ___models_UnionWithJsonNameBar,
)
from ..models import (
    UnionWithJsonNameBarDict as ___models_UnionWithJsonNameBarDict,
)
from ..models import (
    UnionWithJsonNameBaz as ___models_UnionWithJsonNameBaz,
)
from ..models import (
    UnionWithJsonNameBazDict as ___models_UnionWithJsonNameBazDict,
)
from ..models import (
    UnionWithJsonNameDict as ___models_UnionWithJsonNameDict,
)
from ..models import (
    UnionWithJsonNameFoo as ___models_UnionWithJsonNameFoo,
)
from ..models import (
    UnionWithJsonNameFooDict as ___models_UnionWithJsonNameFooDict,
)
from ..models import (
    UnionWithJsonNameUnknown as ___models_UnionWithJsonNameUnknown,
)

@dataclass(kw_only=True)
class AllQueryStringTypesInput(_SerdeShape):
    "Dataclass for AllQueryStringTypesInput structure."

    query_string: str | None = ...
    query_string_list: list[str] | None = ...
    query_string_set: list[str] | None = ...
    query_byte: int | None = ...
    query_short: int | None = ...
    query_integer: int | None = ...
    query_integer_list: list[int] | None = ...
    query_integer_set: list[int] | None = ...
    query_long: int | None = ...
    query_float: float | None = ...
    query_double: float | None = ...
    query_double_list: list[float] | None = ...
    query_boolean: bool | None = ...
    query_boolean_list: list[bool] | None = ...
    query_timestamp: datetime | None = ...
    query_timestamp_list: list[datetime] | None = ...
    query_enum: str | None = ...
    query_enum_list: list[str] | None = ...
    query_integer_enum: int | None = ...
    query_integer_enum_list: list[int] | None = ...
    query_params_map_of_string_list: dict[str, list[str]] | None = ...

class AllQueryStringTypesInputDict(TypedDict, total=False):
    "Dictionary form of `AllQueryStringTypesInput`."

    query_string: str | None
    query_string_list: Sequence[str] | None
    query_string_set: Sequence[str] | None
    query_byte: int | None
    query_short: int | None
    query_integer: int | None
    query_integer_list: Sequence[int] | None
    query_integer_set: Sequence[int] | None
    query_long: int | None
    query_float: float | None
    query_double: float | None
    query_double_list: Sequence[float] | None
    query_boolean: bool | None
    query_boolean_list: Sequence[bool] | None
    query_timestamp: datetime | None
    query_timestamp_list: Sequence[datetime] | None
    query_enum: str | None
    query_enum_list: Sequence[str] | None
    query_integer_enum: int | None
    query_integer_enum_list: Sequence[int] | None
    query_params_map_of_string_list: Mapping[str, Sequence[str]] | None

@dataclass(kw_only=True)
class BlobPayloadEvent(_SerdeShape):
    "Dataclass for BlobPayloadEvent structure."

    payload: bytes | None = ...

@dataclass(kw_only=True)
class ClientOptionalDefaults(_SerdeShape):
    "Dataclass for ClientOptionalDefaults structure."

    member: int | None = ...

class ClientOptionalDefaultsDict(TypedDict, total=False):
    "Dictionary form of `ClientOptionalDefaults`."

    member: int | None

@dataclass(kw_only=True)
class ComplexError(ServiceError, _SerdeShape):
    "This error is thrown when a request is invalid."

    header: str | None = ...
    top_level: str | None = ...
    nested: ___models_ComplexNestedErrorData | None = ...
    response_metadata: ErrorResponseMetadata = ...
    """
    Metadata about the response that produced this error.

    Use this to read the error code or to recover the request identifiers a
    service's support team needs in order to investigate a call. Members of
    the metadata are individually optional.
    """

@dataclass(kw_only=True)
class ComplexNestedErrorData(_SerdeShape):
    "Dataclass for ComplexNestedErrorData structure."

    foo: str | None = ...

@dataclass(kw_only=True)
class ConstantAndVariableQueryStringInput(_SerdeShape):
    "Dataclass for ConstantAndVariableQueryStringInput structure."

    baz: str | None = ...
    maybe_set: str | None = ...

class ConstantAndVariableQueryStringInputDict(TypedDict, total=False):
    "Dictionary form of `ConstantAndVariableQueryStringInput`."

    baz: str | None
    maybe_set: str | None

@dataclass(kw_only=True)
class ConstantQueryStringInput(_SerdeShape):
    "Dataclass for ConstantQueryStringInput structure."

    hello: str | None = ...

class ConstantQueryStringInputDict(TypedDict, total=False):
    "Dictionary form of `ConstantQueryStringInput`."

    hello: Required[str]

@dataclass(kw_only=True)
class ContentTypeParametersInput(_SerdeShape):
    "Dataclass for ContentTypeParametersInput structure."

    value: int | None = ...

class ContentTypeParametersInputDict(TypedDict, total=False):
    "Dictionary form of `ContentTypeParametersInput`."

    value: int | None

@dataclass(kw_only=True)
class ContentTypeParametersOutput(_SerdeShape):
    "Dataclass for ContentTypeParametersOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class DatetimeOffsetsOutput(_SerdeShape):
    "Dataclass for DatetimeOffsetsOutput structure."

    datetime_: datetime | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class Defaults(_SerdeShape):
    "Dataclass for Defaults structure."

    default_string: str | None = ...
    default_boolean: bool | None = ...
    default_list: list[str] | None = ...
    default_document_map: Document | None = ...
    default_document_string: Document | None = ...
    default_document_boolean: Document | None = ...
    default_document_list: Document | None = ...
    default_null_document: Document | None = ...
    default_timestamp: datetime | None = ...
    default_blob: bytes | None = ...
    default_byte: int | None = ...
    default_short: int | None = ...
    default_integer: int | None = ...
    default_long: int | None = ...
    default_float: float | None = ...
    default_double: float | None = ...
    default_map: dict[str, str] | None = ...
    default_enum: str | None = ...
    default_int_enum: int | None = ...
    empty_string: str | None = ...
    false_boolean: bool | None = ...
    empty_blob: bytes | None = ...
    zero_byte: int | None = ...
    zero_short: int | None = ...
    zero_integer: int | None = ...
    zero_long: int | None = ...
    zero_float: float | None = ...
    zero_double: float | None = ...

class DefaultsDict(TypedDict, total=False):
    "Dictionary form of `Defaults`."

    default_string: str | None
    default_boolean: bool | None
    default_list: Sequence[str] | None
    default_document_map: Document | None
    default_document_string: Document | None
    default_document_boolean: Document | None
    default_document_list: Document | None
    default_null_document: Document | None
    default_timestamp: datetime | None
    default_blob: bytes | None
    default_byte: int | None
    default_short: int | None
    default_integer: int | None
    default_long: int | None
    default_float: float | None
    default_double: float | None
    default_map: Mapping[str, str] | None
    default_enum: str | None
    default_int_enum: int | None
    empty_string: str | None
    false_boolean: bool | None
    empty_blob: bytes | None
    zero_byte: int | None
    zero_short: int | None
    zero_integer: int | None
    zero_long: int | None
    zero_float: float | None
    zero_double: float | None

@dataclass(kw_only=True)
class Dialog(_SerdeShape):
    "Dataclass for Dialog structure."

    language: str | None = ...
    greeting: str | None = ...
    farewell: ___models_Farewell | None = ...

class DialogDict(TypedDict, total=False):
    "Dictionary form of `Dialog`."

    language: str | None
    greeting: str | None
    farewell: ___models_Farewell | ___models_FarewellDict | None

@dataclass(kw_only=True)
class DuplexStreamInput(_SerdeShape):
    "Dataclass for DuplexStreamInput structure."

class DuplexStreamInputDict(TypedDict, total=False):
    "Dictionary form of `DuplexStreamInput`."

@dataclass(kw_only=True)
class DuplexStreamOutput(_SerdeShape):
    "Dataclass for DuplexStreamOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class DuplexStreamWithDistinctStreamsInput(_SerdeShape):
    "Dataclass for DuplexStreamWithDistinctStreamsInput structure."

class DuplexStreamWithDistinctStreamsInputDict(TypedDict, total=False):
    "Dictionary form of `DuplexStreamWithDistinctStreamsInput`."

@dataclass(kw_only=True)
class DuplexStreamWithDistinctStreamsOutput(_SerdeShape):
    "Dataclass for DuplexStreamWithDistinctStreamsOutput structure."

    stream: ___models_SingletonEventStream | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class DuplexStreamWithInitialMessagesInput(_SerdeShape):
    "Dataclass for DuplexStreamWithInitialMessagesInput structure."

    initial_request_member: str | None = ...

class DuplexStreamWithInitialMessagesInputDict(TypedDict, total=False):
    "Dictionary form of `DuplexStreamWithInitialMessagesInput`."

    initial_request_member: Required[str]

@dataclass(kw_only=True)
class DuplexStreamWithInitialMessagesOutput(_SerdeShape):
    "Dataclass for DuplexStreamWithInitialMessagesOutput structure."

    initial_response_member: str
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class EmptyInputAndEmptyOutputInput(_SerdeShape):
    "Dataclass for EmptyInputAndEmptyOutputInput structure."

class EmptyInputAndEmptyOutputInputDict(TypedDict, total=False):
    "Dictionary form of `EmptyInputAndEmptyOutputInput`."

@dataclass(kw_only=True)
class EmptyInputAndEmptyOutputOutput(_SerdeShape):
    "Dataclass for EmptyInputAndEmptyOutputOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ErrorEvent(ServiceError, _SerdeShape):
    "Dataclass for ErrorEvent structure."

    response_metadata: ErrorResponseMetadata = ...
    """
    Metadata about the response that produced this error.

    Use this to read the error code or to recover the request identifiers a
    service's support team needs in order to investigate a call. Members of
    the metadata are individually optional.
    """

@dataclass
class EventStreamHeaders(_SerdeShape):
    value: ___models_HeadersEvent

@dataclass
class EventStreamBlobPayload(_SerdeShape):
    value: ___models_BlobPayloadEvent

@dataclass
class EventStreamStringPayload(_SerdeShape):
    value: ___models_StringPayloadEvent

@dataclass
class EventStreamStructurePayload(_SerdeShape):
    value: ___models_StructurePayloadEvent

@dataclass
class EventStreamUnionPayload(_SerdeShape):
    value: ___models_UnionPayloadEvent

@dataclass
class EventStreamHeadersAndExplicitPayload(_SerdeShape):
    value: ___models_HeadersAndExplicitPayloadEvent

@dataclass
class EventStreamHeadersAndImplicitPayload(_SerdeShape):
    value: ___models_HeadersAndImplicitPayloadEvent

@dataclass
class EventStreamError(_SerdeShape):
    value: ___models_ErrorEvent

@dataclass
class EventStreamUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

EventStream = (
    ___models_EventStreamHeaders
    | ___models_EventStreamBlobPayload
    | ___models_EventStreamStringPayload
    | ___models_EventStreamStructurePayload
    | ___models_EventStreamUnionPayload
    | ___models_EventStreamHeadersAndExplicitPayload
    | ___models_EventStreamHeadersAndImplicitPayload
    | ___models_EventStreamError
    | ___models_EventStreamUnknown
)

class _EventStreamDeserializer:
    def deserialize(self, deserializer: ShapeDeserializer) -> ___models_EventStream: ...

@dataclass(kw_only=True)
class Farewell(_SerdeShape):
    "Dataclass for Farewell structure."

    phrase: str | None = ...

class FarewellDict(TypedDict, total=False):
    "Dictionary form of `Farewell`."

    phrase: str | None

@dataclass(kw_only=True)
class FooError(ServiceError, _SerdeShape):
    """
    This error has test cases that test some of the dark corners of Amazon
    service
    framework history. It should only be implemented by clients.
    """

    response_metadata: ErrorResponseMetadata = ...
    """
    Metadata about the response that produced this error.

    Use this to read the error code or to recover the request identifiers a
    service's support team needs in order to investigate a call. Members of
    the metadata are individually optional.
    """

@dataclass(kw_only=True)
class FractionalSecondsOutput(_SerdeShape):
    "Dataclass for FractionalSecondsOutput structure."

    datetime_: datetime | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class GreetingWithErrorsOutput(_SerdeShape):
    "Dataclass for GreetingWithErrorsOutput structure."

    greeting: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HeadersAndExplicitPayloadEvent(_SerdeShape):
    "Dataclass for HeadersAndExplicitPayloadEvent structure."

    header: str | None = ...
    payload: ___models_PayloadStructure | None = ...

@dataclass(kw_only=True)
class HeadersAndImplicitPayloadEvent(_SerdeShape):
    "Dataclass for HeadersAndImplicitPayloadEvent structure."

    header: str | None = ...
    payload: str | None = ...

@dataclass(kw_only=True)
class HeadersEvent(_SerdeShape):
    "Dataclass for HeadersEvent structure."

    boolean_header: bool | None = ...
    byte_header: int | None = ...
    short_header: int | None = ...
    int_header: int | None = ...
    long_header: int | None = ...
    blob_header: bytes | None = ...
    string_header: str | None = ...
    timestamp_header: datetime | None = ...

@dataclass(kw_only=True)
class HttpEmptyPrefixHeadersInput(_SerdeShape):
    "Dataclass for HttpEmptyPrefixHeadersInput structure."

    prefix_headers: dict[str, str] | None = ...
    specific_header: str | None = ...

class HttpEmptyPrefixHeadersInputDict(TypedDict, total=False):
    "Dictionary form of `HttpEmptyPrefixHeadersInput`."

    prefix_headers: Mapping[str, str] | None
    specific_header: str | None

@dataclass(kw_only=True)
class HttpEmptyPrefixHeadersOutput(_SerdeShape):
    "Dataclass for HttpEmptyPrefixHeadersOutput structure."

    prefix_headers: dict[str, str] | None = ...
    specific_header: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpPrefixHeadersInResponseInput(_SerdeShape):
    "Dataclass for HttpPrefixHeadersInResponseInput structure."

class HttpPrefixHeadersInResponseInputDict(TypedDict, total=False):
    "Dictionary form of `HttpPrefixHeadersInResponseInput`."

@dataclass(kw_only=True)
class HttpPrefixHeadersInResponseOutput(_SerdeShape):
    "Dataclass for HttpPrefixHeadersInResponseOutput structure."

    prefix_headers: dict[str, str] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpPrefixHeadersInput(_SerdeShape):
    "Dataclass for HttpPrefixHeadersInput structure."

    foo: str | None = ...
    foo_map: dict[str, str] | None = ...

class HttpPrefixHeadersInputDict(TypedDict, total=False):
    "Dictionary form of `HttpPrefixHeadersInput`."

    foo: str | None
    foo_map: Mapping[str, str] | None

@dataclass(kw_only=True)
class HttpPrefixHeadersOutput(_SerdeShape):
    "Dataclass for HttpPrefixHeadersOutput structure."

    foo: str | None = ...
    foo_map: dict[str, str] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpRequestWithFloatLabelsInput(_SerdeShape):
    "Dataclass for HttpRequestWithFloatLabelsInput structure."

    float_: float | None = ...
    double: float | None = ...

class HttpRequestWithFloatLabelsInputDict(TypedDict, total=False):
    "Dictionary form of `HttpRequestWithFloatLabelsInput`."

    float_: Required[float]
    double: Required[float]

@dataclass(kw_only=True)
class HttpRequestWithGreedyLabelInPathInput(_SerdeShape):
    "Dataclass for HttpRequestWithGreedyLabelInPathInput structure."

    foo: str | None = ...
    baz: str | None = ...

class HttpRequestWithGreedyLabelInPathInputDict(TypedDict, total=False):
    "Dictionary form of `HttpRequestWithGreedyLabelInPathInput`."

    foo: Required[str]
    baz: Required[str]

@dataclass(kw_only=True)
class HttpRequestWithLabelsAndTimestampFormatInput(_SerdeShape):
    "Dataclass for HttpRequestWithLabelsAndTimestampFormatInput structure."

    member_epoch_seconds: datetime | None = ...
    member_http_date: datetime | None = ...
    member_date_time: datetime | None = ...
    default_format: datetime | None = ...
    target_epoch_seconds: datetime | None = ...
    target_http_date: datetime | None = ...
    target_date_time: datetime | None = ...

class HttpRequestWithLabelsAndTimestampFormatInputDict(TypedDict, total=False):
    "Dictionary form of `HttpRequestWithLabelsAndTimestampFormatInput`."

    member_epoch_seconds: Required[datetime]
    member_http_date: Required[datetime]
    member_date_time: Required[datetime]
    default_format: Required[datetime]
    target_epoch_seconds: Required[datetime]
    target_http_date: Required[datetime]
    target_date_time: Required[datetime]

@dataclass(kw_only=True)
class HttpRequestWithLabelsInput(_SerdeShape):
    "Dataclass for HttpRequestWithLabelsInput structure."

    string: str | None = ...
    short: int | None = ...
    integer: int | None = ...
    long: int | None = ...
    float_: float | None = ...
    double: float | None = ...
    boolean: bool | None = ...
    "Serialized in the path as true or false."
    timestamp: datetime | None = ...
    """
    Note that this member has no format, so it's serialized as an RFC 3399
    date-time.
    """

class HttpRequestWithLabelsInputDict(TypedDict, total=False):
    "Dictionary form of `HttpRequestWithLabelsInput`."

    string: Required[str]
    short: Required[int]
    integer: Required[int]
    long: Required[int]
    float_: Required[float]
    double: Required[float]
    boolean: Required[bool]
    "Serialized in the path as true or false."
    timestamp: Required[datetime]
    """
    Note that this member has no format, so it's serialized as an RFC 3399
    date-time.
    """

@dataclass(kw_only=True)
class HttpRequestWithRegexLiteralInput(_SerdeShape):
    "Dataclass for HttpRequestWithRegexLiteralInput structure."

    str_: str | None = ...

class HttpRequestWithRegexLiteralInputDict(TypedDict, total=False):
    "Dictionary form of `HttpRequestWithRegexLiteralInput`."

    str_: Required[str]

@dataclass(kw_only=True)
class HttpResponseCodeOutput(_SerdeShape):
    "Dataclass for HttpResponseCodeOutput structure."

    status: int | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class IgnoreQueryParamsInResponseOutput(_SerdeShape):
    "Dataclass for IgnoreQueryParamsInResponseOutput structure."

    baz: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class InputStreamInput(_SerdeShape):
    "Dataclass for InputStreamInput structure."

class InputStreamInputDict(TypedDict, total=False):
    "Dictionary form of `InputStreamInput`."

@dataclass(kw_only=True)
class InputStreamWithInitialRequestInput(_SerdeShape):
    "Dataclass for InputStreamWithInitialRequestInput structure."

    initial_request_member: str | None = ...

class InputStreamWithInitialRequestInputDict(TypedDict, total=False):
    "Dictionary form of `InputStreamWithInitialRequestInput`."

    initial_request_member: Required[str]

@dataclass(kw_only=True)
class InvalidGreeting(ServiceError, _SerdeShape):
    "This error is thrown when an invalid greeting value is provided."

    response_metadata: ErrorResponseMetadata = ...
    """
    Metadata about the response that produced this error.

    Use this to read the error code or to recover the request identifiers a
    service's support team needs in order to investigate a call. Members of
    the metadata are individually optional.
    """

@dataclass(kw_only=True)
class MalformedAcceptWithGenericStringOutput(_SerdeShape):
    "Dataclass for MalformedAcceptWithGenericStringOutput structure."

    payload: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedAcceptWithPayloadOutput(_SerdeShape):
    "Dataclass for MalformedAcceptWithPayloadOutput structure."

    payload: bytes | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedBlobInput(_SerdeShape):
    "Dataclass for MalformedBlobInput structure."

    blob: bytes | None = ...

class MalformedBlobInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedBlobInput`."

    blob: bytes | None

@dataclass(kw_only=True)
class MalformedBooleanInput(_SerdeShape):
    "Dataclass for MalformedBooleanInput structure."

    boolean_in_body: bool | None = ...
    boolean_in_path: bool | None = ...
    boolean_in_query: bool | None = ...
    boolean_in_header: bool | None = ...

class MalformedBooleanInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedBooleanInput`."

    boolean_in_body: bool | None
    boolean_in_path: Required[bool]
    boolean_in_query: bool | None
    boolean_in_header: bool | None

@dataclass(kw_only=True)
class MalformedByteInput(_SerdeShape):
    "Dataclass for MalformedByteInput structure."

    byte_in_body: int | None = ...
    byte_in_path: int | None = ...
    byte_in_query: int | None = ...
    byte_in_header: int | None = ...

class MalformedByteInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedByteInput`."

    byte_in_body: int | None
    byte_in_path: Required[int]
    byte_in_query: int | None
    byte_in_header: int | None

@dataclass(kw_only=True)
class MalformedContentTypeWithGenericStringInput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithGenericStringInput structure."

    payload: str | None = ...

class MalformedContentTypeWithGenericStringInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedContentTypeWithGenericStringInput`."

    payload: str | None

@dataclass(kw_only=True)
class MalformedContentTypeWithPayloadInput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithPayloadInput structure."

    payload: bytes | None = ...

class MalformedContentTypeWithPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedContentTypeWithPayloadInput`."

    payload: bytes | None

@dataclass(kw_only=True)
class MalformedContentTypeWithoutBodyEmptyInputInput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithoutBodyEmptyInputInput structure."

    header: str | None = ...

class MalformedContentTypeWithoutBodyEmptyInputInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedContentTypeWithoutBodyEmptyInputInput`."

    header: str | None

@dataclass(kw_only=True)
class MalformedDoubleInput(_SerdeShape):
    "Dataclass for MalformedDoubleInput structure."

    double_in_body: float | None = ...
    double_in_path: float | None = ...
    double_in_query: float | None = ...
    double_in_header: float | None = ...

class MalformedDoubleInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedDoubleInput`."

    double_in_body: float | None
    double_in_path: Required[float]
    double_in_query: float | None
    double_in_header: float | None

@dataclass(kw_only=True)
class MalformedFloatInput(_SerdeShape):
    "Dataclass for MalformedFloatInput structure."

    float_in_body: float | None = ...
    float_in_path: float | None = ...
    float_in_query: float | None = ...
    float_in_header: float | None = ...

class MalformedFloatInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedFloatInput`."

    float_in_body: float | None
    float_in_path: Required[float]
    float_in_query: float | None
    float_in_header: float | None

@dataclass(kw_only=True)
class MalformedIntegerInput(_SerdeShape):
    "Dataclass for MalformedIntegerInput structure."

    integer_in_body: int | None = ...
    integer_in_path: int | None = ...
    integer_in_query: int | None = ...
    integer_in_header: int | None = ...

class MalformedIntegerInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedIntegerInput`."

    integer_in_body: int | None
    integer_in_path: Required[int]
    integer_in_query: int | None
    integer_in_header: int | None

@dataclass(kw_only=True)
class MalformedListInput(_SerdeShape):
    "Dataclass for MalformedListInput structure."

    body_list: list[str] | None = ...

class MalformedListInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedListInput`."

    body_list: Sequence[str] | None

@dataclass(kw_only=True)
class MalformedLongInput(_SerdeShape):
    "Dataclass for MalformedLongInput structure."

    long_in_body: int | None = ...
    long_in_path: int | None = ...
    long_in_query: int | None = ...
    long_in_header: int | None = ...

class MalformedLongInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedLongInput`."

    long_in_body: int | None
    long_in_path: Required[int]
    long_in_query: int | None
    long_in_header: int | None

@dataclass(kw_only=True)
class MalformedMapInput(_SerdeShape):
    "Dataclass for MalformedMapInput structure."

    body_map: dict[str, str] | None = ...

class MalformedMapInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedMapInput`."

    body_map: Mapping[str, str] | None

@dataclass(kw_only=True)
class MalformedRequestBodyInput(_SerdeShape):
    "Dataclass for MalformedRequestBodyInput structure."

    int_: int | None = ...
    float_: float | None = ...

class MalformedRequestBodyInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedRequestBodyInput`."

    int_: int | None
    float_: float | None

@dataclass(kw_only=True)
class MalformedShortInput(_SerdeShape):
    "Dataclass for MalformedShortInput structure."

    short_in_body: int | None = ...
    short_in_path: int | None = ...
    short_in_query: int | None = ...
    short_in_header: int | None = ...

class MalformedShortInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedShortInput`."

    short_in_body: int | None
    short_in_path: Required[int]
    short_in_query: int | None
    short_in_header: int | None

@dataclass(kw_only=True)
class MalformedStringInput(_SerdeShape):
    "Dataclass for MalformedStringInput structure."

    blob: str | None = ...

class MalformedStringInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedStringInput`."

    blob: str | None

@dataclass(kw_only=True)
class MalformedTimestampBodyDateTimeInput(_SerdeShape):
    "Dataclass for MalformedTimestampBodyDateTimeInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampBodyDateTimeInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampBodyDateTimeInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampBodyDefaultInput(_SerdeShape):
    "Dataclass for MalformedTimestampBodyDefaultInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampBodyDefaultInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampBodyDefaultInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampBodyHttpDateInput(_SerdeShape):
    "Dataclass for MalformedTimestampBodyHttpDateInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampBodyHttpDateInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampBodyHttpDateInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampHeaderDateTimeInput(_SerdeShape):
    "Dataclass for MalformedTimestampHeaderDateTimeInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampHeaderDateTimeInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampHeaderDateTimeInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampHeaderDefaultInput(_SerdeShape):
    "Dataclass for MalformedTimestampHeaderDefaultInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampHeaderDefaultInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampHeaderDefaultInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampHeaderEpochInput(_SerdeShape):
    "Dataclass for MalformedTimestampHeaderEpochInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampHeaderEpochInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampHeaderEpochInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampPathDefaultInput(_SerdeShape):
    "Dataclass for MalformedTimestampPathDefaultInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampPathDefaultInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampPathDefaultInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampPathEpochInput(_SerdeShape):
    "Dataclass for MalformedTimestampPathEpochInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampPathEpochInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampPathEpochInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampPathHttpDateInput(_SerdeShape):
    "Dataclass for MalformedTimestampPathHttpDateInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampPathHttpDateInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampPathHttpDateInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampQueryDefaultInput(_SerdeShape):
    "Dataclass for MalformedTimestampQueryDefaultInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampQueryDefaultInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampQueryDefaultInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampQueryEpochInput(_SerdeShape):
    "Dataclass for MalformedTimestampQueryEpochInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampQueryEpochInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampQueryEpochInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedTimestampQueryHttpDateInput(_SerdeShape):
    "Dataclass for MalformedTimestampQueryHttpDateInput structure."

    timestamp: datetime | None = ...

class MalformedTimestampQueryHttpDateInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedTimestampQueryHttpDateInput`."

    timestamp: Required[datetime]

@dataclass(kw_only=True)
class MalformedUnionInput(_SerdeShape):
    "Dataclass for MalformedUnionInput structure."

    union: ___models_SimpleUnion | None = ...

class MalformedUnionInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedUnionInput`."

    union: ___models_SimpleUnion | ___models_SimpleUnionDict | None

@dataclass(kw_only=True)
class MediaTypeHeaderInput(_SerdeShape):
    "Dataclass for MediaTypeHeaderInput structure."

    json: str | None = ...

class MediaTypeHeaderInputDict(TypedDict, total=False):
    "Dictionary form of `MediaTypeHeaderInput`."

    json: str | None

@dataclass(kw_only=True)
class MediaTypeHeaderOutput(_SerdeShape):
    "Dataclass for MediaTypeHeaderOutput structure."

    json: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass
class MyUnionStringValue(_SerdeShape):
    value: str

@dataclass
class MyUnionBooleanValue(_SerdeShape):
    value: bool

@dataclass
class MyUnionNumberValue(_SerdeShape):
    value: int

@dataclass
class MyUnionBlobValue(_SerdeShape):
    value: bytes

@dataclass
class MyUnionTimestampValue(_SerdeShape):
    value: datetime

@dataclass
class MyUnionEnumValue(_SerdeShape):
    value: str

@dataclass
class MyUnionListValue(_SerdeShape):
    value: list[str]

@dataclass
class MyUnionMapValue(_SerdeShape):
    value: dict[str, str]

@dataclass
class MyUnionStructureValue(_SerdeShape):
    value: ___models_GreetingStruct

@dataclass
class MyUnionRenamedStructureValue(_SerdeShape):
    value: ___models_RenamedGreeting

@dataclass
class MyUnionUnionValue(_SerdeShape):
    value: ___models_NestedUnion

@dataclass
class MyUnionUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

MyUnion = (
    ___models_MyUnionStringValue
    | ___models_MyUnionBooleanValue
    | ___models_MyUnionNumberValue
    | ___models_MyUnionBlobValue
    | ___models_MyUnionTimestampValue
    | ___models_MyUnionEnumValue
    | ___models_MyUnionListValue
    | ___models_MyUnionMapValue
    | ___models_MyUnionStructureValue
    | ___models_MyUnionRenamedStructureValue
    | ___models_MyUnionUnionValue
    | ___models_MyUnionUnknown
)
"A union with a representative set of types for members."

class _MyUnionDeserializer:
    def deserialize(self, deserializer: ShapeDeserializer) -> ___models_MyUnion: ...

class MyUnionStringValueDict(TypedDict):
    string_value: str

class MyUnionBooleanValueDict(TypedDict):
    boolean_value: bool

class MyUnionNumberValueDict(TypedDict):
    number_value: int

class MyUnionBlobValueDict(TypedDict):
    blob_value: bytes

class MyUnionTimestampValueDict(TypedDict):
    timestamp_value: datetime

class MyUnionEnumValueDict(TypedDict):
    enum_value: str

class MyUnionListValueDict(TypedDict):
    list_value: Sequence[str]

class MyUnionMapValueDict(TypedDict):
    map_value: Mapping[str, str]

class MyUnionStructureValueDict(TypedDict):
    structure_value: ___models_GreetingStruct | ___models_GreetingStructDict

class MyUnionRenamedStructureValueDict(TypedDict):
    renamed_structure_value: ___models_RenamedGreeting | ___models_RenamedGreetingDict

class MyUnionUnionValueDict(TypedDict):
    union_value: ___models_NestedUnion | ___models_NestedUnionDict

MyUnionDict = (
    ___models_MyUnionStringValueDict
    | ___models_MyUnionBooleanValueDict
    | ___models_MyUnionNumberValueDict
    | ___models_MyUnionBlobValueDict
    | ___models_MyUnionTimestampValueDict
    | ___models_MyUnionEnumValueDict
    | ___models_MyUnionListValueDict
    | ___models_MyUnionMapValueDict
    | ___models_MyUnionStructureValueDict
    | ___models_MyUnionRenamedStructureValueDict
    | ___models_MyUnionUnionValueDict
)
"Dictionary form of `MyUnion`, setting exactly one variant."

@dataclass(kw_only=True)
class NestedPayload(_SerdeShape):
    "Dataclass for NestedPayload structure."

    greeting: str | None = ...
    name: str | None = ...

class NestedPayloadDict(TypedDict, total=False):
    "Dictionary form of `NestedPayload`."

    greeting: str | None
    name: str | None

@dataclass
class NestedUnionStringValue(_SerdeShape):
    value: str

@dataclass
class NestedUnionUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

NestedUnion = ___models_NestedUnionStringValue | ___models_NestedUnionUnknown
"A union used to test unions nested inside unions."

class _NestedUnionDeserializer:
    def deserialize(self, deserializer: ShapeDeserializer) -> ___models_NestedUnion: ...

class NestedUnionStringValueDict(TypedDict):
    string_value: str

NestedUnionDict = ___models_NestedUnionStringValueDict
"Dictionary form of `NestedUnion`, setting exactly one variant."

@dataclass(kw_only=True)
class NoInputAndOutputOutput(_SerdeShape):
    "Dataclass for NoInputAndOutputOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OmitsNullSerializesEmptyStringInput(_SerdeShape):
    "Dataclass for OmitsNullSerializesEmptyStringInput structure."

    null_value: str | None = ...
    empty_string: str | None = ...

class OmitsNullSerializesEmptyStringInputDict(TypedDict, total=False):
    "Dictionary form of `OmitsNullSerializesEmptyStringInput`."

    null_value: str | None
    empty_string: str | None

@dataclass(kw_only=True)
class OmitsSerializingEmptyListsInput(_SerdeShape):
    "Dataclass for OmitsSerializingEmptyListsInput structure."

    query_string_list: list[str] | None = ...
    query_integer_list: list[int] | None = ...
    query_double_list: list[float] | None = ...
    query_boolean_list: list[bool] | None = ...
    query_timestamp_list: list[datetime] | None = ...
    query_enum_list: list[str] | None = ...
    query_integer_enum_list: list[int] | None = ...

class OmitsSerializingEmptyListsInputDict(TypedDict, total=False):
    "Dictionary form of `OmitsSerializingEmptyListsInput`."

    query_string_list: Sequence[str] | None
    query_integer_list: Sequence[int] | None
    query_double_list: Sequence[float] | None
    query_boolean_list: Sequence[bool] | None
    query_timestamp_list: Sequence[datetime] | None
    query_enum_list: Sequence[str] | None
    query_integer_enum_list: Sequence[int] | None

@dataclass(kw_only=True)
class OperationWithDefaultsInput(_SerdeShape):
    "Dataclass for OperationWithDefaultsInput structure."

    defaults: ___models_Defaults | None = ...
    client_optional_defaults: ___models_ClientOptionalDefaults | None = ...
    top_level_default: str | None = ...
    other_top_level_default: int | None = ...

class OperationWithDefaultsInputDict(TypedDict, total=False):
    "Dictionary form of `OperationWithDefaultsInput`."

    defaults: ___models_Defaults | ___models_DefaultsDict | None
    client_optional_defaults: (
        ___models_ClientOptionalDefaults | ___models_ClientOptionalDefaultsDict | None
    )
    top_level_default: str | None
    other_top_level_default: int | None

@dataclass(kw_only=True)
class OperationWithDefaultsOutput(_SerdeShape):
    "Dataclass for OperationWithDefaultsOutput structure."

    default_string: str | None = ...
    default_boolean: bool | None = ...
    default_list: list[str] | None = ...
    default_document_map: Document | None = ...
    default_document_string: Document | None = ...
    default_document_boolean: Document | None = ...
    default_document_list: Document | None = ...
    default_null_document: Document | None = ...
    default_timestamp: datetime | None = ...
    default_blob: bytes | None = ...
    default_byte: int | None = ...
    default_short: int | None = ...
    default_integer: int | None = ...
    default_long: int | None = ...
    default_float: float | None = ...
    default_double: float | None = ...
    default_map: dict[str, str] | None = ...
    default_enum: str | None = ...
    default_int_enum: int | None = ...
    empty_string: str | None = ...
    false_boolean: bool | None = ...
    empty_blob: bytes | None = ...
    zero_byte: int | None = ...
    zero_short: int | None = ...
    zero_integer: int | None = ...
    zero_long: int | None = ...
    zero_float: float | None = ...
    zero_double: float | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OperationWithNestedStructureInput(_SerdeShape):
    "Dataclass for OperationWithNestedStructureInput structure."

    top_level: ___models_TopLevel | None = ...

class OperationWithNestedStructureInputDict(TypedDict, total=False):
    "Dictionary form of `OperationWithNestedStructureInput`."

    top_level: Required[___models_TopLevel | ___models_TopLevelDict]

@dataclass(kw_only=True)
class OperationWithNestedStructureOutput(_SerdeShape):
    "Dataclass for OperationWithNestedStructureOutput structure."

    dialog: ___models_Dialog
    dialog_list: list[___models_Dialog] | None = ...
    dialog_map: dict[str, ___models_Dialog] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OutputStreamOutput(_SerdeShape):
    "Dataclass for OutputStreamOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OutputStreamWithInitialResponseOutput(_SerdeShape):
    "Dataclass for OutputStreamWithInitialResponseOutput structure."

    initial_response_member: str
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class PayloadConfig(_SerdeShape):
    "Dataclass for PayloadConfig structure."

    data: int | None = ...

class PayloadConfigDict(TypedDict, total=False):
    "Dictionary form of `PayloadConfig`."

    data: int | None

@dataclass(kw_only=True)
class PayloadStructure(_SerdeShape):
    "Dataclass for PayloadStructure structure."

    structure_member: str | None = ...

@dataclass
class PayloadUnionUnionMember(_SerdeShape):
    value: str

@dataclass
class PayloadUnionUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

PayloadUnion = ___models_PayloadUnionUnionMember | ___models_PayloadUnionUnknown

class _PayloadUnionDeserializer:
    def deserialize(
        self, deserializer: ShapeDeserializer
    ) -> ___models_PayloadUnion: ...

@dataclass
class PlayerActionQuit(_SerdeShape):
    "Quit the game."

    value: Unit

@dataclass
class PlayerActionUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

PlayerAction = ___models_PlayerActionQuit | ___models_PlayerActionUnknown

class _PlayerActionDeserializer:
    def deserialize(
        self, deserializer: ShapeDeserializer
    ) -> ___models_PlayerAction: ...

class PlayerActionQuitDict(TypedDict):
    quit: Unit | UnitDict
    "Quit the game."

PlayerActionDict = ___models_PlayerActionQuitDict
"Dictionary form of `PlayerAction`, setting exactly one variant."

@dataclass(kw_only=True)
class PostPlayerActionInput(_SerdeShape):
    "Dataclass for PostPlayerActionInput structure."

    action: ___models_PlayerAction | None = ...

class PostPlayerActionInputDict(TypedDict, total=False):
    "Dictionary form of `PostPlayerActionInput`."

    action: ___models_PlayerAction | ___models_PlayerActionDict | None

@dataclass(kw_only=True)
class PostPlayerActionOutput(_SerdeShape):
    "Dataclass for PostPlayerActionOutput structure."

    action: ___models_PlayerAction
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class PostUnionWithJsonNameInput(_SerdeShape):
    "Dataclass for PostUnionWithJsonNameInput structure."

    value: ___models_UnionWithJsonName | None = ...

class PostUnionWithJsonNameInputDict(TypedDict, total=False):
    "Dictionary form of `PostUnionWithJsonNameInput`."

    value: ___models_UnionWithJsonName | ___models_UnionWithJsonNameDict | None

@dataclass(kw_only=True)
class PostUnionWithJsonNameOutput(_SerdeShape):
    "Dataclass for PostUnionWithJsonNameOutput structure."

    value: ___models_UnionWithJsonName
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class PutWithContentEncodingInput(_SerdeShape):
    "Dataclass for PutWithContentEncodingInput structure."

    encoding: str | None = ...
    data: str | None = ...

class PutWithContentEncodingInputDict(TypedDict, total=False):
    "Dictionary form of `PutWithContentEncodingInput`."

    encoding: str | None
    data: str | None

@dataclass(kw_only=True)
class QueryIdempotencyTokenAutoFillInput(_SerdeShape):
    "Dataclass for QueryIdempotencyTokenAutoFillInput structure."

    token: str | None = ...
    "This field is autopopulated if not provided."

class QueryIdempotencyTokenAutoFillInputDict(TypedDict, total=False):
    "Dictionary form of `QueryIdempotencyTokenAutoFillInput`."

    token: str | None
    "This field is autopopulated if not provided."

@dataclass(kw_only=True)
class QueryParamsAsStringListMapInput(_SerdeShape):
    "Dataclass for QueryParamsAsStringListMapInput structure."

    qux: str | None = ...
    foo: dict[str, list[str]] | None = ...

class QueryParamsAsStringListMapInputDict(TypedDict, total=False):
    "Dictionary form of `QueryParamsAsStringListMapInput`."

    qux: str | None
    foo: Mapping[str, Sequence[str]] | None

@dataclass(kw_only=True)
class QueryPrecedenceInput(_SerdeShape):
    "Dataclass for QueryPrecedenceInput structure."

    foo: str | None = ...
    baz: dict[str, str] | None = ...

class QueryPrecedenceInputDict(TypedDict, total=False):
    "Dictionary form of `QueryPrecedenceInput`."

    foo: str | None
    baz: Mapping[str, str] | None

@dataclass(kw_only=True)
class RecursiveShapesInputOutputNested1(_SerdeShape):
    "Dataclass for RecursiveShapesInputOutputNested1 structure."

    foo: str | None = ...
    nested: ___models_RecursiveShapesInputOutputNested2 | None = ...

class RecursiveShapesInputOutputNested1Dict(TypedDict, total=False):
    "Dictionary form of `RecursiveShapesInputOutputNested1`."

    foo: str | None
    nested: (
        ___models_RecursiveShapesInputOutputNested2
        | ___models_RecursiveShapesInputOutputNested2Dict
        | None
    )

@dataclass(kw_only=True)
class RecursiveShapesInputOutputNested2(_SerdeShape):
    "Dataclass for RecursiveShapesInputOutputNested2 structure."

    bar: str | None = ...
    recursive_member: ___models_RecursiveShapesInputOutputNested1 | None = ...

class RecursiveShapesInputOutputNested2Dict(TypedDict, total=False):
    "Dictionary form of `RecursiveShapesInputOutputNested2`."

    bar: str | None
    recursive_member: (
        ___models_RecursiveShapesInputOutputNested1
        | ___models_RecursiveShapesInputOutputNested1Dict
        | None
    )

@dataclass(kw_only=True)
class ResponseCodeRequiredOutput(_SerdeShape):
    "Dataclass for ResponseCodeRequiredOutput structure."

    response_code: int
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ServiceUnavailableError(ServiceError, _SerdeShape):
    "Dataclass for ServiceUnavailableError structure."

    response_metadata: ErrorResponseMetadata = ...
    """
    Metadata about the response that produced this error.

    Use this to read the error code or to recover the request identifiers a
    service's support team needs in order to investigate a call. Members of
    the metadata are individually optional.
    """

@dataclass
class SimpleUnionInt(_SerdeShape):
    value: int

@dataclass
class SimpleUnionString(_SerdeShape):
    value: str

@dataclass
class SimpleUnionUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

SimpleUnion = (
    ___models_SimpleUnionInt
    | ___models_SimpleUnionString
    | ___models_SimpleUnionUnknown
)

class _SimpleUnionDeserializer:
    def deserialize(self, deserializer: ShapeDeserializer) -> ___models_SimpleUnion: ...

class SimpleUnionIntDict(TypedDict):
    int_: int

class SimpleUnionStringDict(TypedDict):
    string: str

SimpleUnionDict = ___models_SimpleUnionIntDict | ___models_SimpleUnionStringDict
"Dictionary form of `SimpleUnion`, setting exactly one variant."

@dataclass(kw_only=True)
class SingletonEvent(_SerdeShape):
    "Dataclass for SingletonEvent structure."

    value: str | None = ...

@dataclass
class SingletonEventStreamSingleton(_SerdeShape):
    value: ___models_SingletonEvent

@dataclass
class SingletonEventStreamUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

SingletonEventStream = (
    ___models_SingletonEventStreamSingleton | ___models_SingletonEventStreamUnknown
)

class _SingletonEventStreamDeserializer:
    def deserialize(
        self, deserializer: ShapeDeserializer
    ) -> ___models_SingletonEventStream: ...

@dataclass(kw_only=True)
class StreamingTraitsRequireLengthInput(_SerdeShape):
    "Dataclass for StreamingTraitsRequireLengthInput structure."

    foo: str | None = ...
    blob: _smithy_core_aio_interfaces_StreamingBlob | None = ...

class StreamingTraitsRequireLengthInputDict(TypedDict, total=False):
    """
    Dictionary form of `StreamingTraitsRequireLengthInput` that either
    client accepts. Its streaming body is one a sync client can send. Use
    `AsyncStreamingTraitsRequireLengthInputDict` for an async stream.
    """

    foo: str | None
    blob: _smithy_core_interfaces_StreamingBlob | None

class AsyncStreamingTraitsRequireLengthInputDict(TypedDict, total=False):
    """
    Dictionary form of `StreamingTraitsRequireLengthInput` for the async
    client. Its streaming body may also be an async stream.
    """

    foo: str | None
    blob: _smithy_core_aio_interfaces_StreamingBlob | None

class StringEnum(UnknownEnumMixin, StrEnum):
    V = "enumvalue"

@dataclass(kw_only=True)
class StringPayloadEvent(_SerdeShape):
    "Dataclass for StringPayloadEvent structure."

    payload: str | None = ...

@dataclass(kw_only=True)
class StructureListMember(_SerdeShape):
    "Dataclass for StructureListMember structure."

    a: str | None = ...
    b: str | None = ...

class StructureListMemberDict(TypedDict, total=False):
    "Dictionary form of `StructureListMember`."

    a: str | None
    b: str | None

@dataclass(kw_only=True)
class StructurePayloadEvent(_SerdeShape):
    "Dataclass for StructurePayloadEvent structure."

    payload: ___models_PayloadStructure | None = ...

@dataclass(kw_only=True)
class TestConfig(_SerdeShape):
    "Dataclass for TestConfig structure."

    timeout: int | None = ...

class TestConfigDict(TypedDict, total=False):
    "Dictionary form of `TestConfig`."

    timeout: int | None

class TestEnum(UnknownEnumMixin, StrEnum):
    FOO = "FOO"
    BAR = "BAR"
    BAZ = "BAZ"

class TestIntEnum(UnknownEnumMixin, IntEnum):
    ONE = 1
    TWO = 2

@dataclass(kw_only=True)
class TopLevel(_SerdeShape):
    "Dataclass for TopLevel structure."

    dialog: ___models_Dialog
    dialog_list: list[___models_Dialog] | None = ...
    dialog_map: dict[str, ___models_Dialog] | None = ...

class TopLevelDict(TypedDict, total=False):
    "Dictionary form of `TopLevel`."

    dialog: Required[___models_Dialog | ___models_DialogDict]
    dialog_list: Sequence[___models_Dialog | ___models_DialogDict] | None
    dialog_map: Mapping[str, ___models_Dialog | ___models_DialogDict] | None

@dataclass
class UnionPayloadGreeting(_SerdeShape):
    value: str

@dataclass
class UnionPayloadUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

UnionPayload = ___models_UnionPayloadGreeting | ___models_UnionPayloadUnknown

class _UnionPayloadDeserializer:
    def deserialize(
        self, deserializer: ShapeDeserializer
    ) -> ___models_UnionPayload: ...

class UnionPayloadGreetingDict(TypedDict):
    greeting: str

UnionPayloadDict = ___models_UnionPayloadGreetingDict
"Dictionary form of `UnionPayload`, setting exactly one variant."

@dataclass(kw_only=True)
class UnionPayloadEvent(_SerdeShape):
    "Dataclass for UnionPayloadEvent structure."

    payload: ___models_PayloadUnion | None = ...

@dataclass
class UnionWithJsonNameFoo(_SerdeShape):
    value: str

@dataclass
class UnionWithJsonNameBar(_SerdeShape):
    value: str

@dataclass
class UnionWithJsonNameBaz(_SerdeShape):
    value: str

@dataclass
class UnionWithJsonNameUnknown(_SerdeShape):
    """
    Represents an unknown variant.

    If you receive this value, you will need to update your library to
    receive the parsed value.

    This value may not be deliberately sent.
    """

    tag: str

UnionWithJsonName = (
    ___models_UnionWithJsonNameFoo
    | ___models_UnionWithJsonNameBar
    | ___models_UnionWithJsonNameBaz
    | ___models_UnionWithJsonNameUnknown
)

class _UnionWithJsonNameDeserializer:
    def deserialize(
        self, deserializer: ShapeDeserializer
    ) -> ___models_UnionWithJsonName: ...

class UnionWithJsonNameFooDict(TypedDict):
    foo: str

class UnionWithJsonNameBarDict(TypedDict):
    bar: str

class UnionWithJsonNameBazDict(TypedDict):
    baz: str

UnionWithJsonNameDict = (
    ___models_UnionWithJsonNameFooDict
    | ___models_UnionWithJsonNameBarDict
    | ___models_UnionWithJsonNameBazDict
)
"Dictionary form of `UnionWithJsonName`, setting exactly one variant."

@dataclass(kw_only=True)
class RenamedGreeting(_SerdeShape):
    "Dataclass for GreetingStruct structure."

    salutation: str | None = ...

class RenamedGreetingDict(TypedDict, total=False):
    "Dictionary form of `RenamedGreeting`."

    salutation: str | None

class FooEnum(UnknownEnumMixin, StrEnum):
    FOO = "Foo"
    BAZ = "Baz"
    BAR = "Bar"
    ONE = "1"
    ZERO = "0"

@dataclass(kw_only=True)
class GreetingStruct(_SerdeShape):
    "Dataclass for GreetingStruct structure."

    hi: str | None = ...

class GreetingStructDict(TypedDict, total=False):
    "Dictionary form of `GreetingStruct`."

    hi: str | None

class IntegerEnum(UnknownEnumMixin, IntEnum):
    A = 1
    B = 2
    C = 3

@dataclass(kw_only=True)
class AllQueryStringTypesOutput(_SerdeShape):
    "Dataclass for AllQueryStringTypesOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ConstantAndVariableQueryStringOutput(_SerdeShape):
    "Dataclass for ConstantAndVariableQueryStringOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ConstantQueryStringOutput(_SerdeShape):
    "Dataclass for ConstantQueryStringOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class DatetimeOffsetsInput(_SerdeShape):
    "Dataclass for DatetimeOffsetsInput structure."

class DatetimeOffsetsInputDict(TypedDict, total=False):
    "Dictionary form of `DatetimeOffsetsInput`."

@dataclass(kw_only=True)
class DocumentTypeInput(_SerdeShape):
    "Dataclass for DocumentTypeInput structure."

    string_value: str | None = ...
    document_value: Document | None = ...

class DocumentTypeInputDict(TypedDict, total=False):
    "Dictionary form of `DocumentTypeInput`."

    string_value: str | None
    document_value: Document | None

@dataclass(kw_only=True)
class DocumentTypeOutput(_SerdeShape):
    "Dataclass for DocumentTypeOutput structure."

    string_value: str | None = ...
    document_value: Document | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class DocumentTypeAsMapValueInput(_SerdeShape):
    "Dataclass for DocumentTypeAsMapValueInput structure."

    doc_valued_map: dict[str, Document] | None = ...

class DocumentTypeAsMapValueInputDict(TypedDict, total=False):
    "Dictionary form of `DocumentTypeAsMapValueInput`."

    doc_valued_map: Mapping[str, Document] | None

@dataclass(kw_only=True)
class DocumentTypeAsMapValueOutput(_SerdeShape):
    "Dataclass for DocumentTypeAsMapValueOutput structure."

    doc_valued_map: dict[str, Document] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class DocumentTypeAsPayloadInput(_SerdeShape):
    "Dataclass for DocumentTypeAsPayloadInput structure."

    document_value: Document | None = ...

class DocumentTypeAsPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `DocumentTypeAsPayloadInput`."

    document_value: Document | None

@dataclass(kw_only=True)
class DocumentTypeAsPayloadOutput(_SerdeShape):
    "Dataclass for DocumentTypeAsPayloadOutput structure."

    document_value: Document | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class EndpointOperationInput(_SerdeShape):
    "Dataclass for EndpointOperationInput structure."

class EndpointOperationInputDict(TypedDict, total=False):
    "Dictionary form of `EndpointOperationInput`."

@dataclass(kw_only=True)
class EndpointOperationOutput(_SerdeShape):
    "Dataclass for EndpointOperationOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class EndpointWithHostLabelOperationInput(_SerdeShape):
    "Dataclass for EndpointWithHostLabelOperationInput structure."

    label: str | None = ...

class EndpointWithHostLabelOperationInputDict(TypedDict, total=False):
    "Dictionary form of `EndpointWithHostLabelOperationInput`."

    label: Required[str]

@dataclass(kw_only=True)
class EndpointWithHostLabelOperationOutput(_SerdeShape):
    "Dataclass for EndpointWithHostLabelOperationOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class FractionalSecondsInput(_SerdeShape):
    "Dataclass for FractionalSecondsInput structure."

class FractionalSecondsInputDict(TypedDict, total=False):
    "Dictionary form of `FractionalSecondsInput`."

@dataclass(kw_only=True)
class GreetingWithErrorsInput(_SerdeShape):
    "Dataclass for GreetingWithErrorsInput structure."

class GreetingWithErrorsInputDict(TypedDict, total=False):
    "Dictionary form of `GreetingWithErrorsInput`."

@dataclass(kw_only=True)
class HostWithPathOperationInput(_SerdeShape):
    "Dataclass for HostWithPathOperationInput structure."

class HostWithPathOperationInputDict(TypedDict, total=False):
    "Dictionary form of `HostWithPathOperationInput`."

@dataclass(kw_only=True)
class HostWithPathOperationOutput(_SerdeShape):
    "Dataclass for HostWithPathOperationOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpChecksumRequiredInput(_SerdeShape):
    "Dataclass for HttpChecksumRequiredInput structure."

    foo: str | None = ...

class HttpChecksumRequiredInputDict(TypedDict, total=False):
    "Dictionary form of `HttpChecksumRequiredInput`."

    foo: str | None

@dataclass(kw_only=True)
class HttpChecksumRequiredOutput(_SerdeShape):
    "Dataclass for HttpChecksumRequiredOutput structure."

    foo: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpEnumPayloadInput(_SerdeShape):
    "Dataclass for HttpEnumPayloadInput structure."

    payload: str | None = ...

class HttpEnumPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `HttpEnumPayloadInput`."

    payload: str | None

@dataclass(kw_only=True)
class HttpEnumPayloadOutput(_SerdeShape):
    "Dataclass for HttpEnumPayloadOutput structure."

    payload: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpPayloadTraitsInput(_SerdeShape):
    "Dataclass for HttpPayloadTraitsInput structure."

    foo: str | None = ...
    blob: bytes | None = ...

class HttpPayloadTraitsInputDict(TypedDict, total=False):
    "Dictionary form of `HttpPayloadTraitsInput`."

    foo: str | None
    blob: bytes | None

@dataclass(kw_only=True)
class HttpPayloadTraitsOutput(_SerdeShape):
    "Dataclass for HttpPayloadTraitsOutput structure."

    foo: str | None = ...
    blob: bytes | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpPayloadTraitsWithMediaTypeInput(_SerdeShape):
    "Dataclass for HttpPayloadTraitsWithMediaTypeInput structure."

    foo: str | None = ...
    blob: bytes | None = ...

class HttpPayloadTraitsWithMediaTypeInputDict(TypedDict, total=False):
    "Dictionary form of `HttpPayloadTraitsWithMediaTypeInput`."

    foo: str | None
    blob: bytes | None

@dataclass(kw_only=True)
class HttpPayloadTraitsWithMediaTypeOutput(_SerdeShape):
    "Dataclass for HttpPayloadTraitsWithMediaTypeOutput structure."

    foo: str | None = ...
    blob: bytes | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpPayloadWithStructureInput(_SerdeShape):
    "Dataclass for HttpPayloadWithStructureInput structure."

    nested: ___models_NestedPayload | None = ...

class HttpPayloadWithStructureInputDict(TypedDict, total=False):
    "Dictionary form of `HttpPayloadWithStructureInput`."

    nested: ___models_NestedPayload | ___models_NestedPayloadDict | None

@dataclass(kw_only=True)
class HttpPayloadWithStructureOutput(_SerdeShape):
    "Dataclass for HttpPayloadWithStructureOutput structure."

    nested: ___models_NestedPayload | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpPayloadWithUnionInput(_SerdeShape):
    "Dataclass for HttpPayloadWithUnionInput structure."

    nested: ___models_UnionPayload | None = ...

class HttpPayloadWithUnionInputDict(TypedDict, total=False):
    "Dictionary form of `HttpPayloadWithUnionInput`."

    nested: ___models_UnionPayload | ___models_UnionPayloadDict | None

@dataclass(kw_only=True)
class HttpPayloadWithUnionOutput(_SerdeShape):
    "Dataclass for HttpPayloadWithUnionOutput structure."

    nested: ___models_UnionPayload | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpQueryParamsOnlyOperationInput(_SerdeShape):
    "Dataclass for HttpQueryParamsOnlyOperationInput structure."

    query_map: dict[str, str] | None = ...

class HttpQueryParamsOnlyOperationInputDict(TypedDict, total=False):
    "Dictionary form of `HttpQueryParamsOnlyOperationInput`."

    query_map: Mapping[str, str] | None

@dataclass(kw_only=True)
class HttpQueryParamsOnlyOperationOutput(_SerdeShape):
    "Dataclass for HttpQueryParamsOnlyOperationOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpRequestWithFloatLabelsOutput(_SerdeShape):
    "Dataclass for HttpRequestWithFloatLabelsOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpRequestWithGreedyLabelInPathOutput(_SerdeShape):
    "Dataclass for HttpRequestWithGreedyLabelInPathOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpRequestWithLabelsOutput(_SerdeShape):
    "Dataclass for HttpRequestWithLabelsOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpRequestWithLabelsAndTimestampFormatOutput(_SerdeShape):
    "Dataclass for HttpRequestWithLabelsAndTimestampFormatOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpRequestWithRegexLiteralOutput(_SerdeShape):
    "Dataclass for HttpRequestWithRegexLiteralOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class HttpResponseCodeInput(_SerdeShape):
    "Dataclass for HttpResponseCodeInput structure."

class HttpResponseCodeInputDict(TypedDict, total=False):
    "Dictionary form of `HttpResponseCodeInput`."

@dataclass(kw_only=True)
class HttpStringPayloadInput(_SerdeShape):
    "Dataclass for HttpStringPayloadInput structure."

    payload: str | None = ...

class HttpStringPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `HttpStringPayloadInput`."

    payload: str | None

@dataclass(kw_only=True)
class HttpStringPayloadOutput(_SerdeShape):
    "Dataclass for HttpStringPayloadOutput structure."

    payload: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class IgnoreQueryParamsInResponseInput(_SerdeShape):
    "Dataclass for IgnoreQueryParamsInResponseInput structure."

class IgnoreQueryParamsInResponseInputDict(TypedDict, total=False):
    "Dictionary form of `IgnoreQueryParamsInResponseInput`."

@dataclass(kw_only=True)
class InputAndOutputWithHeadersInput(_SerdeShape):
    "Dataclass for InputAndOutputWithHeadersInput structure."

    header_string: str | None = ...
    header_byte: int | None = ...
    header_short: int | None = ...
    header_integer: int | None = ...
    header_long: int | None = ...
    header_float: float | None = ...
    header_double: float | None = ...
    header_true_bool: bool | None = ...
    header_false_bool: bool | None = ...
    header_string_list: list[str] | None = ...
    header_string_set: list[str] | None = ...
    header_integer_list: list[int] | None = ...
    header_boolean_list: list[bool] | None = ...
    header_timestamp_list: list[datetime] | None = ...
    header_enum: str | None = ...
    header_enum_list: list[str] | None = ...
    header_integer_enum: int | None = ...
    header_integer_enum_list: list[int] | None = ...

class InputAndOutputWithHeadersInputDict(TypedDict, total=False):
    "Dictionary form of `InputAndOutputWithHeadersInput`."

    header_string: str | None
    header_byte: int | None
    header_short: int | None
    header_integer: int | None
    header_long: int | None
    header_float: float | None
    header_double: float | None
    header_true_bool: bool | None
    header_false_bool: bool | None
    header_string_list: Sequence[str] | None
    header_string_set: Sequence[str] | None
    header_integer_list: Sequence[int] | None
    header_boolean_list: Sequence[bool] | None
    header_timestamp_list: Sequence[datetime] | None
    header_enum: str | None
    header_enum_list: Sequence[str] | None
    header_integer_enum: int | None
    header_integer_enum_list: Sequence[int] | None

@dataclass(kw_only=True)
class InputAndOutputWithHeadersOutput(_SerdeShape):
    "Dataclass for InputAndOutputWithHeadersOutput structure."

    header_string: str | None = ...
    header_byte: int | None = ...
    header_short: int | None = ...
    header_integer: int | None = ...
    header_long: int | None = ...
    header_float: float | None = ...
    header_double: float | None = ...
    header_true_bool: bool | None = ...
    header_false_bool: bool | None = ...
    header_string_list: list[str] | None = ...
    header_string_set: list[str] | None = ...
    header_integer_list: list[int] | None = ...
    header_boolean_list: list[bool] | None = ...
    header_timestamp_list: list[datetime] | None = ...
    header_enum: str | None = ...
    header_enum_list: list[str] | None = ...
    header_integer_enum: int | None = ...
    header_integer_enum_list: list[int] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class InputStreamOutput(_SerdeShape):
    "Dataclass for InputStreamOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class InputStreamWithInitialRequestOutput(_SerdeShape):
    "Dataclass for InputStreamWithInitialRequestOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonBlobsInput(_SerdeShape):
    "Dataclass for JsonBlobsInput structure."

    data: bytes | None = ...

class JsonBlobsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonBlobsInput`."

    data: bytes | None

@dataclass(kw_only=True)
class JsonBlobsOutput(_SerdeShape):
    "Dataclass for JsonBlobsOutput structure."

    data: bytes | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonEnumsInput(_SerdeShape):
    "Dataclass for JsonEnumsInput structure."

    foo_enum1: str | None = ...
    foo_enum2: str | None = ...
    foo_enum3: str | None = ...
    foo_enum_list: list[str] | None = ...
    foo_enum_set: list[str] | None = ...
    foo_enum_map: dict[str, str] | None = ...

class JsonEnumsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonEnumsInput`."

    foo_enum1: str | None
    foo_enum2: str | None
    foo_enum3: str | None
    foo_enum_list: Sequence[str] | None
    foo_enum_set: Sequence[str] | None
    foo_enum_map: Mapping[str, str] | None

@dataclass(kw_only=True)
class JsonEnumsOutput(_SerdeShape):
    "Dataclass for JsonEnumsOutput structure."

    foo_enum1: str | None = ...
    foo_enum2: str | None = ...
    foo_enum3: str | None = ...
    foo_enum_list: list[str] | None = ...
    foo_enum_set: list[str] | None = ...
    foo_enum_map: dict[str, str] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonIntEnumsInput(_SerdeShape):
    "Dataclass for JsonIntEnumsInput structure."

    integer_enum1: int | None = ...
    integer_enum2: int | None = ...
    integer_enum3: int | None = ...
    integer_enum_list: list[int] | None = ...
    integer_enum_set: list[int] | None = ...
    integer_enum_map: dict[str, int] | None = ...

class JsonIntEnumsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonIntEnumsInput`."

    integer_enum1: int | None
    integer_enum2: int | None
    integer_enum3: int | None
    integer_enum_list: Sequence[int] | None
    integer_enum_set: Sequence[int] | None
    integer_enum_map: Mapping[str, int] | None

@dataclass(kw_only=True)
class JsonIntEnumsOutput(_SerdeShape):
    "Dataclass for JsonIntEnumsOutput structure."

    integer_enum1: int | None = ...
    integer_enum2: int | None = ...
    integer_enum3: int | None = ...
    integer_enum_list: list[int] | None = ...
    integer_enum_set: list[int] | None = ...
    integer_enum_map: dict[str, int] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonListsInput(_SerdeShape):
    "Dataclass for JsonListsInput structure."

    string_list: list[str] | None = ...
    string_set: list[str] | None = ...
    integer_list: list[int] | None = ...
    boolean_list: list[bool] | None = ...
    timestamp_list: list[datetime] | None = ...
    enum_list: list[str] | None = ...
    int_enum_list: list[int] | None = ...
    nested_string_list: list[list[str]] | None = ...
    structure_list: list[___models_StructureListMember] | None = ...

class JsonListsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonListsInput`."

    string_list: Sequence[str] | None
    string_set: Sequence[str] | None
    integer_list: Sequence[int] | None
    boolean_list: Sequence[bool] | None
    timestamp_list: Sequence[datetime] | None
    enum_list: Sequence[str] | None
    int_enum_list: Sequence[int] | None
    nested_string_list: Sequence[Sequence[str]] | None
    structure_list: (
        Sequence[___models_StructureListMember | ___models_StructureListMemberDict]
        | None
    )

@dataclass(kw_only=True)
class JsonListsOutput(_SerdeShape):
    "Dataclass for JsonListsOutput structure."

    string_list: list[str] | None = ...
    string_set: list[str] | None = ...
    integer_list: list[int] | None = ...
    boolean_list: list[bool] | None = ...
    timestamp_list: list[datetime] | None = ...
    enum_list: list[str] | None = ...
    int_enum_list: list[int] | None = ...
    nested_string_list: list[list[str]] | None = ...
    structure_list: list[___models_StructureListMember] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonMapsInput(_SerdeShape):
    "Dataclass for JsonMapsInput structure."

    dense_struct_map: dict[str, ___models_GreetingStruct] | None = ...
    dense_number_map: dict[str, int] | None = ...
    dense_boolean_map: dict[str, bool] | None = ...
    dense_string_map: dict[str, str] | None = ...
    dense_set_map: dict[str, list[str]] | None = ...

class JsonMapsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonMapsInput`."

    dense_struct_map: (
        Mapping[str, ___models_GreetingStruct | ___models_GreetingStructDict] | None
    )
    dense_number_map: Mapping[str, int] | None
    dense_boolean_map: Mapping[str, bool] | None
    dense_string_map: Mapping[str, str] | None
    dense_set_map: Mapping[str, Sequence[str]] | None

@dataclass(kw_only=True)
class JsonMapsOutput(_SerdeShape):
    "Dataclass for JsonMapsOutput structure."

    dense_struct_map: dict[str, ___models_GreetingStruct] | None = ...
    dense_number_map: dict[str, int] | None = ...
    dense_boolean_map: dict[str, bool] | None = ...
    dense_string_map: dict[str, str] | None = ...
    dense_set_map: dict[str, list[str]] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonTimestampsInput(_SerdeShape):
    "Dataclass for JsonTimestampsInput structure."

    normal: datetime | None = ...
    date_time: datetime | None = ...
    date_time_on_target: datetime | None = ...
    epoch_seconds: datetime | None = ...
    epoch_seconds_on_target: datetime | None = ...
    http_date: datetime | None = ...
    http_date_on_target: datetime | None = ...

class JsonTimestampsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonTimestampsInput`."

    normal: datetime | None
    date_time: datetime | None
    date_time_on_target: datetime | None
    epoch_seconds: datetime | None
    epoch_seconds_on_target: datetime | None
    http_date: datetime | None
    http_date_on_target: datetime | None

@dataclass(kw_only=True)
class JsonTimestampsOutput(_SerdeShape):
    "Dataclass for JsonTimestampsOutput structure."

    normal: datetime | None = ...
    date_time: datetime | None = ...
    date_time_on_target: datetime | None = ...
    epoch_seconds: datetime | None = ...
    epoch_seconds_on_target: datetime | None = ...
    http_date: datetime | None = ...
    http_date_on_target: datetime | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class JsonUnionsInput(_SerdeShape):
    "A shared structure that contains a single union member."

    contents: ___models_MyUnion | None = ...

class JsonUnionsInputDict(TypedDict, total=False):
    "Dictionary form of `JsonUnionsInput`."

    contents: ___models_MyUnion | ___models_MyUnionDict | None

@dataclass(kw_only=True)
class JsonUnionsOutput(_SerdeShape):
    "A shared structure that contains a single union member."

    contents: ___models_MyUnion | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedAcceptWithBodyInput(_SerdeShape):
    "Dataclass for MalformedAcceptWithBodyInput structure."

class MalformedAcceptWithBodyInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedAcceptWithBodyInput`."

@dataclass(kw_only=True)
class MalformedAcceptWithBodyOutput(_SerdeShape):
    "Dataclass for MalformedAcceptWithBodyOutput structure."

    hi: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedAcceptWithGenericStringInput(_SerdeShape):
    "Dataclass for MalformedAcceptWithGenericStringInput structure."

class MalformedAcceptWithGenericStringInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedAcceptWithGenericStringInput`."

@dataclass(kw_only=True)
class MalformedAcceptWithPayloadInput(_SerdeShape):
    "Dataclass for MalformedAcceptWithPayloadInput structure."

class MalformedAcceptWithPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedAcceptWithPayloadInput`."

@dataclass(kw_only=True)
class MalformedBlobOutput(_SerdeShape):
    "Dataclass for MalformedBlobOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedBooleanOutput(_SerdeShape):
    "Dataclass for MalformedBooleanOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedByteOutput(_SerdeShape):
    "Dataclass for MalformedByteOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedContentTypeWithBodyInput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithBodyInput structure."

    hi: str | None = ...

class MalformedContentTypeWithBodyInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedContentTypeWithBodyInput`."

    hi: str | None

@dataclass(kw_only=True)
class MalformedContentTypeWithBodyOutput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithBodyOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedContentTypeWithGenericStringOutput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithGenericStringOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedContentTypeWithPayloadOutput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithPayloadOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedContentTypeWithoutBodyInput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithoutBodyInput structure."

class MalformedContentTypeWithoutBodyInputDict(TypedDict, total=False):
    "Dictionary form of `MalformedContentTypeWithoutBodyInput`."

@dataclass(kw_only=True)
class MalformedContentTypeWithoutBodyOutput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithoutBodyOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedContentTypeWithoutBodyEmptyInputOutput(_SerdeShape):
    "Dataclass for MalformedContentTypeWithoutBodyEmptyInputOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedDoubleOutput(_SerdeShape):
    "Dataclass for MalformedDoubleOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedFloatOutput(_SerdeShape):
    "Dataclass for MalformedFloatOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedIntegerOutput(_SerdeShape):
    "Dataclass for MalformedIntegerOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedListOutput(_SerdeShape):
    "Dataclass for MalformedListOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedLongOutput(_SerdeShape):
    "Dataclass for MalformedLongOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedMapOutput(_SerdeShape):
    "Dataclass for MalformedMapOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedRequestBodyOutput(_SerdeShape):
    "Dataclass for MalformedRequestBodyOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedShortOutput(_SerdeShape):
    "Dataclass for MalformedShortOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedStringOutput(_SerdeShape):
    "Dataclass for MalformedStringOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampBodyDateTimeOutput(_SerdeShape):
    "Dataclass for MalformedTimestampBodyDateTimeOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampBodyDefaultOutput(_SerdeShape):
    "Dataclass for MalformedTimestampBodyDefaultOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampBodyHttpDateOutput(_SerdeShape):
    "Dataclass for MalformedTimestampBodyHttpDateOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampHeaderDateTimeOutput(_SerdeShape):
    "Dataclass for MalformedTimestampHeaderDateTimeOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampHeaderDefaultOutput(_SerdeShape):
    "Dataclass for MalformedTimestampHeaderDefaultOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampHeaderEpochOutput(_SerdeShape):
    "Dataclass for MalformedTimestampHeaderEpochOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampPathDefaultOutput(_SerdeShape):
    "Dataclass for MalformedTimestampPathDefaultOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampPathEpochOutput(_SerdeShape):
    "Dataclass for MalformedTimestampPathEpochOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampPathHttpDateOutput(_SerdeShape):
    "Dataclass for MalformedTimestampPathHttpDateOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampQueryDefaultOutput(_SerdeShape):
    "Dataclass for MalformedTimestampQueryDefaultOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampQueryEpochOutput(_SerdeShape):
    "Dataclass for MalformedTimestampQueryEpochOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedTimestampQueryHttpDateOutput(_SerdeShape):
    "Dataclass for MalformedTimestampQueryHttpDateOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class MalformedUnionOutput(_SerdeShape):
    "Dataclass for MalformedUnionOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class NoInputAndNoOutputInput(_SerdeShape):
    "Dataclass for NoInputAndNoOutputInput structure."

class NoInputAndNoOutputInputDict(TypedDict, total=False):
    "Dictionary form of `NoInputAndNoOutputInput`."

@dataclass(kw_only=True)
class NoInputAndNoOutputOutput(_SerdeShape):
    "Dataclass for NoInputAndNoOutputOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class NoInputAndOutputInput(_SerdeShape):
    "Dataclass for NoInputAndOutputInput structure."

class NoInputAndOutputInputDict(TypedDict, total=False):
    "Dictionary form of `NoInputAndOutputInput`."

@dataclass(kw_only=True)
class NullAndEmptyHeadersClientInput(_SerdeShape):
    "Dataclass for NullAndEmptyHeadersClientInput structure."

    a: str | None = ...
    b: str | None = ...
    c: list[str] | None = ...

class NullAndEmptyHeadersClientInputDict(TypedDict, total=False):
    "Dictionary form of `NullAndEmptyHeadersClientInput`."

    a: str | None
    b: str | None
    c: Sequence[str] | None

@dataclass(kw_only=True)
class NullAndEmptyHeadersClientOutput(_SerdeShape):
    "Dataclass for NullAndEmptyHeadersClientOutput structure."

    a: str | None = ...
    b: str | None = ...
    c: list[str] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class NullAndEmptyHeadersServerInput(_SerdeShape):
    "Dataclass for NullAndEmptyHeadersServerInput structure."

    a: str | None = ...
    b: str | None = ...
    c: list[str] | None = ...

class NullAndEmptyHeadersServerInputDict(TypedDict, total=False):
    "Dictionary form of `NullAndEmptyHeadersServerInput`."

    a: str | None
    b: str | None
    c: Sequence[str] | None

@dataclass(kw_only=True)
class NullAndEmptyHeadersServerOutput(_SerdeShape):
    "Dataclass for NullAndEmptyHeadersServerOutput structure."

    a: str | None = ...
    b: str | None = ...
    c: list[str] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OmitsNullSerializesEmptyStringOutput(_SerdeShape):
    "Dataclass for OmitsNullSerializesEmptyStringOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OmitsSerializingEmptyListsOutput(_SerdeShape):
    "Dataclass for OmitsSerializingEmptyListsOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class OutputStreamInput(_SerdeShape):
    "Dataclass for OutputStreamInput structure."

class OutputStreamInputDict(TypedDict, total=False):
    "Dictionary form of `OutputStreamInput`."

@dataclass(kw_only=True)
class OutputStreamWithInitialResponseInput(_SerdeShape):
    "Dataclass for OutputStreamWithInitialResponseInput structure."

class OutputStreamWithInitialResponseInputDict(TypedDict, total=False):
    "Dictionary form of `OutputStreamWithInitialResponseInput`."

@dataclass(kw_only=True)
class PutWithContentEncodingOutput(_SerdeShape):
    "Dataclass for PutWithContentEncodingOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class QueryIdempotencyTokenAutoFillOutput(_SerdeShape):
    "Dataclass for QueryIdempotencyTokenAutoFillOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class QueryParamsAsStringListMapOutput(_SerdeShape):
    "Dataclass for QueryParamsAsStringListMapOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class QueryPrecedenceOutput(_SerdeShape):
    "Dataclass for QueryPrecedenceOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class RecursiveShapesInput(_SerdeShape):
    "Dataclass for RecursiveShapesInput structure."

    nested: ___models_RecursiveShapesInputOutputNested1 | None = ...

class RecursiveShapesInputDict(TypedDict, total=False):
    "Dictionary form of `RecursiveShapesInput`."

    nested: (
        ___models_RecursiveShapesInputOutputNested1
        | ___models_RecursiveShapesInputOutputNested1Dict
        | None
    )

@dataclass(kw_only=True)
class RecursiveShapesOutput(_SerdeShape):
    "Dataclass for RecursiveShapesOutput structure."

    nested: ___models_RecursiveShapesInputOutputNested1 | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ResponseCodeHttpFallbackInput(_SerdeShape):
    "Dataclass for ResponseCodeHttpFallbackInput structure."

class ResponseCodeHttpFallbackInputDict(TypedDict, total=False):
    "Dictionary form of `ResponseCodeHttpFallbackInput`."

@dataclass(kw_only=True)
class ResponseCodeHttpFallbackOutput(_SerdeShape):
    "Dataclass for ResponseCodeHttpFallbackOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ResponseCodeRequiredInput(_SerdeShape):
    "Dataclass for ResponseCodeRequiredInput structure."

class ResponseCodeRequiredInputDict(TypedDict, total=False):
    "Dictionary form of `ResponseCodeRequiredInput`."

@dataclass(kw_only=True)
class SimpleScalarPropertiesInput(_SerdeShape):
    "Dataclass for SimpleScalarPropertiesInput structure."

    foo: str | None = ...
    string_value: str | None = ...
    true_boolean_value: bool | None = ...
    false_boolean_value: bool | None = ...
    byte_value: int | None = ...
    short_value: int | None = ...
    integer_value: int | None = ...
    long_value: int | None = ...
    float_value: float | None = ...
    double_value: float | None = ...

class SimpleScalarPropertiesInputDict(TypedDict, total=False):
    "Dictionary form of `SimpleScalarPropertiesInput`."

    foo: str | None
    string_value: str | None
    true_boolean_value: bool | None
    false_boolean_value: bool | None
    byte_value: int | None
    short_value: int | None
    integer_value: int | None
    long_value: int | None
    float_value: float | None
    double_value: float | None

@dataclass(kw_only=True)
class SimpleScalarPropertiesOutput(_SerdeShape):
    "Dataclass for SimpleScalarPropertiesOutput structure."

    foo: str | None = ...
    string_value: str | None = ...
    true_boolean_value: bool | None = ...
    false_boolean_value: bool | None = ...
    byte_value: int | None = ...
    short_value: int | None = ...
    integer_value: int | None = ...
    long_value: int | None = ...
    float_value: float | None = ...
    double_value: float | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class SparseJsonListsInput(_SerdeShape):
    "Dataclass for SparseJsonListsInput structure."

    sparse_string_list: list[str | None] | None = ...
    sparse_short_list: list[int | None] | None = ...

class SparseJsonListsInputDict(TypedDict, total=False):
    "Dictionary form of `SparseJsonListsInput`."

    sparse_string_list: Sequence[str | None] | None
    sparse_short_list: Sequence[int | None] | None

@dataclass(kw_only=True)
class SparseJsonListsOutput(_SerdeShape):
    "Dataclass for SparseJsonListsOutput structure."

    sparse_string_list: list[str | None] | None = ...
    sparse_short_list: list[int | None] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class SparseJsonMapsInput(_SerdeShape):
    "Dataclass for SparseJsonMapsInput structure."

    sparse_struct_map: dict[str, ___models_GreetingStruct | None] | None = ...
    sparse_number_map: dict[str, int | None] | None = ...
    sparse_boolean_map: dict[str, bool | None] | None = ...
    sparse_string_map: dict[str, str | None] | None = ...
    sparse_set_map: dict[str, list[str] | None] | None = ...

class SparseJsonMapsInputDict(TypedDict, total=False):
    "Dictionary form of `SparseJsonMapsInput`."

    sparse_struct_map: (
        Mapping[str, ___models_GreetingStruct | ___models_GreetingStructDict | None]
        | None
    )
    sparse_number_map: Mapping[str, int | None] | None
    sparse_boolean_map: Mapping[str, bool | None] | None
    sparse_string_map: Mapping[str, str | None] | None
    sparse_set_map: Mapping[str, Sequence[str] | None] | None

@dataclass(kw_only=True)
class SparseJsonMapsOutput(_SerdeShape):
    "Dataclass for SparseJsonMapsOutput structure."

    sparse_struct_map: dict[str, ___models_GreetingStruct | None] | None = ...
    sparse_number_map: dict[str, int | None] | None = ...
    sparse_boolean_map: dict[str, bool | None] | None = ...
    sparse_string_map: dict[str, str | None] | None = ...
    sparse_set_map: dict[str, list[str] | None] | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class StreamingTraitsInput(_SerdeShape):
    "Dataclass for StreamingTraitsInput structure."

    foo: str | None = ...
    blob: _smithy_core_aio_interfaces_StreamingBlob | None = ...

class StreamingTraitsInputDict(TypedDict, total=False):
    """
    Dictionary form of `StreamingTraitsInput` that either client accepts.
    Its streaming body is one a sync client can send. Use
    `AsyncStreamingTraitsInputDict` for an async stream.
    """

    foo: str | None
    blob: _smithy_core_interfaces_StreamingBlob | None

class AsyncStreamingTraitsInputDict(TypedDict, total=False):
    """
    Dictionary form of `StreamingTraitsInput` for the async client. Its
    streaming body may also be an async stream.
    """

    foo: str | None
    blob: _smithy_core_aio_interfaces_StreamingBlob | None

@dataclass(kw_only=True)
class StreamingTraitsOutput(_SerdeShape):
    "Dataclass for StreamingTraitsOutput structure."

    foo: str | None = ...
    blob: _smithy_core_aio_interfaces_StreamingBlob | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class StreamingTraitsRequireLengthOutput(_SerdeShape):
    "Dataclass for StreamingTraitsRequireLengthOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class StreamingTraitsWithMediaTypeInput(_SerdeShape):
    "Dataclass for StreamingTraitsWithMediaTypeInput structure."

    foo: str | None = ...
    blob: _smithy_core_aio_interfaces_StreamingBlob | None = ...

class StreamingTraitsWithMediaTypeInputDict(TypedDict, total=False):
    """
    Dictionary form of `StreamingTraitsWithMediaTypeInput` that either
    client accepts. Its streaming body is one a sync client can send. Use
    `AsyncStreamingTraitsWithMediaTypeInputDict` for an async stream.
    """

    foo: str | None
    blob: _smithy_core_interfaces_StreamingBlob | None

class AsyncStreamingTraitsWithMediaTypeInputDict(TypedDict, total=False):
    """
    Dictionary form of `StreamingTraitsWithMediaTypeInput` for the async
    client. Its streaming body may also be an async stream.
    """

    foo: str | None
    blob: _smithy_core_aio_interfaces_StreamingBlob | None

@dataclass(kw_only=True)
class StreamingTraitsWithMediaTypeOutput(_SerdeShape):
    "Dataclass for StreamingTraitsWithMediaTypeOutput structure."

    foo: str | None = ...
    blob: _smithy_core_aio_interfaces_StreamingBlob | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """
