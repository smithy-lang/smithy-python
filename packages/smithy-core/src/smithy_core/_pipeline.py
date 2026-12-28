#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""The request pipeline shared by the sync and async clients.

Every step is a :py:data:`~smithy_core.program.Program`, so the sync pipeline and the
async pipeline run identical logic and differ only in how effects are driven and in
the few hooks below.
"""

import logging
import uuid
from collections.abc import Mapping, Sequence
from copy import copy
from dataclasses import fields, replace
from functools import partial
from typing import Any, ClassVar, Protocol

from . import URI
from .auth import RESOLVED_IDENTITY, AuthParams, EndpointAuthResolver
from .auth import AuthOption as _AuthOption
from .deserializers import DeserializeableShape
from .endpoints import (
    HOST_PREFIX,
    RESOLVED_ENDPOINT,
    EndpointAuthScheme,
    EndpointResolverParams,
)
from .endpoints import Endpoint as _Endpoint
from .endpoints._standard_library import (
    _is_valid_host_label,  # pyright: ignore[reportPrivateUsage]
)
from .exceptions import (
    ClientTransportError,
    EndpointResolutionError,
    MissingDependencyError,
    RetryError,
    SmithyError,
    UnsupportedAuthSchemeError,
)
from .interceptors import (
    InputContext,
    Interceptor,
    OutputContext,
    RequestContext,
    ResponseContext,
)
from .interfaces import Endpoint, TypedProperties
from .interfaces.auth import AuthOption, AuthSchemeResolver
from .program import Program
from .response import ResponseMetadata
from .retries import AdaptiveRetryStrategy
from .schemas import APIOperation
from .serializers import SerializeableShape
from .shapes import ShapeID, ShapeType
from .types import PropertyKey

__all__ = ["AUTH_SCHEME", "CallLike", "RequestPipelineBase", "is_retryable"]

AUTH_SCHEME = PropertyKey(key="auth_scheme", value_type=object)
"""The auth scheme selected for a call. Exposed with a mode-specific type by each
client module."""

_UNRESOLVED = URI(host="", path="/")


class CallLike[I: SerializeableShape, O: DeserializeableShape](Protocol):
    """The fields of a client call that the shared pipeline reads."""

    @property
    def input(self) -> I: ...
    @property
    def operation(self) -> APIOperation[I, O]: ...
    @property
    def context(self) -> TypedProperties: ...
    @property
    def interceptor(self) -> Interceptor[I, O, Any, Any]: ...
    @property
    def auth_scheme_resolver(self) -> AuthSchemeResolver: ...
    @property
    def supported_auth_schemes(self) -> Mapping[ShapeID, Any]: ...
    @property
    def endpoint_resolver(self) -> Any: ...
    @property
    def retry_strategy(self) -> Any: ...
    @property
    def retry_scope(self) -> str | None: ...
    @property
    def auth_scheme_preference(self) -> Sequence[str]: ...
    def retryable(self) -> bool: ...


def is_retryable(operation: APIOperation[Any, Any]) -> bool:
    """Whether an operation can be retried.

    Operations with an input event stream are never retried. A request for any other
    operation is retried only if its body can be rewound to where it started.
    """
    member = operation.input_stream_member
    return member is None or member.shape_type is not ShapeType.UNION


class RequestPipelineBase[TRequest, TResponse]:
    """Mode-neutral request pipeline.

    Subclasses supply the protocol and transport and implement the hooks that
    differ between sync and async execution.
    """

    protocol: Any
    transport: Any

    _logger: ClassVar[logging.Logger]

    def _read_body(self, body: Any) -> Any:
        """Effect: read a whole response body into bytes."""
        raise NotImplementedError

    def _sleep(self, delay: float) -> Any:
        """Effect: wait ``delay`` seconds."""
        raise NotImplementedError

    def _transmit(
        self, request_context: RequestContext[Any, TRequest], request_future: Any
    ) -> Any:
        """Effect: send a request over the transport."""
        raise NotImplementedError

    def _fail_request_future(self, request_future: Any, error: Exception) -> None:
        """Report a failure that happened before the request was sent."""

    def _execute[I: SerializeableShape, O: DeserializeableShape](
        self, call: CallLike[I, O], request_future: Any
    ) -> Program[tuple[O, OutputContext[I, O, TRequest, TResponse]]]:
        self._logger.debug(
            'Making request for operation "%s" with parameters: %s',
            call.operation.schema.id.name,
            call.input,
        )
        output_context = yield from self._handle_execution(call, request_future)
        output_context = self._finalize_execution(call, output_context)
        if isinstance(output_context.response, Exception):
            # A success turned into an error by an interceptor leaves its body open.
            yield from self._release_response(output_context.transport_response)

        self._attach_response_metadata(output_context)

        if isinstance(output_context.response, Exception):
            e = output_context.response
            if not isinstance(e, SmithyError):
                raise SmithyError(e) from e
            raise e

        return output_context.response, output_context  # type: ignore

    def _attach_response_metadata[I: SerializeableShape, O: DeserializeableShape](
        self,
        output_context: OutputContext[I, O, TRequest | None, TResponse | None],
    ) -> None:
        """Attach metadata about the transport response to the result or error.

        This runs for successes and failures alike, so that request identifiers
        stay available to callers for debugging. The extracted values are merged
        into the result's existing metadata, which keeps the code a protocol set on
        an error. Results that do not carry the attribute are left untouched, as
        are cases where no response was received at all.
        """
        result = output_context.response
        transport_response = output_context.transport_response

        # Only reachable for errors raised before a response arrived, such as a
        # connection timeout. The default empty metadata is left in place, where
        # a null status code records that nothing came back.
        if transport_response is None:
            return

        if not hasattr(result, "response_metadata"):
            return

        try:
            extracted = self.protocol.extract_response_metadata(
                response=transport_response,
                context=output_context.properties,
            )
            target: Any = result
            target.response_metadata = replace(
                target.response_metadata,
                **{
                    f.name: getattr(extracted, f.name) for f in fields(ResponseMetadata)
                },
            )
        except Exception as e:
            # Metadata is diagnostic and must never fail a call. The statements
            # above can raise: a broken protocol, an existing value that isn't a
            # dataclass, or the assignment itself if the output shape is frozen.
            self._logger.debug("Unable to attach response metadata: %s", e)

    def _handle_execution[I: SerializeableShape, O: DeserializeableShape](
        self, call: CallLike[I, O], request_future: Any
    ) -> Program[OutputContext[I, O, TRequest | None, TResponse | None]]:
        interceptor = call.interceptor
        input_context = InputContext(request=call.input, properties=call.context)
        try:
            interceptor.read_before_execution(input_context)

            # Filled after the whole modify_before_serialization chain, so an
            # interceptor that returns a new input still gets a token, and
            # read_before_execution sees the caller's own input. Serialization runs
            # once per call, so every retry attempt sends the same token.
            input_context = replace(
                input_context,
                request=_fill_idempotency_token(
                    interceptor.modify_before_serialization(input_context),
                    call.operation,
                    self._logger,
                ),
            )

            interceptor.read_before_serialization(input_context)
            self._logger.debug("Serializing request for: %s", input_context.request)

            transport_request: TRequest = self.protocol.serialize_request(
                operation=call.operation,
                input=input_context.request,
                endpoint=_UNRESOLVED,
                context=input_context.properties,
            )
            host_prefix = _expand_host_prefix(
                input_context.request, call.operation, input_context.properties
            )
            if host_prefix is not None:
                input_context.properties[HOST_PREFIX] = host_prefix
            request_context = RequestContext(
                request=input_context.request,
                transport_request=transport_request,
                properties=input_context.properties,
            )

            self._logger.debug(
                "Serialization complete. Transport request: %s", transport_request
            )
        except Exception as e:
            return OutputContext(
                request=input_context.request,
                response=e,
                transport_request=None,
                transport_response=None,
                properties=input_context.properties,
            )

        try:
            interceptor.read_after_serialization(request_context)
            request_context = replace(
                request_context,
                transport_request=interceptor.modify_before_retry_loop(request_context),
            )

            return (yield from self._retry(call, request_context, request_future))
        except Exception as e:
            return OutputContext(
                request=request_context.request,
                response=e,
                transport_request=request_context.transport_request,
                transport_response=None,
                properties=request_context.properties,
            )

    def _retry[I: SerializeableShape, O: DeserializeableShape](
        self,
        call: CallLike[I, O],
        request_context: RequestContext[I, TRequest],
        request_future: Any,
    ) -> Program[OutputContext[I, O, TRequest | None, TResponse | None]]:
        body = getattr(request_context.transport_request, "body", None)
        if (
            not call.retryable()
            or (start := (yield from _rewind_position(body))) is None
        ):
            return (
                yield from self._send_with_rate_limiting(
                    call, request_context, request_future
                )
            )

        retry_strategy = call.retry_strategy
        retry_token = yield lambda: retry_strategy.acquire_initial_retry_token(
            token_scope=call.retry_scope
        )

        last_output_context: OutputContext[I, O, TRequest, TResponse | None] | None = (
            None
        )
        while True:
            if retry_token.retry_delay:
                yield partial(self._sleep, retry_token.retry_delay)

            try:
                output_context = yield from self._send_with_rate_limiting(
                    call,
                    replace(
                        request_context,
                        transport_request=copy(request_context.transport_request),
                    ),
                    request_future,
                )
            except TimeoutError as e:
                # Only the adaptive send-token wait raises this. If it happens on a
                # retry, return the previous failed attempt (as when attempts run out)
                # so the caller's error still includes that response's request ID.
                if last_output_context is None:
                    raise
                last_error = last_output_context.response
                if isinstance(last_error, Exception):
                    last_error.add_note(f"Retry not attempted: {e}")
                return last_output_context

            if isinstance(output_context.response, Exception):
                last_output_context = output_context
                error = output_context.response
                try:
                    retry_token = yield partial(
                        retry_strategy.refresh_retry_token_for_retry,
                        token_to_renew=retry_token,
                        error=error,
                    )
                except RetryError as retry_error:
                    # Long-polling operations back off even when the retry quota
                    # is exhausted; the strategy surfaces that delay here.
                    if (
                        call.operation.long_polling
                        and (retry_after := retry_error.retry_after) is not None
                    ):
                        yield lambda: self._sleep(retry_after)
                    # Keeps the final attempt's response, so throttling and 5xx
                    # failures still carry a request ID when _execute raises.
                    return output_context

                self._logger.debug(
                    "Retry needed. Attempting request #%s in %.4f seconds.",
                    retry_token.retry_count + 1,
                    retry_token.retry_delay,
                )

                try:
                    yield lambda: _seek(body, start)
                except (OSError, ValueError, NotImplementedError) as e:
                    error.add_note(f"Retry not attempted: {e}")
                    return output_context
            else:
                yield partial(retry_strategy.record_success, token=retry_token)
                return output_context

    def _send_with_rate_limiting[I: SerializeableShape, O: DeserializeableShape](
        self,
        call: CallLike[I, O],
        request_context: RequestContext[I, TRequest],
        request_future: Any,
    ) -> Program[OutputContext[I, O, TRequest, TResponse | None]]:
        """Send a single attempt, applying client-side rate limiting (adaptive only).

        Every attempt, retryable or not, acquires a send token before it is sent. Once a
        response comes back from the service, the rate limiter is updated with it.
        """
        retry_strategy = call.retry_strategy
        adaptive = (
            retry_strategy
            if isinstance(retry_strategy, AdaptiveRetryStrategy)
            else None
        )
        if adaptive is not None:
            try:
                # Waits go through _sleep so the async driver never blocks its loop.
                for wait in adaptive.rate_limiter._send_token_waits():  # pyright: ignore[reportPrivateUsage]
                    yield partial(self._sleep, wait)
            except Exception as e:
                self._fail_request_future(request_future, e)
                raise

        output_context = yield from self._handle_attempt(
            call, request_context, request_future
        )

        if output_context.transport_response is None or adaptive is None:
            # Failed before sending, or the connection failed: not a service response
            return output_context

        if isinstance(output_context.response, Exception):
            is_throttling = adaptive.is_throttling_error(output_context.response)
            yield lambda: adaptive.rate_limiter.after_receiving_response(is_throttling)
        else:
            yield lambda: adaptive.rate_limiter.after_receiving_response(
                throttling_error=False
            )
        return output_context

    def _handle_attempt[I: SerializeableShape, O: DeserializeableShape](
        self,
        call: CallLike[I, O],
        request_context: RequestContext[I, TRequest],
        request_future: Any,
    ) -> Program[OutputContext[I, O, TRequest, TResponse | None]]:
        output_context: OutputContext[I, O, TRequest, TResponse | None]
        # A modeled error arrives after the response does, so the response is kept
        # here to report alongside it. Stays None if nothing came back.
        transport_response: TResponse | None = None
        try:
            interceptor = call.interceptor
            interceptor.read_before_attempt(request_context)

            # The auth scheme and identity resolve before the endpoint, so endpoint
            # rules can read the identity.
            auth_params = AuthParams[I, O](
                protocol_id=self.protocol.id,
                operation=call.operation,
                context=request_context.properties,
            )
            candidates = self._auth_candidates(call, auth_params)
            signing = None
            if candidates:
                signing = yield from self._resolve_identity(
                    call, request_context, *candidates[0]
                )

            endpoint = yield from self._resolve_endpoint(call, request_context)
            # A scheme the auth scheme preference names takes precedence over the
            # endpoint's auth schemes.
            endpoint_chooses = isinstance(
                call.auth_scheme_resolver, EndpointAuthResolver
            ) and not (
                signing is not None
                and signing[1].scheme_id.name in call.auth_scheme_preference
            )
            if endpoint_chooses:
                # The endpoint's auth schemes take precedence, in the endpoint's
                # order, so the request is signed with the first one the client
                # can use, if any. That includes a scheme the resolver offered no
                # option for, such as for an operation without modeled auth, as
                # in other AWS SDKs.
                choice = _endpoint_choice(call, endpoint, candidates)
                if choice is not None and (
                    signing is None or choice[0] is not signing[0]
                ):
                    signing = yield from self._resolve_identity(
                        call, request_context, *choice
                    )
                    # Endpoint rules can read the identity, which has changed.
                    endpoint = yield from self._resolve_endpoint(call, request_context)

            service_endpoint = endpoint
            if (host_prefix := request_context.properties.get(HOST_PREFIX)) is not None:
                service_endpoint = _prefix_host(endpoint, host_prefix)
            request_context = replace(
                request_context,
                transport_request=self.protocol.set_service_endpoint(
                    request=request_context.transport_request, endpoint=service_endpoint
                ),
            )

            request_context = replace(
                request_context,
                transport_request=interceptor.modify_before_signing(request_context),
            )
            interceptor.read_before_signing(request_context)

            if signing is not None:
                option, scheme, identity = signing
                signer_properties = scheme.signer_properties(
                    context=request_context.properties
                )
                signer_properties.update(option.signer_properties)
                endpoint_auth_scheme = self._endpoint_auth_scheme(
                    call, endpoint, scheme.scheme_id, required=endpoint_chooses
                )
                if endpoint_auth_scheme is not None:
                    signer_properties.update(endpoint_auth_scheme.properties)
                self._logger.debug(
                    "Request to sign: %s", request_context.transport_request
                )
                self._logger.debug("Signer properties: %s", signer_properties)

                signer = scheme.signer()
                unsigned = request_context.transport_request
                signed: TRequest = yield lambda: signer.sign(
                    request=unsigned,
                    identity=identity,
                    properties=signer_properties,
                )
                request_context = replace(request_context, transport_request=signed)

            interceptor.read_after_signing(request_context)
            request_context = replace(
                request_context,
                transport_request=interceptor.modify_before_transmit(request_context),
            )
            interceptor.read_before_transmit(request_context)

            self._logger.debug("Sending request %s", request_context.transport_request)

            to_send = request_context
            try:
                transport_response = yield lambda: self._transmit(
                    to_send, request_future
                )
            except SmithyError:
                raise
            except Exception as e:
                # Transports should map their own errors; this covers those that don't.
                raise ClientTransportError(message=_cause_message(e)) from e

            self._logger.debug("Received response: %s", transport_response)

            response_context = ResponseContext(
                request=request_context.request,
                transport_request=request_context.transport_request,
                transport_response=transport_response,
                properties=request_context.properties,
            )

            interceptor.read_after_transmit(response_context)

            response_context = replace(
                response_context,
                transport_response=interceptor.modify_before_deserialization(
                    response_context
                ),
            )
            transport_response = response_context.transport_response

            interceptor.read_before_deserialization(response_context)

            self._logger.debug(
                "Deserializing response: %s", response_context.transport_response
            )

            deserialize: Program[O] = self.protocol.deserialize_response_program(
                operation=call.operation,
                request=response_context.transport_request,
                response=response_context.transport_response,
                error_registry=call.operation.error_registry,
                context=response_context.properties,
                read_body=self._read_body,
            )
            output = yield from deserialize

            self._logger.debug("Deserialization complete. Output: %s", output)

            output_context = OutputContext(
                request=response_context.request,
                response=output,
                transport_request=response_context.transport_request,
                transport_response=response_context.transport_response,
                properties=response_context.properties,
            )

            interceptor.read_after_deserialization(output_context)
        except Exception as e:
            output_context = OutputContext(
                request=request_context.request,
                response=e,
                transport_request=request_context.transport_request,
                transport_response=transport_response,
                properties=request_context.properties,
            )

        output_context = self._finalize_attempt(call, output_context)
        if isinstance(output_context.response, Exception):
            # The caller never sees a failed attempt's response, so release it now
            # rather than holding its connection until it's garbage collected.
            yield from self._release_response(output_context.transport_response)
        return output_context

    def _release_response(self, response: Any) -> Program[None]:
        """Close the body of a response that won't be returned to the caller.

        A body that was already read or closed is closed again, which streams
        allow. Failures are logged and ignored, since they'd hide the error that
        made the response unneeded.
        """
        if (body := getattr(response, "body", None)) is None:
            return
        try:
            yield lambda: _close(body)
        except Exception as e:
            self._logger.debug("Unable to close response body: %s", e)

    def _auth_candidates[I: SerializeableShape, O: DeserializeableShape](
        self, call: CallLike[Any, Any], params: AuthParams[I, O]
    ) -> list[tuple[AuthOption, Any]]:
        """The supported auth options in the order they're tried.

        A scheme that needs a missing optional dependency is skipped, so the next
        one is tried. If that leaves none, the scheme's error is raised rather than
        sending the request unsigned.
        """
        options = call.auth_scheme_resolver.resolve_auth_scheme(auth_parameters=params)
        candidates: list[tuple[AuthOption, Any]] = []
        missing: MissingDependencyError | None = None
        for option in _prefer(options, call.auth_scheme_preference):
            scheme = call.supported_auth_schemes.get(option.scheme_id)
            if scheme is None:
                continue
            try:
                scheme.signer()
            except MissingDependencyError as e:
                self._logger.debug("Skipping auth scheme %s: %s", option.scheme_id, e)
                missing = missing or e
                continue
            candidates.append((option, scheme))
        if not candidates and missing is not None:
            raise missing
        return candidates

    def _resolve_identity(
        self,
        call: CallLike[Any, Any],
        request_context: RequestContext[Any, Any],
        option: AuthOption,
        scheme: Any,
    ) -> Program[tuple[AuthOption, Any, Any]]:
        request_context.properties[AUTH_SCHEME] = scheme
        identity_resolver = scheme.identity_resolver(context=call.context)
        identity_properties = scheme.identity_properties(
            context=request_context.properties
        )
        identity_properties.update(option.identity_properties)
        identity = yield lambda: identity_resolver.get_identity(
            properties=identity_properties
        )
        request_context.properties[RESOLVED_IDENTITY] = identity
        return option, scheme, identity

    def _resolve_endpoint(
        self, call: CallLike[Any, Any], request_context: RequestContext[Any, Any]
    ) -> Program[Endpoint]:
        endpoint_params = EndpointResolverParams(
            operation=call.operation,
            input=request_context.request,
            context=request_context.properties,
        )
        self._logger.debug("Calling endpoint resolver with params: %s", endpoint_params)
        endpoint: Endpoint = yield lambda: call.endpoint_resolver.resolve_endpoint(
            endpoint_params
        )
        self._logger.debug("Endpoint resolver result: %s", endpoint)
        request_context.properties[RESOLVED_ENDPOINT] = endpoint
        return endpoint

    def _endpoint_auth_scheme(
        self,
        call: CallLike[Any, Any],
        endpoint: Endpoint,
        scheme_id: ShapeID,
        *,
        required: bool,
    ) -> EndpointAuthScheme | None:
        """The endpoint's entry for the auth scheme signing the request.

        An endpoint that lists no auth schemes has none. One that lists auth schemes
        but not the resolved scheme raises if the endpoint's auth schemes are
        required, and otherwise has none.
        """
        if not endpoint.auth_schemes:
            return None
        for auth_scheme in endpoint.auth_schemes:
            if auth_scheme.scheme_id == scheme_id:
                return auth_scheme
        if not required:
            return None
        for auth_scheme in endpoint.auth_schemes:
            # A scheme the client has but offered no option for may say why, such
            # as a missing optional dependency.
            supported = call.supported_auth_schemes.get(auth_scheme.scheme_id)
            if supported is not None:
                supported.signer()
        listed = ", ".join(
            str(auth_scheme.scheme_id) for auth_scheme in endpoint.auth_schemes
        )
        supported = ", ".join(map(str, call.supported_auth_schemes))
        raise UnsupportedAuthSchemeError(
            f"The endpoint supports the auth schemes {listed}, but the request is "
            f"signed with {scheme_id}. The client supports {supported}."
        )

    def _finalize_attempt[I: SerializeableShape, O: DeserializeableShape](
        self,
        call: CallLike[I, O],
        output_context: OutputContext[I, O, TRequest, TResponse | None],
    ) -> OutputContext[I, O, TRequest, TResponse | None]:
        interceptor = call.interceptor
        try:
            output_context = replace(
                output_context,
                response=interceptor.modify_before_attempt_completion(output_context),
            )
        except Exception as e:
            output_context = replace(output_context, response=e)

        try:
            interceptor.read_after_attempt(output_context)
        except Exception as e:
            output_context = replace(output_context, response=e)

        return output_context

    def _finalize_execution[I: SerializeableShape, O: DeserializeableShape](
        self,
        call: CallLike[I, O],
        output_context: OutputContext[I, O, TRequest | None, TResponse | None],
    ) -> OutputContext[I, O, TRequest | None, TResponse | None]:
        interceptor = call.interceptor
        try:
            output_context = replace(
                output_context,
                response=interceptor.modify_before_completion(output_context),
            )

            # TODO trace probe
        except Exception as e:
            output_context = replace(output_context, response=e)

        try:
            interceptor.read_after_execution(output_context)
        except Exception as e:
            output_context = replace(output_context, response=e)

        return output_context


def _cause_message(error: Exception) -> str:
    detail = str(error)
    return f"{type(error).__name__}: {detail}" if detail else type(error).__name__


def _close(stream: Any) -> Any:
    """Close a stream, returning the stream's own (possibly awaitable) result."""
    if (close := getattr(stream, "close", None)) is not None:
        return close()
    return None


