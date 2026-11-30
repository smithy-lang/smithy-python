# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from collections.abc import Callable
from dataclasses import dataclass, replace
from io import BytesIO
from typing import TYPE_CHECKING, Any, ClassVar, Final
from xml.etree.ElementTree import Element

from smithy_core import URI as _URI
from smithy_core.codecs import Codec
from smithy_core.deserializers import (
    DeserializeableShape,
    ShapeDeserializer,
    SpecificShapeDeserializer,
)
from smithy_core.documents import TypeRegistry
from smithy_core.exceptions import (
    CallError,
    DiscriminatorError,
    ExpectationNotMetError,
    MissingDependencyError,
    ModeledError,
)
from smithy_core.interfaces import (
    BytesReader,
    BytesWriter,
    ProtocolSettings,
    TypedProperties,
    URI,
)
from smithy_core.interfaces import StreamingBlob as SyncStreamingBlob
from smithy_core.prelude import DOCUMENT
from smithy_core.response import ResponseMetadata
from smithy_core.schemas import APIOperation, Schema
from smithy_core.serializers import SerializeableShape, ShapeSerializer
from smithy_core.shapes import ShapeID, ShapeType
from smithy_core.traits import HTTPTrait
from smithy_core.types import PropertyKey, TimestampFormat
from smithy_http import HTTPRequest as _HTTPRequest
from smithy_http import tuples_to_fields
from smithy_http.compression import RequestCompression
from smithy_http.deserializers import HTTPResponseDeserializer
from smithy_http.interfaces import HTTPErrorIdentifier, HTTPRequest, HTTPResponse
from smithy_http.protocols import HttpBindingClientProtocol, RpcClientProtocol
from smithy_http.schema_extensions import HTTP_BINDING_SCHEMA_EXTENSION

from ._private.query._xml import parse_xml_root
from ._private.query.errors import create_aws_query_error, parse_aws_query_error_code
from ._private.query.metadata import parse_aws_query_request_id
from ._private.query.serializers import Ec2QueryShapeSerializer, QueryShapeSerializer
from ._private.restxml import parse_rest_xml_error
from .traits import (
    AwsJson1_0Trait,
    AwsJson1_1Trait,
    AwsQueryTrait,
    Ec2QueryTrait,
    RestJson1Trait,
    RestXmlTrait,
    S3UnwrappedXmlOutputTrait,
)
from .utils import (
    parse_document_discriminator,
    parse_error_code,
    parse_response_metadata,
    parse_retry_after,
)

try:
    from smithy_json import JSONCodec, JSONDocument

    _HAS_JSON = True
except ImportError:
    _HAS_JSON = False  # type: ignore

try:
    from smithy_xml import XMLCodec

    _HAS_XML = True
except ImportError:
    _HAS_XML = False  # type: ignore

if TYPE_CHECKING:
    from smithy_json import JSONCodec, JSONDocument
    from smithy_xml import XMLCodec


__all__ = [
    "AWSErrorIdentifier",
    "AWSJSONDocument",
    "AwsJson10ClientProtocol",
    "AwsJson11ClientProtocol",
    "AwsQueryClientProtocol",
    "Ec2QueryClientProtocol",
    "RestJsonClientProtocol",
    "RestXmlClientProtocol",
]


class AWSErrorIdentifier(HTTPErrorIdentifier):
    """Identifies modeled errors from the ``x-amzn-errortype`` header."""

    _HEADER_KEY: Final = "x-amzn-errortype"

    def identify(
        self,
        *,
        operation: APIOperation[Any, Any],
        response: HTTPResponse,
    ) -> ShapeID | None:
        if self._HEADER_KEY not in response.fields:
            return None

        error_field = response.fields[self._HEADER_KEY]
        code = error_field.values[0] if len(error_field.values) > 0 else None
        if code is not None:
            return parse_error_code(code, operation.schema.id.namespace)
        return None


