#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
#  pyright: reportMissingTypeStubs=false,reportUnknownMemberType=false
from asyncio import gather
from collections.abc import AsyncGenerator, AsyncIterable
from copy import deepcopy
from dataclasses import dataclass
from inspect import iscoroutinefunction
from io import BytesIO
from typing import TYPE_CHECKING, Any, Self

from awscrt.exceptions import AwsCrtError

if TYPE_CHECKING:
    # pyright doesn't like optional imports. This is reasonable because if we use these
    # in type hints then they'd result in runtime errors.
    # TODO: add integ tests that import these without the dependendency installed
    from awscrt import http as crt_http
    from awscrt import io as crt_io
    from awscrt.aio.http import (
        AIOHttpClientConnectionUnified,
        AIOHttpClientStreamUnified,
    )

try:
    from awscrt import http as crt_http
    from awscrt import io as crt_io
    from awscrt.aio.http import (
        AIOHttpClientConnectionUnified,
        AIOHttpClientStreamUnified,
    )

    HAS_CRT = True
except ImportError:
    HAS_CRT = False  # type: ignore

from smithy_core import interfaces as core_interfaces
from smithy_core.aio import interfaces as core_aio_interfaces
from smithy_core.aio.types import AsyncBytesReader
from smithy_core.aio.utils import read_streaming_blob_async
from smithy_core.exceptions import (
    ClientConnectionError,
    ClientTimeoutError,
    ClientTransportError,
    MissingDependencyError,
)
from smithy_core.interfaces import TypedProperties

from .. import Field, Fields, tuples_to_fields
from .. import interfaces as http_interfaces
from .._private.client_config import specialize
from ..exceptions import SmithyHTTPError
from . import interfaces as http_aio_interfaces

__all__ = [
    "DEFAULT_READ_BUFFER_SIZE",
    "HAS_CRT",
    "AWSCRTHTTPClient",
    "AWSCRTHTTPClientConfig",
    "AsyncAWSCRTHTTPResponse",
    "ConnectionPoolDict",
    "ConnectionPoolKey",
]

# Default buffer size for reading from streams (8 KB)
DEFAULT_READ_BUFFER_SIZE = 8192
"""Default number of bytes read from a request body at a time."""


class _AWSCRTEventLoop:
    def __init__(self) -> None:
        _assert_crt()
        event_loop_group = crt_io.EventLoopGroup(1)
        host_resolver = crt_io.DefaultHostResolver(event_loop_group)
        self._bootstrap = crt_io.ClientBootstrap(event_loop_group, host_resolver)


class AsyncAWSCRTHTTPResponse(http_aio_interfaces.HTTPResponse):
    """HTTP response from the AWS CRT HTTP client."""

    def __init__(
        self,
        *,
        status: int,
        fields: Fields,
        stream: "AIOHttpClientStreamUnified",
    ) -> None:
        _assert_crt()
        self._status = status
        self._fields = fields
        self._stream = stream
        self._body = AsyncBytesReader(self.chunks())

    def __repr__(self) -> str:
        return (
            f"AsyncAWSCRTHTTPResponse("
            f"status={self.status}, "
            f"fields={self.fields!r}, body=...)"
        )

    @property
    def status(self) -> int:
        return self._status

    @property
    def fields(self) -> Fields:
        return self._fields

    @property
    def body(self) -> AsyncBytesReader:
        return self._body

    @property
    def reason(self) -> str | None:
        """Optional string provided by the server explaining the status."""
        # TODO: See how CRT exposes reason.
        return None

    async def chunks(self) -> AsyncGenerator[bytes, None]:
        """Yield the response body chunks as they arrive."""
        while True:
            try:
                chunk = await self._stream.get_next_response_chunk()
            except AwsCrtError as e:
                raise _map_error(e) from e
            if chunk:
                yield chunk
            else:
                break


ConnectionPoolKey = tuple[str, str, int | None, bool]
ConnectionPoolDict = dict[ConnectionPoolKey, "AIOHttpClientConnectionUnified"]