def _seek(stream: Any, offset: int, whence: int = 0) -> Any:
    """Seek a stream, returning the stream's own (possibly awaitable) result."""
    if (seekable := getattr(stream, "seekable", None)) is not None and not seekable():
        return None
    if (seek := getattr(stream, "seek", None)) is not None:
        return seek(offset, whence)
    return None


def _rewind_position(body: Any) -> Program[int | None]:
    """Find where a request body is rewound to before it's resent.

    :returns: The body's current position, or None if it can't be rewound.
    """
    if body is None or isinstance(body, bytes | bytearray):
        return 0
    try:
        return (yield lambda: _seek(body, 0, 1))
    except (OSError, ValueError, NotImplementedError):
        return None


def _default_idempotency_token() -> str:
    # Protocol tests patch this to pin the token. It is not a public hook.
    return str(uuid.uuid4())


def _fill_idempotency_token[I: SerializeableShape](
    input: I, operation: APIOperation[I, Any], logger: logging.Logger
) -> I:
    """Return the input with its idempotency token set, if the caller left it unset.

    A token set by the caller or by an interceptor is sent as-is. The caller's input
    is never mutated: a generated token goes on a copy. Inputs that aren't
    dataclasses with the derived field, such as hand-written shapes, are passed
    through unchanged and a warning is logged.
    """
    field_name = operation._idempotency_token_field  # pyright: ignore[reportPrivateUsage]
    if field_name is None or getattr(input, field_name, None) is not None:
        return input
    if field_name not in getattr(type(input), "__dataclass_fields__", {}):
        logger.warning(
            "Not filling idempotency token: input %s has no dataclass field %r, so "
            "the request is sent without one",
            type(input).__name__,
            field_name,
        )
        return input

    # A shallow copy plus a direct set, rather than dataclasses.replace, so the
    # input's __init__ and __post_init__ don't run again. object.__setattr__ also
    # works on frozen dataclasses.
    filled = copy(input)
    object.__setattr__(filled, field_name, _default_idempotency_token())
    return filled


