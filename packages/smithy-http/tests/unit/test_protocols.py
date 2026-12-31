#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0

import gzip
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Self

import pytest
from smithy_core import URI
from smithy_core.codecs import Codec
from smithy_core.deserializers import ShapeDeserializer
from smithy_core.documents import TypeRegistry
from smithy_core.endpoints import ENDPOINT_HEADERS, Endpoint
from smithy_core.exceptions import CallError, ModeledError
from smithy_core.interfaces import TypedProperties as TypedPropertiesInterface
from smithy_core.interfaces import URI as URIInterface
from smithy_core.program import Program, run_program
from smithy_core.schemas import APIOperation, Schema
from smithy_core.serializers import ShapeSerializer
from smithy_core.shapes import ShapeID, ShapeType
from smithy_core.traits import HTTPPayloadTrait, StreamingTrait
from smithy_core.types import TypedProperties
from smithy_core.utils import read_streaming_blob
from smithy_http import Field, Fields, HTTPRequest, HTTPResponse
from smithy_http.interfaces import HTTPErrorIdentifier
from smithy_http.interfaces import HTTPRequest as HTTPRequestInterface
from smithy_http.interfaces import HTTPResponse as HTTPResponseInterface
from smithy_http.protocols import HttpBindingClientProtocol, HttpClientProtocol
from smithy_json import JSONCodec


class MockProtocol(HttpClientProtocol):
    _id = ShapeID("ns.foo#bar")

    @property
    def id(self) -> ShapeID:
        return self._id

    def serialize_request(
        self,
        *,
        operation: APIOperation[Any, Any],
        input: Any,
        endpoint: URIInterface,
        context: TypedPropertiesInterface,
    ) -> HTTPRequestInterface:
        raise Exception("This is only for tests.")

    def deserialize_response_program(self, **kwargs: Any) -> Program[Any]:
        raise Exception("This is only for tests.")


class MockBindingProtocol(HttpBindingClientProtocol):
    _id = ShapeID("ns.foo#binding")
    _codec = JSONCodec()
    _error_identifier = HTTPErrorIdentifier()

    @property
    def id(self) -> ShapeID:
        return self._id

    @property
    def payload_codec(self) -> Codec:
        return self._codec

    @property
    def content_type(self) -> str:
        return "application/json"

    @property
    def error_identifier(self) -> HTTPErrorIdentifier:
        return self._error_identifier


class LegacyInput:
    SCHEMA = Schema.collection(id=ShapeID("ns.foo#LegacyInput"))

    def __init__(self) -> None:
        self.serialize_called = False

    def serialize(self, serializer: ShapeSerializer) -> None:
        self.serialize_called = True
        with serializer.begin_struct(self.SCHEMA):
            pass


class StructInput:
    SCHEMA = Schema.collection(id=ShapeID("ns.foo#StructInput"))

    def __init__(self) -> None:
        self.serialize_members_called = False

    def serialize(self, serializer: ShapeSerializer) -> None:
        raise AssertionError("The structure fast path must not call serialize().")

    def serialize_members(self, serializer: ShapeSerializer) -> None:
        self.serialize_members_called = True


class MockOutput:
    SCHEMA = Schema.collection(id=ShapeID("ns.foo#MockOutput"))

    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> Self:
        return cls()


class StreamingOutput(MockOutput):
    SCHEMA = Schema.collection(
        id=ShapeID("ns.foo#StreamingOutput"),
        members={
            "payload": {
                "target": Schema(
                    id=ShapeID("ns.foo#StreamingBlob"),
                    shape_type=ShapeType.BLOB,
                    traits=[StreamingTrait()],
                ),
                "traits": [HTTPPayloadTrait()],
            }
        },
    )


class _StubRegistry:
    def __init__(self, classes: dict[str, type]) -> None:
        self._classes = classes

    def build(self, name: str) -> type:
        return self._classes[name]


_STUB_REGISTRY = _StubRegistry(
    {
        "LegacyInput": LegacyInput,
        "StructInput": StructInput,
        "MockOutput": MockOutput,
        "StreamingOutput": StreamingOutput,
    }
)