class _AWSResponseMetadataMixin:
    """Adds AWS request identifiers to extracted response metadata.

    Mixed in ahead of the HTTP base class, which supplies only the status code.
    AWS protocols built on different HTTP bases each include it.
    """

    def extract_response_metadata(
        self,
        *,
        response: HTTPResponse,
        context: TypedProperties,
    ) -> ResponseMetadata:
        return parse_response_metadata(response)


class RestJsonClientProtocol(_AWSResponseMetadataMixin, HttpBindingClientProtocol):
    """An implementation of the aws.protocols#restJson1 protocol."""

    _id: Final = RestJson1Trait.id
    _content_type: Final = "application/json"
    _error_identifier: Final = AWSErrorIdentifier()

    def __init__(self, settings: ProtocolSettings) -> None:
        _assert_json()
        self._codec: Final = JSONCodec(
            document_class=AWSJSONDocument,
            default_namespace=settings.namespace,
            default_timestamp_format=TimestampFormat.EPOCH_SECONDS,
        )

    @property
    def id(self) -> ShapeID:
        return self._id

    @property
    def payload_codec(self) -> Codec:
        return self._codec

    @property
    def content_type(self) -> str:
        return self._content_type

    @property
    def error_identifier(self) -> HTTPErrorIdentifier:
        return self._error_identifier

    def _retry_after(self, response: HTTPResponse) -> float | None:
        return parse_retry_after(response)

    def _resolve_error_id(
        self,
        *,
        operation: APIOperation[Any, Any],
        error_id: ShapeID,
    ) -> ShapeID:
        for error_schema in operation.error_schemas:
            if error_schema.id.name == error_id.name:
                return error_schema.id
        return error_id


class RestXmlClientProtocol(_AWSResponseMetadataMixin, HttpBindingClientProtocol):
    """An implementation of the aws.protocols#restXml protocol."""

    _id: Final = RestXmlTrait.id
    _content_type: Final = "application/xml"

    def __init__(self, settings: ProtocolSettings) -> None:
        _assert_xml()
        self._namespace: Final = settings.namespace
        self._codec: Final = XMLCodec(default_namespace=settings.xml_namespace)

    @property
    def id(self) -> ShapeID:
        return self._id

    @property
    def payload_codec(self) -> Codec:
        return self._codec

    @property
    def content_type(self) -> str:
        return self._content_type

    def _deserialize_output[
        OperationInput: SerializeableShape,
        OperationOutput: DeserializeableShape,
    ](
        self,
        operation: APIOperation[OperationInput, OperationOutput],
        response: HTTPResponse,
        body: SyncStreamingBlob | None,
    ) -> OperationOutput:
        if operation.schema.get_trait(S3UnwrappedXmlOutputTrait) is None:
            return super()._deserialize_output(operation, response, body)
        output_schema = operation.output_schema
        body_members = output_schema.get_extension(
            HTTP_BINDING_SCHEMA_EXTENSION
        ).response.body_members
        members = [
            m
            for m in output_schema.members.values()
            if body_members[m.expect_member_index()]
        ]
        if len(members) != 1:
            raise ExpectationNotMetError(
                f"{operation.schema.id} is marked s3UnwrappedXmlOutput, which needs "
                f"exactly one body member in its output, but it has {len(members)}."
            )
        deserializer = HTTPResponseDeserializer(
            payload_codec=_XMLUnwrappedCodec(self._codec, members[0]),
            response=response,
            body=body,
        )
        return operation.output.deserialize(deserializer)

    def _create_error(
        self,
        operation: APIOperation[Any, Any],
        request: HTTPRequest,
        response: HTTPResponse,
        response_body: SyncStreamingBlob,
        error_registry: TypeRegistry,
        context: TypedProperties,
    ) -> CallError:
        if isinstance(response_body, bytes | bytearray):
            body = bytes(response_body)
        else:
            body = response_body.read()

        retry_after = parse_retry_after(response)
        root = parse_xml_root(body)
        error_info = parse_rest_xml_error(root)
        code = error_info.code
        error_id = None
        if code is not None:
            error_id = ShapeID.from_parts(namespace=self._namespace, name=code)
            for error_schema in operation.error_schemas:
                if error_schema.id.name == code:
                    error_id = error_schema.id
                    break

        if error_id is not None and error_id in error_registry and root is not None:
            error_shape = error_registry.get(error_id)
            if not issubclass(error_shape, ModeledError):
                raise ExpectationNotMetError(
                    "Modeled errors must be derived from 'ModeledError', "
                    f"but got {error_shape}"
                )

            deserializer = HTTPResponseDeserializer(
                payload_codec=_XMLErrorCodec(
                    self._codec,
                    error_info.wrapper_elements,
                    root,
                ),
                http_trait=operation.schema.expect_trait(HTTPTrait),
                response=response,
                body=body,
            )
            modeled_error = error_shape.deserialize(deserializer)
            if not modeled_error.message and error_info.message:
                modeled_error.message = error_info.message
                # The exception's args were taken from the empty message when it
                # was constructed, so they're replaced for the message to display.
                modeled_error.args = (error_info.message,)
            if retry_after is not None:
                modeled_error.retry_after = retry_after
            return self._finalize_error(modeled_error, response, code)

        message = (
            f"Unknown error for operation {operation.schema.id} "
            f"- status: {response.status}"
        )
        if code is not None:
            message += f" - code: {code}"
        if error_info.message:
            message += f" - message: {error_info.message}"
        if response.reason is not None:
            message += f" - reason: {response.reason}"

        error = CallError(
            message=message,
            fault="client" if response.status < 500 else "server",
            retry_after=retry_after,
        )
        return self._finalize_error(error, response, code)


