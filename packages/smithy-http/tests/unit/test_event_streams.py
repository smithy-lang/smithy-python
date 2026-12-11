#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Output event streams for sync clients over the RPC protocols (rpcv2Cbor).

Sync clients only receive event streams. The RPC protocols carry the operation output
as an ``initial-response`` event at the head of the stream, which deserialization
peels off before the event receiver continues from the same reader.
"""

from io import BytesIO
from typing import Any

import pytest
from smithy_core import URI
from smithy_core.aio.types import AsyncBytesReader
from smithy_core.deserializers import ShapeDeserializer
from smithy_core.documents import TypeRegistry
from smithy_core.exceptions import UnsupportedStreamError
from smithy_core.interfaces import EventStreamClientProtocol, ProtocolSettings
from smithy_core.interfaces.eventstream import EventReceiver
from smithy_core.prelude import STRING
from smithy_core.program import run_program
from smithy_core.schemas import APIOperation, Schema
from smithy_core.serializers import ShapeSerializer
from smithy_core.shapes import ShapeID, ShapeType
from smithy_core.traits import RequiredTrait, StreamingTrait
from smithy_core.types import TypedProperties
from smithy_core.utils import read_streaming_blob
from smithy_http import Fields, HTTPRequest, HTTPResponse, tuples_to_fields
from smithy_http.protocols import RpcV2CborClientProtocol

pytest.importorskip("smithy_cbor")

from smithy_aws_event_stream import AWSEventReceiver
from smithy_aws_event_stream.events import EventMessage
from smithy_aws_event_stream.exceptions import MissingInitialResponse
from smithy_cbor import CBORCodec

_CODEC = CBORCodec()

_MESSAGE_EVENT = Schema.collection(
    id=ShapeID("smithy.example#MessageEvent"),
    members={"body": {"target": STRING}},
)

_EVENT_STREAM = Schema.collection(
    id=ShapeID("smithy.example#EventStream"),
    shape_type=ShapeType.UNION,
    traits=[StreamingTrait()],
    members={"message": {"target": _MESSAGE_EVENT}},
)

_STREAM_IO_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#StreamOpIO"),
    members={
        "message": {"target": STRING},
        "stream": {"target": _EVENT_STREAM},
    },
)

_PLAIN_IO_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#PlainIO"),
    members={"message": {"target": STRING}},
)

# A non-stream member that is @required with no default, so an absent
# initial-response cannot be filled by defaults and must raise.
_REQUIRED_OUTPUT_IO_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#RequiredOutputIO"),
    members={
        "message": {"target": STRING, "traits": [RequiredTrait()]},
        "stream": {"target": _EVENT_STREAM},
    },
)

# Only the event stream member is @required, and the stream itself carries it.
_REQUIRED_STREAM_IO_SCHEMA = Schema.collection(
    id=ShapeID("smithy.example#RequiredStreamIO"),
    members={"stream": {"target": _EVENT_STREAM, "traits": [RequiredTrait()]}},
)


class InitialMessage:
    """The operation input/output; ``message`` is the initial payload."""

    def __init__(self, message: str | None = None) -> None:
        self.message = message

    def serialize(self, serializer: ShapeSerializer) -> None:
        with serializer.begin_struct(_STREAM_IO_SCHEMA) as s:
            if self.message is not None:
                s.write_string(_STREAM_IO_SCHEMA.members["message"], self.message)

    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> "InitialMessage":
        instance = cls()

        def _consume(schema: Schema, de: ShapeDeserializer) -> None:
            if schema.expect_member_name() == "message":
                instance.message = de.read_string(schema)

        deserializer.read_struct(_STREAM_IO_SCHEMA, _consume)
        return instance


class _MessageEvent:
    def __init__(self, body: str | None = None) -> None:
        self.body = body

    def serialize(self, serializer: ShapeSerializer) -> None:
        with serializer.begin_struct(_MESSAGE_EVENT) as s:
            if self.body is not None:
                s.write_string(_MESSAGE_EVENT.members["body"], self.body)

    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> "_MessageEvent":
        instance = cls()

        def _consume(schema: Schema, de: ShapeDeserializer) -> None:
            instance.body = de.read_string(_MESSAGE_EVENT.members["body"])

        deserializer.read_struct(_MESSAGE_EVENT, _consume)
        return instance


class _StubRegistry:
    def build(self, name: str) -> type:
        return InitialMessage


def _operation(
    input_schema: Schema = _PLAIN_IO_SCHEMA,
    output_schema: Schema = _STREAM_IO_SCHEMA,
) -> APIOperation[Any, Any]:
    return APIOperation(
        static_schema=(
            ShapeType.OPERATION.value,
            "smithy.example",
            "StreamOp",
            {},
            input_schema,
            output_schema,
            (),
        ),
        model_registry=_StubRegistry(),
        effective_auth_schemes=[],
    )


def _message_event_deserializer(deserializer: ShapeDeserializer) -> _MessageEvent:
    result: _MessageEvent | None = None

    def _consume(schema: Schema, de: ShapeDeserializer) -> None:
        nonlocal result
        if schema.expect_member_index() == 0:
            result = _MessageEvent.deserialize(de)

    deserializer.read_struct(_EVENT_STREAM, _consume)
    if result is None:
        raise AssertionError("expected a message event")
    return result


def _protocol() -> RpcV2CborClientProtocol:
    return RpcV2CborClientProtocol(
        ProtocolSettings(
            namespace="smithy.example",
            service_target="StreamService",
            service_schema=Schema.collection(
                id=ShapeID("smithy.example#StreamService"),
                shape_type=ShapeType.SERVICE,
            ),
        )
    )


def _request() -> HTTPRequest:
    return HTTPRequest(
        destination=URI(host="example.com"), method="POST", fields=Fields()
    )


def _frame(event_type: str, payload: bytes) -> bytes:
    return EventMessage(
        headers={
            ":message-type": "event",
            ":event-type": event_type,
            ":content-type": "application/cbor",
        },
        payload=payload,
    ).encode()


def _initial(message: str) -> bytes:
    return _frame(
        "initial-response", _CODEC.serialize(shape=InitialMessage(message=message))
    )


def _event(body: str) -> bytes:
    return _frame("message", _CODEC.serialize(shape=_MessageEvent(body)))


def _response(body: Any) -> HTTPResponse:
    return HTTPResponse(
        status=200,
        fields=tuples_to_fields([("smithy-protocol", "rpc-v2-cbor")]),
        body=body,
    )


def _deserialize(
    operation: APIOperation[Any, Any], response: HTTPResponse, context: TypedProperties
) -> Any:
    return run_program(
        _protocol().deserialize_response_program(
            operation=operation,
            request=_request(),
            response=response,
            error_registry=TypeRegistry({}),
            context=context,
            read_body=read_streaming_blob,
        )
    )


def _receive_all(
    operation: APIOperation[Any, Any], response: HTTPResponse, context: TypedProperties
) -> list[str | None]:
    receiver: EventReceiver[_MessageEvent] = _protocol().create_event_receiver(
        operation=operation,
        request=_request(),
        response=response,
        event_type=Any,
        event_deserializer=_message_event_deserializer,
        context=context,
    )
    assert isinstance(receiver, AWSEventReceiver)
    with receiver:
        return [event.body for event in receiver]


def test_sync_protocols_receive_event_streams() -> None:
    assert isinstance(_protocol(), EventStreamClientProtocol)


def test_deserialize_response_peels_initial_response_then_streams() -> None:
    operation = _operation()
    body = BytesIO(_initial("the initial response") + _event("one") + _event("two"))
    response = _response(body)
    context = TypedProperties()

    output = _deserialize(operation, response, context)

    assert isinstance(output, InitialMessage)
    assert output.message == "the initial response"
    assert _receive_all(operation, response, context) == ["one", "two"]
    assert body.closed


def test_first_event_is_replayed_without_initial_response() -> None:
    operation = _operation()
    response = _response(_event("one") + _event("two"))
    context = TypedProperties()

    output = _deserialize(operation, response, context)

    assert isinstance(output, InitialMessage)
    assert output.message is None
    assert _receive_all(operation, response, context) == ["one", "two"]


def test_empty_stream_defaults_output() -> None:
    operation = _operation()
    response = _response(b"")
    context = TypedProperties()

    output = _deserialize(operation, response, context)

    assert isinstance(output, InitialMessage)
    assert output.message is None
    assert _receive_all(operation, response, context) == []


def test_missing_initial_response_raises_when_required_member_has_no_default() -> None:
    with pytest.raises(MissingInitialResponse):
        _deserialize(
            _operation(output_schema=_REQUIRED_OUTPUT_IO_SCHEMA),
            _response(_event("one")),
            TypedProperties(),
        )


def test_required_stream_member_does_not_need_initial_response() -> None:
    # The stream carries its own member, so only the event arrives.
    operation = _operation(output_schema=_REQUIRED_STREAM_IO_SCHEMA)
    response = _response(_event("one"))
    context = TypedProperties()

    _deserialize(operation, response, context)

    assert _receive_all(operation, response, context) == ["one"]


def test_receiver_rejects_async_body() -> None:
    with pytest.raises(UnsupportedStreamError):
        _protocol().create_event_receiver(
            operation=_operation(),
            request=_request(),
            response=_response(AsyncBytesReader(_event("one"))),
            event_type=Any,
            event_deserializer=_message_event_deserializer,
            context=TypedProperties(),
        )


def test_input_event_stream_is_unsupported() -> None:
    with pytest.raises(UnsupportedStreamError, match="Input event streams"):
        _protocol().serialize_request(
            operation=_operation(input_schema=_STREAM_IO_SCHEMA),
            input=InitialMessage(message="hello"),
            endpoint=URI(host="example.com"),
            context=TypedProperties(),
        )