def test_http_binding_protocol_falls_back_to_legacy_serialize() -> None:
    operation: APIOperation[Any, Any] = APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "ns.foo",
            "LegacyOperation",
            {"smithy.api#http": {"method": "POST", "code": 200, "uri": "/legacy"}},
            LegacyInput.SCHEMA,
            MockOutput.SCHEMA,
            (),
        ),
        model_registry=_STUB_REGISTRY,
        effective_auth_schemes=[],
    )
    input = LegacyInput()

    request = MockBindingProtocol().serialize_request(
        operation=operation,
        input=input,
        endpoint=URI(host="example.com"),
        context=TypedProperties(),
    )

    assert input.serialize_called
    assert request.method == "POST"
    assert request.destination.path == "/legacy"


def test_http_binding_protocol_uses_structure_fast_path() -> None:
    operation: APIOperation[Any, Any] = APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "ns.foo",
            "StructOperation",
            {"smithy.api#http": {"method": "POST", "code": 200, "uri": "/structure"}},
            StructInput.SCHEMA,
            MockOutput.SCHEMA,
            (),
        ),
        model_registry=_STUB_REGISTRY,
        effective_auth_schemes=[],
    )
    input = StructInput()

    request = MockBindingProtocol().serialize_request(
        operation=operation,
        input=input,
        endpoint=URI(host="example.com"),
        context=TypedProperties(),
    )

    assert input.serialize_members_called
    assert request.method == "POST"
    assert request.destination.path == "/structure"


@pytest.mark.parametrize(
    ("output", "expected_reads"),
    [(MockOutput, 1), (StreamingOutput, 0)],
)
def test_deserialize_response_uses_cached_streaming_member(
    monkeypatch: pytest.MonkeyPatch,
    output: type[MockOutput],
    expected_reads: int,
) -> None:
    def fail_if_scanned(_: APIOperation[Any, Any]) -> None:
        pytest.fail("output_stream_member should not be scanned")

    monkeypatch.setattr(
        APIOperation,
        "output_stream_member",
        property(fail_if_scanned),
    )
    operation: APIOperation[Any, Any] = APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "ns.foo",
            "DeserializeOperation",
            {"smithy.api#http": {"method": "GET", "code": 200, "uri": "/"}},
            LegacyInput.SCHEMA,
            output.SCHEMA,
            (),
        ),
        model_registry=_STUB_REGISTRY,
        effective_auth_schemes=[],
    )
    request = HTTPRequest(
        destination=URI(host="example.com"),
        method="GET",
        fields=Fields(),
    )
    response = HTTPResponse(body=b"{}", status=200, fields=Fields())
    reads: list[Any] = []

    def read_body(body: Any) -> bytes:
        reads.append(body)
        return body

    run_program(
        MockBindingProtocol().deserialize_response_program(
            operation=operation,
            request=request,
            response=response,
            error_registry=TypeRegistry({}),
            context=TypedProperties(),
            read_body=read_body,
        )
    )

    assert len(reads) == expected_reads