class _AWSJSONClientProtocol(_AWSResponseMetadataMixin, RpcClientProtocol):
    """Logic shared by the awsJson protocols."""

    _error_identifier: Final = AWSErrorIdentifier()

    _id: ClassVar[ShapeID]
    _content_type: ClassVar[str]

    def __init__(self, settings: ProtocolSettings) -> None:
        _assert_json()
        self._service_name: Final = settings.service_target
        self._event_stream_http = self._resolve_event_stream_http(
            settings.service_schema, self._id
        )
        self._query_compatible = self._resolve_query_compatible(settings.service_schema)
        self._codec: Final = JSONCodec(
            document_class=AWSJSONDocument,
            default_namespace=settings.namespace,
            default_timestamp_format=TimestampFormat.EPOCH_SECONDS,
            use_json_name=False,
        )

    @property
    def id(self) -> ShapeID:
        return self._id

    @property
    def payload_codec(self) -> Codec:
        return self._codec

    @property
    def content_type(self) -> str:
        return self._content_type

    @property
    def error_identifier(self) -> HTTPErrorIdentifier:
        return self._error_identifier

    def serialize_request[
        OperationInput: SerializeableShape,
        OperationOutput: DeserializeableShape,
    ](
        self,
        *,
        operation: APIOperation[OperationInput, OperationOutput],
        input: OperationInput,
        endpoint: URI,
        context: TypedProperties,
    ) -> HTTPRequest:
        # An event-stream operation must negotiate HTTP/2 (see _requires_http2); the
        # transport does so per operation, leaving non-streaming calls on HTTP/1.1.
        http2_required = self._requires_http2(operation)

        if self._is_event_stream_member(operation.input_stream_member):
            # RPC event streams carry the input as an initial-request event at the head
            # of the stream body; the envelope keeps x-amz-target as a normal request.
            return _HTTPRequest(
                method="POST",
                destination=_URI(host="", path="/"),
                fields=tuples_to_fields(
                    [
                        ("content-type", "application/vnd.amazon.eventstream"),
                        (
                            "x-amz-target",
                            f"{self._service_name}.{operation.schema.id.name}",
                        ),
                        *self._query_mode_fields(),
                    ]
                ),
                body=self._build_initial_request_body(input, context),
                http2_required=http2_required,
            )

        payload = self.payload_codec.serialize(shape=input)
        fields = tuples_to_fields(
            [
                ("content-type", self.content_type),
                ("content-length", str(len(payload))),
                (
                    "x-amz-target",
                    f"{self._service_name}.{operation.schema.id.name}",
                ),
                *self._query_mode_fields(),
            ]
        )
        body = RequestCompression.from_operation(operation, context).compress(
            payload, fields
        )
        return _HTTPRequest(
            method="POST",
            destination=_URI(host="", path="/"),
            fields=fields,
            body=body,
            http2_required=http2_required,
        )

    def _deserialize_body[
        OperationInput: SerializeableShape,
        OperationOutput: DeserializeableShape,
    ](
        self,
        *,
        operation: APIOperation[OperationInput, OperationOutput],
        response: HTTPResponse,
        body: bytes,
        error_registry: TypeRegistry,
        context: TypedProperties,
    ) -> OperationOutput:
        if not self._is_success(operation, context, response):
            raise self._create_error(
                operation=operation,
                response=response,
                response_body=body,
                error_registry=error_registry,
                context=context,
            )

        if len(body) == 0:
            body = b"{}"
        return self.payload_codec.deserialize(source=body, shape=operation.output)

    def _is_success(
        self,
        operation: APIOperation[Any, Any],
        context: TypedProperties,
        response: HTTPResponse,
    ) -> bool:
        return 200 <= response.status < 300

    def _create_error(
        self,
        *,
        operation: APIOperation[Any, Any],
        response: HTTPResponse,
        response_body: bytes,
        error_registry: TypeRegistry,
        context: TypedProperties,
    ) -> CallError:
        error_id = self.error_identifier.identify(
            operation=operation, response=response
        )
        if error_id is not None and error_id not in error_registry:
            error_id = self._resolve_error_id(operation=operation, error_id=error_id)

        retry_after = parse_retry_after(response)
        code = error_id.name if error_id is not None else None

        if (
            error_id is None
            and len(response_body) > 0
            and self._matches_content_type(response)
        ):
            deserializer = self.payload_codec.create_deserializer(response_body)
            document = deserializer.read_document(schema=DOCUMENT)
            if (document_error_id := self._document_error_id(document)) is not None:
                code = document_error_id.name
                if document_error_id not in error_registry:
                    document_error_id = self._resolve_error_id(
                        operation=operation, error_id=document_error_id
                    )

                if document_error_id in error_registry:
                    error_id = document_error_id

        if error_id is None or error_id not in error_registry:
            error_id = self._resolve_query_error_id(operation, response) or error_id

        # A query-compatible service's awsQuery code takes precedence.
        if (query_error := self._query_error(response)) is not None:
            code = query_error[0]

        if error_id is not None and error_id in error_registry:
            error_shape = error_registry.get(error_id)

            # make sure the error shape is derived from modeled exception
            if not issubclass(error_shape, ModeledError):
                raise ExpectationNotMetError(
                    f"Modeled errors must be derived from 'ModeledError', "
                    f"but got {error_shape}"
                )

            body = response_body if len(response_body) > 0 else b"{}"
            deserializer = self.payload_codec.create_deserializer(body)
            modeled_error = error_shape.deserialize(deserializer)
            if retry_after is not None:
                modeled_error.retry_after = retry_after
            return self._finalize_error(modeled_error, response, code)

        message = (
            f"Unknown error for operation {operation.schema.id} "
            f"- status: {response.status}"
        )
        if error_id is not None:
            message += f" - id: {error_id}"
        if response.reason is not None:
            message += f" - reason: {response.reason}"

        fault = self._query_error_fault(response) or (
            "client" if response.status < 500 else "server"
        )

        error = CallError(message=message, fault=fault, retry_after=retry_after)
        return self._finalize_error(error, response, code)

    def _matches_content_type(self, response: HTTPResponse) -> bool:
        if "content-type" not in response.fields:
            return False
        actual = response.fields["content-type"].as_string()
        return actual.split(";", 1)[0].strip().lower() == self.content_type.lower()

    def _resolve_error_id(
        self,
        *,
        operation: APIOperation[Any, Any],
        error_id: ShapeID,
    ) -> ShapeID:
        for error_schema in operation.error_schemas:
            if error_schema.id.name == error_id.name:
                return error_schema.id
        return error_id