@dataclass(kw_only=True)
class AWSCRTHTTPClientConfig(http_interfaces.HTTPClientConfiguration):
    """AWS CRT HTTP client configuration.

    Args:
        read_buffer_size: The buffer size in bytes to use when reading from streams.
            Defaults to 8192 (8 KB).
        trust_store_path: Path to a PEM CA bundle that overrides the default system
            trust store when verifying TLS peers. Enables connecting to a server whose
            certificate chains to a private CA.
    """

    read_buffer_size: int = DEFAULT_READ_BUFFER_SIZE
    trust_store_path: str | None = None

    def __post_init__(self) -> None:
        _assert_crt()


class AWSCRTHTTPClient(http_aio_interfaces.AsyncHTTPClient):
    """Asynchronous HTTP client backed by the AWS CRT."""

    _HTTP_PORT = 80
    _HTTPS_PORT = 443

    # CRT can stream request and response data concurrently when the connection
    # negotiates HTTP/2.
    SUPPORTS_DUPLEX_STREAMING = True

    def __init__(
        self, client_config: http_interfaces.HTTPClientConfiguration | None = None
    ) -> None:
        """
        Args:
            client_config: Configuration that applies to all requests made with this
                client.
        """
        _assert_crt()
        self._init(_AWSCRTEventLoop(), client_config)

    async def __aenter__(self) -> Self:
        if self._closed:
            raise SmithyHTTPError("Cannot enter an HTTP client that has been closed.")
        return self

    async def __aexit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        await self.close()

    def __deepcopy__(self, memo: Any) -> "AWSCRTHTTPClient":
        # Config is copied per operation, so copies share the event loop's thread.
        copied = AWSCRTHTTPClient.__new__(AWSCRTHTTPClient)
        copied._init(self._eventloop, deepcopy(self._config))
        return copied

    async def send(
        self,
        request: http_aio_interfaces.HTTPRequest,
        *,
        context: TypedProperties | None = None,
        request_config: http_interfaces.HTTPRequestConfiguration | None = None,
    ) -> AsyncAWSCRTHTTPResponse:
        """Send HTTP request using awscrt client.

        Args:
            request: The request including destination URI, fields, payload.
            context: The properties of the call the request belongs to.
            request_config: Configuration specific to this request.
        """
        if self._closed:
            raise SmithyHTTPError(
                "Cannot send a request after the HTTP client has been closed."
            )

        try:
            crt_request = self._marshal_request(request)
            require_http2 = (
                getattr(request, "http2_required", False) or self._config.force_http_2
            )
            connection = await self._get_connection(
                request.destination, require_http2=require_http2
            )

            # request_body_generator is HTTP/2-only in CRT; HTTP/1.1 must use body_stream
            if connection.version is crt_http.HttpVersion.Http2:
                crt_stream = connection.request(
                    crt_request,
                    request_body_generator=self._create_body_generator(request.body),
                )
            else:
                if (
                    body_stream := await self._create_body_stream(request.body)
                ) is not None:
                    crt_request.body_stream = body_stream
                crt_stream = connection.request(crt_request)

            return await self._await_response(crt_stream)
        except AwsCrtError as e:
            raise _map_error(e) from e

    async def close(self) -> None:
        """Close all pooled HTTP connections."""
        if self._closed:
            return
        self._closed = True
        connections = tuple(self._connections.values())
        self._connections.clear()
        await gather(
            *(connection.close() for connection in connections),
            return_exceptions=True,
        )

    def _init(
        self,
        eventloop: _AWSCRTEventLoop,
        client_config: http_interfaces.HTTPClientConfiguration | None,
    ) -> None:
        self._config = specialize(client_config, AWSCRTHTTPClientConfig)
        self._eventloop = eventloop
        self._client_bootstrap = eventloop._bootstrap  # pyright: ignore[reportPrivateUsage]
        tls_ctx_options = crt_io.TlsContextOptions()
        if self._config.trust_store_path is not None:
            tls_ctx_options.override_default_trust_store_from_path(
                None, self._config.trust_store_path
            )
        self._tls_ctx = crt_io.ClientTlsContext(tls_ctx_options)
        self._socket_options = crt_io.SocketOptions()
        if self._config.connect_timeout is not None:
            self._socket_options.connect_timeout_ms = int(
                self._config.connect_timeout * 1000
            )
        self._connections: ConnectionPoolDict = {}
        self._closed = False

    async def _await_response(
        self, stream: "AIOHttpClientStreamUnified"
    ) -> AsyncAWSCRTHTTPResponse:
        status_code = await stream.get_response_status_code()
        headers = await stream.get_response_headers()
        return AsyncAWSCRTHTTPResponse(
            status=status_code,
            fields=tuples_to_fields(headers),
            stream=stream,
        )

    async def _create_connection(
        self, url: core_interfaces.URI, *, require_http2: bool
    ) -> "AIOHttpClientConnectionUnified":
        """Builds and validates connection to `url`"""
        connection = await self._build_new_connection(url, require_http2=require_http2)
        await self._validate_connection(connection, require_http2=require_http2)
        return connection

    async def _get_connection(
        self, url: core_interfaces.URI, *, require_http2: bool = False
    ) -> "AIOHttpClientConnectionUnified":
        # TODO: Use CRT connection pooling instead of this basic kind
        # Key by require_http2 so an h2-required event stream never reuses a pooled
        # HTTP/1.1 connection to the same host (and vice versa).
        connection_key = (url.scheme, url.host, url.port, require_http2)
        connection = self._connections.get(connection_key)

        if connection and connection.is_open():
            return connection

        connection = await self._create_connection(url, require_http2=require_http2)
        self._connections[connection_key] = connection
        return connection

    async def _build_new_connection(
        self, url: core_interfaces.URI, *, require_http2: bool = False
    ) -> "AIOHttpClientConnectionUnified":
        if url.scheme == "http":
            port = self._HTTP_PORT
            tls_connection_options = None
        elif url.scheme == "https":
            port = self._HTTPS_PORT
            tls_connection_options = self._tls_ctx.new_connection_options()
            tls_connection_options.set_server_name(url.host)
            # Advertise only h2 when it is required so endpoints that would otherwise
            # negotiate down to http/1.1 cannot, which would then fail validation.
            # TODO: Support broader TLS configuration.
            if require_http2:
                tls_connection_options.set_alpn_list(["h2"])
            else:
                tls_connection_options.set_alpn_list(["h2", "http/1.1"])
        else:
            raise SmithyHTTPError(
                f"AWSCRTHTTPClient does not support URL scheme {url.scheme}"
            )
        if url.port is not None:
            port = url.port

        return await AIOHttpClientConnectionUnified.new(
            bootstrap=self._client_bootstrap,
            host_name=url.host,
            port=port,
            socket_options=self._socket_options,
            tls_connection_options=tls_connection_options,
        )

    async def _validate_connection(
        self, connection: "AIOHttpClientConnectionUnified", *, require_http2: bool
    ) -> None:
        """Validates an existing connection against the request's requirement.

        Checks performed:

        * If HTTP/2 is required: Is the connection HTTP/2?
        """
        if require_http2 and connection.version is not crt_http.HttpVersion.Http2:
            await connection.close()
            negotiated = crt_http.HttpVersion(connection.version).name
            raise SmithyHTTPError(f"HTTP/2 could not be negotiated: {negotiated}")

    def _render_path(self, url: core_interfaces.URI) -> str:
        path = url.path if url.path is not None else "/"
        query = f"?{url.query}" if url.query is not None else ""
        return f"{path}{query}"

    def _marshal_request(
        self, request: http_aio_interfaces.HTTPRequest
    ) -> "crt_http.HttpRequest":
        """Create `awscrt.http.HttpRequest` from
        `smithy_http.aio.HTTPRequest`"""
        headers_list: list[tuple[str, str]] = []
        if "host" not in request.fields:
            request.fields.set_field(
                Field(name="host", values=[request.destination.netloc])
            )

        if "accept" not in request.fields:
            request.fields.set_field(Field(name="accept", values=["*/*"]))

        for fld in request.fields.entries.values():
            if fld.kind != "header":
                continue
            headers_list.extend((fld.name, val) for val in fld.values)

        path = self._render_path(request.destination)
        headers = crt_http.HttpHeaders(headers_list)

        crt_request = crt_http.HttpRequest(
            method=request.method,
            path=path,
            headers=headers,
        )
        return crt_request

    async def _create_body_stream(
        self, body: core_aio_interfaces.StreamingBlob
    ) -> core_interfaces.BytesReader | None:
        """Convert various body types to a bytes reader for CRT HTTP/1.1."""
        if core_interfaces.is_bytes_reader(body):
            return body
        buffered = await read_streaming_blob_async(body)
        return BytesIO(buffered) if buffered else None

    async def _create_body_generator(
        self, body: core_aio_interfaces.StreamingBlob
    ) -> AsyncGenerator[bytes, None]:
        """Convert various body types to async generator for request_body_generator."""
        if isinstance(body, bytes):
            # Yield the entire body as a single chunk
            yield body
        elif isinstance(body, bytearray):
            # Convert bytearray to bytes
            yield bytes(body)
        elif isinstance(body, AsyncIterable):
            # Already async iterable, just yield from it.
            # Check this before AsyncByteStream since AsyncBytesReader implements both.
            async for chunk in body:
                if isinstance(chunk, bytearray):
                    yield bytes(chunk)
                else:
                    yield chunk
        elif iscoroutinefunction(getattr(body, "read", None)) and isinstance(
            body,  # type: ignore[reportGeneralTypeIssues]
            core_aio_interfaces.AsyncByteStream,  # type: ignore[reportGeneralTypeIssues]
        ):
            # AsyncByteStream has async read method but is not iterable
            while True:
                chunk = await body.read(self._config.read_buffer_size)
                if not chunk:
                    break
                if isinstance(chunk, bytearray):
                    yield bytes(chunk)
                else:
                    yield chunk
        else:
            # Assume it's a sync BytesReader, wrap it in AsyncBytesReader
            async_reader = AsyncBytesReader(body)
            async for chunk in async_reader:
                if isinstance(chunk, bytearray):
                    yield bytes(chunk)
                else:
                    yield chunk