def _expand_host_prefix(
    input: SerializeableShape,
    operation: APIOperation[Any, Any],
    context: TypedProperties,
) -> str | None:
    """Expand the operation's endpoint host prefix with the input's host labels.

    Returns None if the operation has no host prefix or the config disables it.

    :raises EndpointResolutionError: If a host label value isn't a valid host label.
    """
    host_prefix = operation._host_prefix  # pyright: ignore[reportPrivateUsage]
    if host_prefix is None or getattr(
        context.get("config"), "disable_host_prefix_injection", False
    ):
        return None
    template, labels = host_prefix
    values: dict[str, str] = {}
    for label, field_name in labels:
        value: str | None = getattr(input, field_name, None)
        if value is None or not _is_valid_host_label(value, allow_sub_domains=False):
            raise EndpointResolutionError(
                f"{label} is part of the endpoint host, so it must be 1 to 63 "
                f"letters, digits, or hyphens that start and end with a letter or "
                f"digit, but was {value!r}"
            )
        values[label] = value
    return template.format_map(values)


def _prefix_host(endpoint: Endpoint, host_prefix: str) -> Endpoint:
    uri = endpoint.uri
    return _Endpoint(
        uri=URI(
            scheme=uri.scheme,
            username=uri.username,
            password=uri.password,
            host=host_prefix + uri.host,
            port=uri.port,
            path=uri.path,
            query=uri.query,
            fragment=uri.fragment,
        ),
        properties=endpoint.properties,
        auth_schemes=endpoint.auth_schemes,
    )


def _prefer(
    options: Sequence[AuthOption], preference: Sequence[str]
) -> Sequence[AuthOption]:
    """Move the options named in the preference to the front, in its order."""
    if not preference:
        return options
    preferred = [
        option
        for name in dict.fromkeys(preference)
        for option in options
        if option.scheme_id.name == name
    ]
    return [*preferred, *(option for option in options if option not in preferred)]


def _endpoint_choice(
    call: CallLike[Any, Any],
    endpoint: Endpoint,
    candidates: Sequence[tuple[AuthOption, Any]],
) -> tuple[AuthOption, Any] | None:
    """The option for the first of the endpoint's auth schemes the client can use.

    A scheme the resolver offered an option for uses that option. Another scheme
    the client supports gets an option with no properties of its own, unless it
    needs a missing optional dependency.
    """
    for auth_scheme in endpoint.auth_schemes:
        for candidate in candidates:
            if candidate[1].scheme_id == auth_scheme.scheme_id:
                return candidate
        scheme = call.supported_auth_schemes.get(auth_scheme.scheme_id)
        if scheme is None:
            continue
        try:
            scheme.signer()
        except MissingDependencyError:
            continue
        return _AuthOption(scheme_id=auth_scheme.scheme_id), scheme
    return None