class AwsQueryClientProtocol(_AWSResponseMetadataMixin, RpcClientProtocol):
    """An implementation of the aws.protocols#awsQuery protocol."""

    _id: ClassVar[ShapeID] = AwsQueryTrait.id
    _content_type: Final = "application/x-www-form-urlencoded"

    def __init__(self, settings: ProtocolSettings) -> None:
        _assert_xml()
        if settings.version is None:
            raise ExpectationNotMetError(
                f"The {self._id.name} protocol requires a service version, but "
                "ProtocolSettings.version was None."
            )
        self._default_namespace: Final = settings.namespace
        self._version: Final = settings.version
        self._codec: Final = XMLCodec()

    @property
    def id(self) -> ShapeID:
        return self._id

    @property
    def payload_codec(self) -> "XMLCodec":
        return self._codec

    @property
    def content_type(self) -> str:
        """The content type of serialized request bodies."""
        return self._content_type

    def extract_response_metadata(
        self,
        *,
        response: HTTPResponse,
        context: TypedProperties,
    ) -> ResponseMetadata:
        """Report the request ID, using the one recorded from the body as a fallback.

        awsQuery normally carries the identifier in the body rather than a header, so
        the mixin's header lookup usually finds nothing and the body value recorded
        during deserialization is used. A header still wins when a service sends one.
        """
        metadata = _AWSResponseMetadataMixin.extract_response_metadata(
            self, response=response, context=context
        )
        if metadata.request_id is not None:
            return metadata
        # Relies on transport_response identity being preserved from
        # deserialization through to here; if that ever changes, this safely
        # reports no ID rather than a wrong one.
        recorded = context.get(_QUERY_REQUEST_ID)
        if recorded is None or recorded.response is not response:
            return metadata
        return replace(metadata, request_id=recorded.value)

    def serialize_request[
        OperationInput: SerializeableShape,
        OperationOutput: DeserializeableShape,
    ](
        self,
        *,
        operation: APIOperation[OperationInput, OperationOutput],
        input: OperationInput,
        endpoint: URI,
        context: TypedProperties,
    ) -> HTTPRequest:
        sink = BytesIO()
        params: list[tuple[str, str]] = []
        serializer = self._create_serializer(
            sink=sink,
            action=self._action_name(operation),
            params=params,
        )
        input.serialize(serializer)
        serializer.flush()
        content_length = sink.tell()
        sink.seek(0)
        fields = tuples_to_fields(
            [
                ("content-type", self.content_type),
                ("content-length", str(content_length)),
            ]
        )
        body = RequestCompression.from_operation(operation, context).compress(
            sink, fields
        )
        return _HTTPRequest(
            method="POST",
            destination=_URI(host="", path="/"),
            fields=fields,
            body=body,
        )

    def _deserialize_body[
        OperationInput: SerializeableShape,
        OperationOutput: DeserializeableShape,
    ](
        self,
        *,
        operation: APIOperation[OperationInput, OperationOutput],
        response: HTTPResponse,
        body: bytes,
        error_registry: TypeRegistry,
        context: TypedProperties,
    ) -> OperationOutput:
        root = parse_xml_root(body)

        # Recorded before any branch below returns or raises, so successes, empty
        # outputs and errors alike can report the identifier. Bound to this
        # response so extraction never attributes it to a different attempt.
        request_id = parse_aws_query_request_id(root)
        if request_id is not None:
            context[_QUERY_REQUEST_ID] = _RecordedQueryRequestId(response, request_id)

        if not self._is_success(operation, context, response):
            raise self._create_error(
                operation=operation,
                response=response,
                error_registry=error_registry,
                context=context,
                root=root,
            )

        if len(body) == 0:
            return operation.output.deserialize(
                HTTPResponseDeserializer(
                    payload_codec=self.payload_codec,
                    response=response,
                    body=body,
                )
            )

        wrapper_elements = self._response_wrapper_elements(operation)
        deserializer = (
            self.payload_codec.create_deserializer(
                body, wrapper_elements=wrapper_elements
            )
            if root is None
            else self.payload_codec.create_deserializer_from_element(
                root, wrapper_elements=wrapper_elements
            )
        )
        return operation.output.deserialize(deserializer)

    def _is_success(
        self,
        operation: APIOperation[Any, Any],
        context: TypedProperties,
        response: HTTPResponse,
    ) -> bool:
        return 200 <= response.status < 300

    def _create_error(
        self,
        *,
        operation: APIOperation[Any, Any],
        response: HTTPResponse,
        error_registry: TypeRegistry,
        context: TypedProperties,
        root: Element | None,
    ) -> CallError:
        wrapper_elements = self._error_wrapper_elements()
        code = parse_aws_query_error_code(root, wrapper_elements)
        error = create_aws_query_error(
            root=root,
            code=code,
            operation=operation,
            error_registry=error_registry,
            default_namespace=self._default_namespace,
            wrapper_elements=wrapper_elements,
            status=response.status,
            retry_after=parse_retry_after(response),
        )
        return self._finalize_error(error, response, code)

    def _create_serializer(
        self,
        *,
        sink: BytesIO,
        action: str,
        params: list[tuple[str, str]],
    ) -> QueryShapeSerializer:
        return QueryShapeSerializer(
            sink=sink, action=action, version=self._version, params=params
        )

    def _action_name[I: SerializeableShape, O: DeserializeableShape](
        self,
        operation: APIOperation[I, O],
    ) -> str:
        return operation.schema.id.name

    def _response_wrapper_elements[I: SerializeableShape, O: DeserializeableShape](
        self,
        operation: APIOperation[I, O],
    ) -> tuple[str, ...]:
        name = operation.schema.id.name
        # Operations with no output members will omit the <OpResult> element.
        if not operation.output_schema.members:
            return (f"{name}Response",)
        return (
            f"{name}Response",
            f"{name}Result",
        )

    def _error_wrapper_elements(self) -> tuple[str, ...]:
        return ("ErrorResponse", "Error")