@pytest.mark.parametrize(
    "request_uri,endpoint_uri,expected",
    [
        (
            URI(host="com.example", path="/foo"),
            URI(host="com.example", path="/bar"),
            URI(host="com.example", path="/bar/foo"),
        ),
        (
            URI(host="com.example"),
            URI(host="com.example", path="/bar"),
            URI(host="com.example", path="/bar"),
        ),
        (
            URI(host="com.example", path="/foo"),
            URI(host="com.example"),
            URI(host="com.example", path="/foo"),
        ),
        (
            URI(host="com.example", scheme="http"),
            URI(host="com.example", scheme="https"),
            URI(host="com.example", scheme="https"),
        ),
        (
            URI(host="com.example", username="name", password="password"),
            URI(host="com.example", username="othername", password="otherpassword"),
            URI(host="com.example", username="othername", password="otherpassword"),
        ),
        (
            URI(host="com.example", username="name", password="password"),
            URI(host="com.example"),
            URI(host="com.example", username="name", password="password"),
        ),
        (
            URI(host="com.example", port=8080),
            URI(host="com.example", port=8000),
            URI(host="com.example", port=8000),
        ),
        (
            URI(host="com.example", port=8080),
            URI(host="com.example"),
            URI(host="com.example", port=8080),
        ),
        (
            URI(host="com.example", query="foo=bar"),
            URI(host="com.example"),
            URI(host="com.example", query="foo=bar"),
        ),
        (
            URI(host="com.example"),
            URI(host="com.example", query="spam"),
            URI(host="com.example", query="spam"),
        ),
        (
            URI(host="com.example", query="foo=bar"),
            URI(host="com.example", query="spam"),
            URI(host="com.example", query="spam&foo=bar"),
        ),
        (
            URI(host="com.example", fragment="header"),
            URI(host="com.example", fragment="footer"),
            URI(host="com.example", fragment="footer"),
        ),
        (
            URI(host="com.example"),
            URI(host="com.example", fragment="footer"),
            URI(host="com.example", fragment="footer"),
        ),
        (
            URI(host="com.example", fragment="header"),
            URI(host="com.example"),
            URI(host="com.example", fragment="header"),
        ),
        (
            URI(host="foo."),
            URI(host="com.example"),
            URI(host="com.example"),
        ),
        (
            URI(host="."),
            URI(host="com.example"),
            URI(host="com.example"),
        ),
    ],
)
def test_http_protocol_joins_uris(
    request_uri: URI, endpoint_uri: URI, expected: URI
) -> None:
    protocol = MockProtocol()
    request = HTTPRequest(
        destination=request_uri,
        method="GET",
        fields=Fields(),
    )
    endpoint = Endpoint(uri=endpoint_uri)
    updated_request = protocol.set_service_endpoint(request=request, endpoint=endpoint)
    actual = updated_request.destination
    assert actual == expected


def test_http_protocol_applies_endpoint_headers() -> None:
    protocol = MockProtocol()
    request = HTTPRequest(
        destination=URI(host="com.example"),
        method="GET",
        fields=Fields(
            [
                Field(name="x-amz-account-id", values=["111111111111"]),
                Field(name="x-other", values=["kept"]),
            ]
        ),
    )
    properties = TypedProperties()
    properties[ENDPOINT_HEADERS] = {
        "x-amz-account-id": ("123456789012",),
        "x-amz-outpost-id": ("op-01ac5d28a6a232904",),
    }
    endpoint = Endpoint(uri=URI(host="com.example"), properties=properties)

    for _ in range(2):
        request = protocol.set_service_endpoint(request=request, endpoint=endpoint)

    assert request.fields == Fields(
        [
            Field(name="x-amz-account-id", values=["123456789012"]),
            Field(name="x-other", values=["kept"]),
            Field(name="x-amz-outpost-id", values=["op-01ac5d28a6a232904"]),
        ]
    )


def test_extract_response_metadata_reports_only_the_status_code() -> None:
    # Request Ids are not an HTTP concept. The base HTTP layer must not read
    # request IDs even when an AWS-style header is present; that knowledge
    # belongs in smithy-aws-core.
    response = HTTPResponse(
        status=429,
        fields=Fields([Field(name="x-amzn-requestid", values=["rid"])]),
    )

    metadata = MockProtocol().extract_response_metadata(
        response=response, context=TypedProperties()
    )

    assert metadata.http_status_code == 429
    assert metadata.request_id is None
    assert metadata.extended_request_id is None


_MODELED_ERROR_ID = ShapeID("ns.foo#ModeledError")


class _ModeledErrorIdentifier(HTTPErrorIdentifier):
    def identify(
        self,
        *,
        operation: APIOperation[Any, Any],
        response: HTTPResponseInterface,
    ) -> ShapeID | None:
        return _MODELED_ERROR_ID


class _ModeledErrorProtocol(MockBindingProtocol):
    _error_identifier = _ModeledErrorIdentifier()


class _ModeledError(ModeledError):
    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> Self:
        return cls("modeled error")


@dataclass(kw_only=True)
class _NotRetrySafeError(ModeledError):
    is_retry_safe: bool | None = False

    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> Self:
        return cls("not retry safe")


