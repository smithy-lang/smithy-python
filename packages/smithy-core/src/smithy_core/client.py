#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import logging
import sys
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Self

from ._client import OPERATION
from ._client import ClientBase as _ClientBase
from ._pipeline import RequestPipelineBase, is_retryable
from .deserializers import DeserializeableShape, ShapeDeserializer
from .eventstream import OutputEventStream
from .exceptions import ResourceLifecycleError, UnsupportedStreamError
from .interceptors import Interceptor, RequestContext
from .interfaces import (
    ClientProtocol,
    ClientTransport,
    EndpointResolver,
    EventStreamClientProtocol,
    TypedProperties,
)
from .interfaces.auth import AuthScheme, AuthSchemeResolver
from .interfaces.retries import RetryStrategy
from .program import run_program
from .schemas import APIOperation
from .serializers import SerializeableShape
from .shapes import ShapeID
from .types import PropertyKey
from .utils import read_streaming_blob

if TYPE_CHECKING:
    from typing_extensions import TypeForm

if sys.version_info >= (3, 12):
    from typing import TypeVar
else:
    from typing_extensions import TypeVar


__all__ = ["AUTH_SCHEME", "OPERATION", "Client", "ClientCall", "RequestPipeline"]

_C = TypeVar("_C", infer_variance=True)
_I = TypeVar("_I", bound=SerializeableShape, infer_variance=True)
_O = TypeVar("_O", bound=DeserializeableShape, infer_variance=True)
_OE = TypeVar("_OE", bound=DeserializeableShape)
_TRequest = TypeVar("_TRequest", infer_variance=True)
_TResponse = TypeVar("_TResponse", infer_variance=True)


AUTH_SCHEME = PropertyKey(key="auth_scheme", value_type=AuthScheme[Any, Any, Any, Any])
"""Property key for the auth scheme selected for the call."""


@dataclass(kw_only=True, frozen=True)
class ClientCall(Generic[_I, _O]):
    """A data class containing all the initial information about an operation
    invocation."""

    input: _I
    """The input of the operation."""

    operation: APIOperation[_I, _O] = field(repr=False)
    """The schema of the operation."""

    context: TypedProperties
    """The initial context of the operation."""

    interceptor: Interceptor[_I, _O, Any, Any]
    """The interceptor to use in the course of the operation invocation.

    This SHOULD be an InterceptorChain.
    """

    auth_scheme_resolver: AuthSchemeResolver
    """The auth scheme resolver for the operation."""

    supported_auth_schemes: dict[ShapeID, Any]
    """The supported auth schemes for the operation, sync or async to match the
    pipeline."""

    endpoint_resolver: EndpointResolver | Any
    """The endpoint resolver for the operation. Async clients also accept an
    ``AsyncEndpointResolver``."""

    retry_strategy: RetryStrategy
    """The retry strategy to use for the operation."""

    retry_scope: str | None = None
    """The retry scope for the operation."""

    auth_scheme_preference: Sequence[str] = ()
    """Auth scheme names, such as ``sigv4``, to try first, in order."""

    def retryable(self) -> bool:
        """Whether the operation can be retried.

        Operations with an input event stream are never retried. A request for any
        other operation is retried only if its body can be rewound to where it started.
        """
        return is_retryable(self.operation)