class Ec2QueryClientProtocol(AwsQueryClientProtocol):
    """An implementation of the aws.protocols#ec2Query protocol.

    An EC2-specific extension of awsQuery: input keys resolve via ``@ec2QueryName``
    and lists are always flattened; responses have no ``Result`` wrapper and errors
    nest under ``<Response><Errors><Error>``.
    """

    _id: ClassVar[ShapeID] = Ec2QueryTrait.id

    def _create_serializer(
        self,
        *,
        sink: BytesIO,
        action: str,
        params: list[tuple[str, str]],
    ) -> QueryShapeSerializer:
        return Ec2QueryShapeSerializer(
            sink=sink, action=action, version=self._version, params=params
        )

    def _response_wrapper_elements[I: SerializeableShape, O: DeserializeableShape](
        self,
        operation: APIOperation[I, O],
    ) -> tuple[str, ...]:
        return (f"{operation.schema.id.name}Response",)

    def _error_wrapper_elements(self) -> tuple[str, ...]:
        return ("Response", "Errors", "Error")


class AwsJson10ClientProtocol(_AWSJSONClientProtocol):
    """An implementation of the aws.protocols#awsJson1_0 protocol."""

    _id: ClassVar[ShapeID] = AwsJson1_0Trait.id
    _content_type: ClassVar[str] = "application/x-amz-json-1.0"