def _deserialize_error(
    protocol: HttpBindingClientProtocol, status: int, error_registry: TypeRegistry
) -> CallError:
    operation: APIOperation[Any, Any] = APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "ns.foo",
            "FailingOperation",
            {"smithy.api#http": {"method": "GET", "code": 200, "uri": "/"}},
            LegacyInput.SCHEMA,
            MockOutput.SCHEMA,
            (),
        ),
        model_registry=_STUB_REGISTRY,
        effective_auth_schemes=[],
    )
    with pytest.raises(CallError) as exc_info:
        run_program(
            protocol.deserialize_response_program(
                operation=operation,
                request=HTTPRequest(
                    destination=URI(host="example.com"),
                    method="GET",
                    fields=Fields(),
                ),
                response=HTTPResponse(body=b"", status=status, fields=Fields()),
                error_registry=error_registry,
                context=TypedProperties(),
                read_body=lambda body: body,
            )
        )
    return exc_info.value


@pytest.mark.parametrize(
    "status, error_shape, expected",
    [
        (500, _ModeledError, True),
        (400, _ModeledError, None),
        (503, _NotRetrySafeError, False),
    ],
)
def test_http_binding_modeled_error_retry_safety(
    status: int,
    error_shape: type[_ModeledError | _NotRetrySafeError],
    expected: bool | None,
) -> None:
    error = _deserialize_error(
        _ModeledErrorProtocol(), status, TypeRegistry({_MODELED_ERROR_ID: error_shape})
    )

    assert isinstance(error, error_shape)
    assert error.is_retry_safe is expected


def test_http_binding_error_reports_its_code() -> None:
    error = _deserialize_error(
        _ModeledErrorProtocol(), 400, TypeRegistry({_MODELED_ERROR_ID: _ModeledError})
    )

    assert error.response_metadata.error_code == "ModeledError"


def test_http_binding_compresses_absent_optional_payload_as_empty() -> None:
    class OptionalPayloadInput:
        SCHEMA = Schema.collection(
            id=ShapeID("ns.foo#OptionalPayloadInput"),
            members={
                "payload": {
                    "target": Schema(
                        id=ShapeID("ns.foo#Payload"), shape_type=ShapeType.BLOB
                    ),
                    "traits": [HTTPPayloadTrait()],
                }
            },
        )

        def serialize(self, serializer: ShapeSerializer) -> None:
            serializer.write_struct(self.SCHEMA, self)

        def serialize_members(self, serializer: ShapeSerializer) -> None:
            pass

    operation: APIOperation[Any, Any] = APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "ns.foo",
            "OptionalPayloadOperation",
            {
                "smithy.api#http": {"method": "POST", "code": 200, "uri": "/"},
                "smithy.api#requestCompression": {"encodings": ["gzip"]},
            },
            OptionalPayloadInput.SCHEMA,
            MockOutput.SCHEMA,
            (),
        ),
        model_registry=_StubRegistry(
            {"OptionalPayloadInput": OptionalPayloadInput, "MockOutput": MockOutput}
        ),
        effective_auth_schemes=[],
    )
    request = MockBindingProtocol().serialize_request(
        operation=operation,
        input=OptionalPayloadInput(),
        endpoint=URI(host="example.com"),
        context=TypedProperties(
            {"config": SimpleNamespace(request_min_compression_size_bytes=0)}
        ),
    )
    assert request.fields["Content-Encoding"].as_string() == "gzip"
    wire = read_streaming_blob(request.body)
    assert gzip.decompress(wire) == b""
    assert int(request.fields["Content-Length"].as_string()) == len(wire)


def test_http_binding_protocol_compresses_modeled_request() -> None:
    operation: APIOperation[Any, Any] = APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "ns.foo",
            "CompressedOperation",
            {
                "smithy.api#http": {
                    "method": "POST",
                    "code": 200,
                    "uri": "/compressed",
                },
                "smithy.api#requestCompression": {"encodings": ["gzip"]},
            },
            StructInput.SCHEMA,
            MockOutput.SCHEMA,
            (),
        ),
        model_registry=_STUB_REGISTRY,
        effective_auth_schemes=[],
    )
    config = SimpleNamespace(
        disable_request_compression=False,
        request_min_compression_size_bytes=0,
    )
    request = MockBindingProtocol().serialize_request(
        operation=operation,
        input=StructInput(),
        endpoint=URI(host="example.com"),
        context=TypedProperties({"config": config}),
    )
    assert request.fields["Content-Encoding"].as_string() == "gzip"
    wire_body = read_streaming_blob(request.body)
    assert gzip.decompress(wire_body) == b""
    assert int(request.fields["Content-Length"].as_string()) == len(wire_body)