class RequestPipeline(
    RequestPipelineBase[_TRequest, _TResponse], Generic[_TRequest, _TResponse]
):
    """Invokes client operations synchronously."""

    protocol: ClientProtocol[_TRequest, _TResponse]
    """The protocol to use to serialize the request and deserialize the response."""

    transport: ClientTransport[_TRequest, _TResponse]
    """The transport to use to send the request and receive the response."""

    _logger: ClassVar[logging.Logger] = logging.getLogger("smithy_core.client")

    def __init__(
        self,
        protocol: ClientProtocol[_TRequest, _TResponse],
        transport: ClientTransport[_TRequest, _TResponse],
    ) -> None:
        self.protocol = protocol
        self.transport = transport

    def __call__(self, call: ClientCall[_I, _O], /) -> _O:
        """Invoke an operation synchronously.

        :param call: The operation to invoke and associated context.
        """
        output, _ = run_program(self._execute(call, None))
        return output

    def output_stream(
        self,
        call: ClientCall[_I, _O],
        event_type: "TypeForm[_OE]",
        event_deserializer: Callable[[ShapeDeserializer], _OE],
        /,
    ) -> OutputEventStream[_OE, _O]:
        """Invoke an output stream operation synchronously.

        :param call: The operation to invoke and associated context.
        :param event_type: The event type to receive in the output stream.
        :param event_deserializer: The method used to deserialize events.
        """
        protocol = self._event_stream_protocol()
        output, output_context = run_program(self._execute(call, None))
        try:
            output_stream = protocol.create_event_receiver(
                operation=call.operation,
                request=output_context.transport_request,
                response=output_context.transport_response,
                event_type=event_type,
                event_deserializer=event_deserializer,
                context=output_context.properties,
            )
        except Exception:
            # The caller never gets the stream, so release its response now rather
            # than holding the connection until it's garbage collected.
            run_program(self._release_response(output_context.transport_response))
            raise
        return OutputEventStream(output_stream=output_stream, output=output)

    def _event_stream_protocol(
        self,
    ) -> EventStreamClientProtocol[_TRequest, _TResponse]:
        if not isinstance(self.protocol, EventStreamClientProtocol):
            raise UnsupportedStreamError(
                f"The configured protocol ({type(self.protocol).__name__}) does not "
                "support event streams."
            )
        return self.protocol  # type: ignore[reportUnknownVariableType]

    def _read_body(self, body: Any) -> bytes:
        return read_streaming_blob(body)

    def _sleep(self, delay: float) -> None:
        time.sleep(delay)

    def _transmit(
        self, request_context: RequestContext[Any, _TRequest], request_future: None
    ) -> _TResponse:
        return self.transport.send(request_context.transport_request)


class Client(_ClientBase[_C], Generic[_C]):
    """Shared sync client machinery: lifecycle, setup gating, and call dispatch.

    Generated clients subclass this with their config type and supply
    ``_new_config``, plus ``_post_setup`` when setup needs more than plugins.
    """

    _pipeline_type = RequestPipeline
    _call_type = ClientCall

    def __init__(
        self,
        config: _C | None = None,
        plugins: list[Callable[[_C], None]] | None = None,
        **inputs: Any,
    ) -> None:
        super().__init__(config, plugins, **inputs)
        self._derive_lock = threading.Lock()

    def __enter__(self) -> Self:
        if self._closed:
            raise ResourceLifecycleError("Cannot enter a client that has been closed.")
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close this client and any resources held by its transport."""
        if self._closed:
            return
        with self._derive_lock:
            run_program(self._close())

    def _ensure_setup(self) -> _C:
        if not self._setup_done:
            with self._derive_lock:
                return run_program(self._setup())
        return self._config

    def _invoke(
        self,
        input: _I | dict[str, Any] | None,
        operation: APIOperation[_I, _O],
        default_plugins: list[Callable[[_C], None]],
        plugins: list[Callable[[_C], None]] | None,
    ) -> _O:
        pipeline, call = self._prepare_call(input, operation, default_plugins, plugins)
        return pipeline(call)

    def _prepare_call(
        self,
        input: _I | dict[str, Any] | None,
        operation: APIOperation[_I, _O],
        default_plugins: list[Callable[[_C], None]],
        plugins: list[Callable[[_C], None]] | None,
    ) -> tuple[RequestPipeline[Any, Any], ClientCall[_I, _O]]:
        model = self._build_input(input, operation)
        self._raise_if_closed()
        config = self._ensure_setup()
        return run_program(
            self._prepare(config, model, operation, default_plugins, plugins)
        )