class AwsJson11ClientProtocol(_AWSJSONClientProtocol):
    """An implementation of the aws.protocols#awsJson1_1 protocol."""

    _id: ClassVar[ShapeID] = AwsJson1_1Trait.id
    _content_type: ClassVar[str] = "application/x-amz-json-1.1"


if TYPE_CHECKING or _HAS_JSON:

    class AWSJSONDocument(JSONDocument):
        """JSON document that reads error and union discriminators from ``__type`` or ``code``."""

        @property
        def discriminator(self) -> ShapeID:
            """The structure's shape ID, or the shape ID parsed from ``__type`` or ``code``."""
            if self.shape_type is ShapeType.STRUCTURE:
                return self._schema.id
            parsed = parse_document_discriminator(
                self, self._settings.default_namespace
            )
            if parsed is None:
                raise DiscriminatorError(
                    f"Unable to parse discriminator for {self.shape_type} document."
                )
            return parsed
else:

    class AWSJSONDocument:  # type: ignore[no-redef]
        """Placeholder used when smithy-json isn't installed."""


@dataclass(frozen=True)
class _RecordedQueryRequestId:
    """A body-sourced request ID bound to the response it was parsed from.

    Retry attempts share one properties object, so the ID is tagged with its
    source response. ``extract_response_metadata`` only trusts it for that exact
    response, so a later attempt that fails before recording its own ID (for
    example, when a pre-deserialization hook raises) cannot surface an earlier
    attempt's ID.
    """

    response: HTTPResponse
    value: str