_TIMEOUT_ERROR_NAMES = frozenset(
    [
        "AWS_ERROR_HTTP_RESPONSE_FIRST_BYTE_TIMEOUT",
        "AWS_IO_SOCKET_TIMEOUT",
        "AWS_IO_TLS_NEGOTIATION_TIMEOUT",
    ]
)
_CONNECTION_ERROR_NAMES = frozenset(
    [
        "AWS_ERROR_HTTP_CONNECTION_CLOSED",
        "AWS_ERROR_HTTP_GOAWAY_RECEIVED",
        "AWS_ERROR_HTTP_SERVER_CLOSED",
        "AWS_IO_BROKEN_PIPE",
        "AWS_IO_DNS_NO_ADDRESS_FOR_HOST",
        "AWS_IO_DNS_QUERY_AGAIN",
        "AWS_IO_DNS_QUERY_FAILED",
        "AWS_IO_SOCKET_CLOSED",
        "AWS_IO_SOCKET_CONNECTION_REFUSED",
        "AWS_IO_SOCKET_CONNECT_ABORTED",
        "AWS_IO_SOCKET_NETWORK_DOWN",
        "AWS_IO_SOCKET_NOT_CONNECTED",
        "AWS_IO_SOCKET_NO_ROUTE_TO_HOST",
        "AWS_IO_TLS_DIGEST_ALGORITHM_UNSUPPORTED",
        "AWS_IO_TLS_ERROR_NEGOTIATION_FAILURE",
        "AWS_IO_TLS_ERROR_NOT_NEGOTIATED",
        "AWS_IO_TLS_SIGNATURE_ALGORITHM_UNSUPPORTED",
    ]
)


def _map_error(error: AwsCrtError) -> ClientTransportError:
    if error.name in _TIMEOUT_ERROR_NAMES:
        error_type = ClientTimeoutError
    elif error.name in _CONNECTION_ERROR_NAMES:
        error_type = ClientConnectionError
    else:
        error_type = ClientTransportError
    return error_type(message=f"CRT {error.name}: {error.message}")


def _assert_crt() -> None:
    if not HAS_CRT:
        raise MissingDependencyError(
            "Attempted to use awscrt component, but awscrt is not installed."
        )
