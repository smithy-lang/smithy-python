from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, cast

from smithy_core.aio.interfaces import AsyncClientTransport, AsyncEndpointResolver
from smithy_core.aio.interfaces.auth import AsyncAuthScheme
from smithy_core.auth import DefaultAuthResolver
from smithy_core.endpoints import BddEndpointResolver
from smithy_core.interceptors import Interceptor
from smithy_core.interfaces import (
    ClientProtocol,
    EndpointResolver,
    ProtocolConstructor,
    ProtocolSettings,
    URI,
)
from smithy_core.interfaces.auth import AuthSchemeResolver
from smithy_core.interfaces.retries import RetryStrategy
from smithy_core.retries import RetryStrategyOptions
from smithy_core.shapes import ShapeID
from smithy_http.aio.aiohttp import AIOHTTPClient
from smithy_http.aio.protocols import AsyncRpcV2CborClientProtocol

from my_handwritten_model_client._private.endpoints import BDD
from my_handwritten_model_client._private.schemas import MY_HANDWRITTEN_MODEL

_PROTOCOL_SETTINGS = ProtocolSettings(
    namespace="smithy.python.tests.handwritten",
    service_target="MyHandwrittenModel",
    version="2020-07-14",
    service_schema=MY_HANDWRITTEN_MODEL,
)


@dataclass(init=False)
class AsyncConfig:
    "Configuration for AsyncMyHandwrittenModel."

    auth_scheme_resolver: AuthSchemeResolver
    "Determines the auth scheme for each operation."

    auth_schemes: dict[ShapeID, AsyncAuthScheme[Any, Any, Any, Any]]
    "Auth schemes by auth scheme ID."

    endpoint_resolver: EndpointResolver | AsyncEndpointResolver
    "Resolves the endpoint of each operation."

    endpoint_uri: str | URI | None
    "The endpoint URI, read by the endpoint rules as `SDK::Endpoint`."

    interceptors: list[Interceptor[Any, Any, Any, Any]]
    "Hooks called during the execution of a request."

    protocol: ClientProtocol[Any, Any]
    "Serializes requests and deserializes responses."

    retry_strategy: RetryStrategy | RetryStrategyOptions | None
    "The retry strategy, or options to create one."

    transport: AsyncClientTransport[Any, Any]
    "Sends requests, such as an HTTP client."

    def __init__(
        self,
        *,
        auth_scheme_resolver: AuthSchemeResolver | None = None,
        auth_schemes: dict[ShapeID, AsyncAuthScheme[Any, Any, Any, Any]] | None = None,
        endpoint_resolver: EndpointResolver | AsyncEndpointResolver | None = None,
        endpoint_uri: str | URI | None = None,
        interceptors: list[Interceptor[Any, Any, Any, Any]] | None = None,
        protocol: ClientProtocol[Any, Any]
        | ProtocolConstructor[ClientProtocol[Any, Any]]
        | None = None,
        retry_strategy: RetryStrategy | RetryStrategyOptions | None = None,
        transport: AsyncClientTransport[Any, Any] | None = None,
    ) -> None:
        self.auth_scheme_resolver = auth_scheme_resolver or DefaultAuthResolver()
        self.auth_schemes = auth_schemes or {}
        self.endpoint_resolver = endpoint_resolver or BddEndpointResolver(BDD)
        self.endpoint_uri = endpoint_uri
        self.interceptors = interceptors or []
        if isinstance(protocol, type):
            protocol = protocol(_PROTOCOL_SETTINGS)
        self.protocol = cast(
            ClientProtocol[Any, Any], protocol
        ) or AsyncRpcV2CborClientProtocol(_PROTOCOL_SETTINGS)
        self.retry_strategy = retry_strategy
        self.transport = transport or AIOHTTPClient()


type Plugin = Callable[[AsyncConfig], None]
"A callable that customizes the client configuration."