_QUERY_REQUEST_ID = PropertyKey(
    key="aws_query_request_id", value_type=_RecordedQueryRequestId
)
"""Where the awsQuery protocols record a body-sourced request ID.

The body is only available while deserializing, so the value is stored there for
``extract_response_metadata`` to read back.
"""


def _assert_json() -> None:
    if not _HAS_JSON:
        raise MissingDependencyError(
            "Attempted to use JSON codec, but smithy-json is not installed."
        )


def _assert_xml() -> None:
    if not _HAS_XML:
        raise MissingDependencyError(
            "Attempted to use XML codec, but smithy-xml is not installed."
        )


@dataclass(frozen=True)
class _XMLUnwrappedCodec(Codec):
    """Reads an output's only body member from the text of the response's root element."""

    codec: "XMLCodec"
    member: Schema

    @property
    def media_type(self) -> str:
        return self.codec.media_type

    def create_serializer(self, sink: BytesWriter) -> ShapeSerializer:
        return self.codec.create_serializer(sink)

    def create_deserializer(self, source: bytes | BytesReader) -> ShapeDeserializer:
        data = source if isinstance(source, bytes) else source.read()
        root = parse_xml_root(data)
        if root is None:
            raise ExpectationNotMetError("Expected an XML response body.")
        return _UnwrappedOutputDeserializer(
            self.member,
            root.text,
            self.codec.create_deserializer_from_element(root),
        )


class _UnwrappedOutputDeserializer(SpecificShapeDeserializer):
    def __init__(
        self, member: Schema, text: str | None, root: ShapeDeserializer
    ) -> None:
        self._member = member
        self._text = text
        self._root = root

    def read_struct(
        self,
        schema: Schema,
        consumer: Callable[[Schema, ShapeDeserializer], None],
    ) -> None:
        # CAUTION: an empty root, such as S3 returns for us-east-1, leaves the member
        # unset, matching the model's documentation of that value as null.
        if self._text:
            consumer(self._member, self._root)


@dataclass(frozen=True)
class _XMLErrorCodec(Codec):
    """Reads an error's members from inside its restXml wrapper elements."""

    codec: "XMLCodec"
    wrapper_elements: tuple[str, ...]
    root: Element

    @property
    def media_type(self) -> str:
        return self.codec.media_type

    def create_serializer(self, sink: BytesWriter) -> ShapeSerializer:
        return self.codec.create_serializer(sink)

    def create_deserializer(self, source: bytes | BytesReader) -> ShapeDeserializer:
        return self.codec.create_deserializer_from_element(
            self.root, wrapper_elements=self.wrapper_elements
        )
