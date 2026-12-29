#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
#  pyright: reportPrivateUsage=false
import asyncio
import gzip
import time
from asyncio import CancelledError
from collections.abc import AsyncIterator
from hashlib import sha256
from io import BytesIO
from typing import Any, Self, cast
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest
from smithy_core import URI
from smithy_core.aio.types import AsyncBytesReader
from smithy_core.aio.utils import read_streaming_blob_async
from smithy_core.exceptions import (
    ClientConnectionError,
    ClientTimeoutError,
    ClientTransportError,
)
from smithy_core.interfaces import is_bytes_reader
from smithy_core.types import TypedProperties
from smithy_http import Field, Fields, HTTPRequest
from smithy_http.aio.aiohttp import (
    AIOHTTPClient,
    _AIOHTTPStreamingBody,
    _map_error,  # pyright: ignore[reportPrivateUsage]
)
from smithy_http.aio.compression import _gzip_stream
from smithy_http.compression import RequestCompression
from smithy_http.exceptions import SmithyHTTPError
from smithy_http.interfaces import HTTP_REQUEST_CONFIG, HTTPRequestConfiguration

from .._local_server import LocalHTTPServer, Reply


def _create_client() -> tuple[AIOHTTPClient, MagicMock]:
    response = MagicMock(status=200, headers={}, reason="OK")
    response.read = AsyncMock(return_value=b"")

    session = MagicMock()
    session.close = AsyncMock()
    session.request = AsyncMock(return_value=response)
    return AIOHTTPClient(_session=cast(Any, session)), session


def _create_request() -> HTTPRequest:
    return HTTPRequest(
        method="GET",
        destination=URI(scheme="https", host="example.com", path="/"),
        body=AsyncBytesReader(b""),
        fields=Fields(),
    )


async def test_close_closes_session() -> None:
    client, session = _create_client()

    await client.close()
    await client.close()

    session.close.assert_awaited_once()


async def test_send_after_close_raises() -> None:
    client, _ = _create_client()
    await client.close()

    with pytest.raises(SmithyHTTPError, match="has been closed"):
        await client.send(MagicMock())


async def test_context_manager_closes_session() -> None:
    client, session = _create_client()

    async with client as entered:
        assert entered is client

    session.close.assert_awaited_once()

    with pytest.raises(SmithyHTTPError, match="has been closed"):
        async with client:
            pass


async def test_send_omits_empty_async_reader_body() -> None:
    client, session = _create_client()

    await client.send(_create_request())

    assert session.request.call_args.kwargs["data"] is None


async def test_send_preserves_explicitly_framed_empty_body() -> None:
    client, session = _create_client()
    body = AsyncBytesReader(b"")
    request = HTTPRequest(
        method="GET",
        destination=URI(scheme="https", host="example.com", path="/"),
        body=body,
        fields=Fields([Field(name="content-length", values=["0"])]),
    )

    await client.send(request)

    data = session.request.call_args.kwargs["data"]
    assert data is not None
    assert [chunk async for chunk in data] == []


async def test_send_reads_bodies_in_large_chunks() -> None:
    # AsyncBytesReader iterates in 1 KiB chunks by default, which made uploads
    # about 25x slower than larger chunks.
    client, session = _create_client()
    size = 300 * 1024
    request = HTTPRequest(
        method="PUT",
        destination=URI(scheme="https", host="example.com", path="/"),
        body=BytesIO(b"x" * size),
        fields=Fields([Field(name="content-length", values=[str(size)])]),
    )

    await client.send(request)

    chunks = [chunk async for chunk in session.request.call_args.kwargs["data"]]
    assert [len(chunk) for chunk in chunks] == [128 * 1024, 128 * 1024, 44 * 1024]


async def test_send_passes_async_iterables_through() -> None:
    # Re-chunking would hold back each item until a full chunk had arrived.
    client, session = _create_client()

    async def chunks() -> AsyncIterator[bytes]:
        yield b"a" * 10
        yield b"b" * 10

    body = chunks()
    request = HTTPRequest(
        method="PUT",
        destination=URI(scheme="https", host="example.com", path="/"),
        body=body,
        fields=Fields([Field(name="content-length", values=["20"])]),
    )

    await client.send(request)

    assert session.request.call_args.kwargs["data"] is body


@pytest.mark.parametrize("position", [0, 17])
async def test_send_prepares_compressed_seekable_body_with_bounded_reads(
    position: int,
) -> None:
    class CountingSource(BytesIO):
        bytes_read = 0

        def read(self, size: int | None = -1) -> bytes:
            data = super().read(size)
            self.bytes_read += len(data)
            return data

    payload = b"".join(
        sha256(index.to_bytes(4, "big")).digest() for index in range(32768)
    )
    source = CountingSource(payload)
    fields = Fields()
    compressed = RequestCompression(
        encoding="gzip", minimum_size=0, compress_async_stream=_gzip_stream
    ).compress(source, fields, streaming=True)
    # A sync source stays sync; the async transport wraps it the same way.
    assert is_bytes_reader(compressed)
    body = AsyncBytesReader(compressed)
    await body.seek(position)
    source.bytes_read = 0
    client, session = _create_client()
    request = HTTPRequest(
        method="POST",
        destination=URI(scheme="https", host="example.com"),
        body=body,
        fields=fields,
    )

    await client.send(request)

    assert source.bytes_read <= 128 * 1024
    assert session.request.call_args.kwargs["data"] is not None
    assert body.tell() == position
    await body.seek(0)
    assert gzip.decompress(await body.read()) == payload
    await body.close()
    await client.close()


async def test_send_omits_body_at_nonzero_end_position() -> None:
    client, session = _create_client()
    body = AsyncBytesReader(b"prefix")
    await body.seek(6)
    request = _create_request()
    request.body = body
    await client.send(request)
    assert session.request.call_args.kwargs["data"] is None
    assert body.tell() == 6
    await body.close()
    await client.close()


@pytest.mark.parametrize("error", [OSError, CancelledError])
async def test_send_restores_position_when_body_probe_fails(
    error: type[BaseException],
) -> None:
    class FailingProbeReader(AsyncBytesReader):
        async def read(self, size: int = -1) -> bytes:
            await super().read(size)
            raise error("probe failed")

    client, session = _create_client()
    body = FailingProbeReader(b"payload")
    await body.seek(2)
    request = _create_request()
    request.body = body
    with pytest.raises(error, match="probe failed"):
        await client.send(request)
    assert body.tell() == 2
    session.request.assert_not_awaited()
    await body.close()
    await client.close()


@pytest.mark.parametrize("error", [OSError, CancelledError])
async def test_send_rewinds_gzip_source_after_probe_consumes_then_fails(
    error: type[BaseException],
) -> None:
    class FailOnceSource(BytesIO):
        failed = False

        def read(self, size: int | None = -1) -> bytes:
            if not self.failed:
                self.failed = True
                super().read(1)
                raise error("source probe failed")
            return super().read(size)

    payload = b"complete gzip source after retry"
    source = FailOnceSource(b"prefix" + payload)
    source.seek(6)
    fields = Fields()
    body = AsyncBytesReader(
        RequestCompression(
            encoding="gzip", minimum_size=0, compress_async_stream=_gzip_stream
        ).compress(source, fields, streaming=True)
    )
    client, session = _create_client()
    request = HTTPRequest(
        method="POST",
        destination=URI(scheme="https", host="example.com"),
        body=body,
        fields=fields,
    )
    with pytest.raises(error, match="source probe failed"):
        await client.send(request)
    session.request.assert_not_awaited()
    assert source.tell() == 6
    assert body.tell() == 0
    assert gzip.decompress(await body.read()) == payload
    await body.close()
    await client.close()


@pytest.mark.parametrize("compressed", [False, True])
async def test_send_preserves_seekable_async_iterable_payload(compressed: bool) -> None:
    class SeekableChunks:
        def __init__(self, payload: bytes) -> None:
            self.source = BytesIO(payload)

        def __aiter__(self) -> Self:
            return self

        async def __anext__(self) -> bytes:
            chunk = self.source.read()
            if not chunk:
                raise StopAsyncIteration
            return chunk

        async def seek(self, offset: int, whence: int = 0) -> int:
            return self.source.seek(offset, whence)

        def tell(self) -> int:
            return self.source.tell()

        async def close(self) -> None:
            self.source.close()

    payload = b"".join(
        sha256(index.to_bytes(4, "big")).digest() for index in range(8192)
    )
    source = SeekableChunks(payload)
    fields = Fields()
    body = (
        RequestCompression(
            encoding="gzip", minimum_size=0, compress_async_stream=_gzip_stream
        ).compress(source, fields, streaming=True)
        if compressed
        else AsyncBytesReader(source)
    )
    assert isinstance(body, AsyncBytesReader)
    client, session = _create_client()
    request = HTTPRequest(
        method="POST",
        destination=URI(scheme="https", host="example.com"),
        body=body,
        fields=fields,
    )
    await client.send(request)
    assert session.request.call_args.kwargs["data"] is not None
    wire = await body.read()
    actual = gzip.decompress(wire) if compressed else wire
    assert actual == payload
    await body.seek(0)
    replay = await body.read()
    assert replay == wire
    await body.close()
    await client.close()


async def test_send_disables_redirects() -> None:
    client, session = _create_client()

    await client.send(_create_request())

    assert session.request.call_args.kwargs["allow_redirects"] is False


async def test_trailer_fields_are_not_sent_as_headers() -> None:
    client, session = _create_client()
    request = _create_request()
    request.fields.set_field(Field(name="x-amz-meta-a", values=["1"]))
    request.fields.set_field(
        Field(name="x-amz-checksum-crc32", values=["AAAAAA=="], kind="trailer")
    )

    await client.send(request)

    assert session.request.call_args.kwargs["headers"] == [("x-amz-meta-a", "1")]


async def test_chunked_transfer_encoding_is_requested_with_the_flag() -> None:
    # aiohttp raises ValueError if the header is passed along with chunked=True,
    # and only chunks a body when asked with the flag.
    client, session = _create_client()
    request = _create_request()
    request.method = "PUT"
    request.fields.set_field(Field(name="Transfer-Encoding", values=["chunked"]))
    request.fields.set_field(Field(name="x-amz-meta-a", values=["1"]))

    await client.send(request)

    kwargs = session.request.call_args.kwargs
    assert kwargs["chunked"] is True
    assert kwargs["headers"] == [("x-amz-meta-a", "1")]


async def test_requests_without_chunked_transfer_encoding_leave_framing_to_aiohttp() -> (
    None
):
    client, session = _create_client()

    await client.send(_create_request())

    assert session.request.call_args.kwargs["chunked"] is None


async def test_send_skips_automatic_content_type() -> None:
    client, session = _create_client()

    await client.send(_create_request())

    assert session.request.call_args.kwargs["skip_auto_headers"] == {"Content-Type"}


@pytest.mark.parametrize(
    "query",
    [
        "",
        "sync",
        "key=",
        "a=1&a=2",
        "sync&filter=a%2Fb&q=hello%20world&plus=a%2Bb",
    ],
)
async def test_send_preserves_encoded_query_string(query: str) -> None:
    client, session = _create_client()
    request = HTTPRequest(
        method="POST",
        destination=URI(scheme="https", host="example.com", path="/p", query=query),
        body=AsyncBytesReader(b""),
        fields=Fields(),
    )

    await client.send(request)

    url = session.request.call_args.kwargs["url"]
    assert url.raw_path_qs == (f"/p?{query}" if query else "/p")
    assert "params" not in session.request.call_args.kwargs


async def test_send_streams_response_body_and_releases_it_on_close() -> None:
    async def chunks() -> AsyncIterator[bytes]:
        yield b"first"
        yield b"second"

    client, session = _create_client()
    aiohttp_response = session.request.return_value
    aiohttp_response.content.iter_any.return_value = chunks()

    response = await client.send(_create_request())

    aiohttp_response.read.assert_not_awaited()
    aiohttp_response.content.iter_any.assert_not_called()
    assert isinstance(response.body, _AIOHTTPStreamingBody)
    assert [chunk async for chunk in response.body] == [
        b"first",
        b"second",
    ]
    aiohttp_response.content.iter_any.assert_called_once_with()
    aiohttp_response.release.assert_not_called()

    await response.body.close()
    aiohttp_response.release.assert_called_once_with()


async def test_non_streaming_response_body_can_be_consumed() -> None:
    async def chunks() -> AsyncIterator[bytes]:
        yield b'{"message":'
        yield b'"hello"}'

    client, session = _create_client()
    aiohttp_response = session.request.return_value
    aiohttp_response.content.iter_any.return_value = chunks()

    response = await client.send(_create_request())

    assert await read_streaming_blob_async(response.body) == b'{"message":"hello"}'
    aiohttp_response.content.iter_any.assert_called_once_with()


async def test_response_body_close_releases_partially_consumed_response() -> None:
    async def chunks() -> AsyncIterator[bytes]:
        yield b"first"
        yield b"second"

    client, session = _create_client()
    aiohttp_response = session.request.return_value
    aiohttp_response.content.iter_any.return_value = chunks()

    response = await client.send(_create_request())
    assert isinstance(response.body, _AIOHTTPStreamingBody)
    body_iterator = aiter(response.body)
    assert await anext(body_iterator) == b"first"

    await response.body.close()

    aiohttp_response.release.assert_called_once_with()


async def test_send_releases_response_when_marshaling_fails() -> None:
    client, session = _create_client()
    aiohttp_response = session.request.return_value

    with (
        patch.object(
            client, "_marshal_response", side_effect=ValueError("invalid response")
        ),
        pytest.raises(ValueError, match="invalid response"),
    ):
        await client.send(_create_request())

    aiohttp_response.release.assert_called_once_with()


async def test_prepare_body_preserves_nonempty_reader_position() -> None:
    client, _ = _create_client()
    body = AsyncBytesReader(b"request body")
    assert await body.read(4) == b"requ"

    prepared = await client._prepare_body(body)

    assert prepared is body
    assert await body.read() == b"est body"


async def test_prepare_body_does_not_consume_nonseekable_body() -> None:
    started = False

    async def body() -> AsyncIterator[bytes]:
        nonlocal started
        started = True
        yield b"request body"

    client, _ = _create_client()
    request_body = body()

    prepared = await client._prepare_body(request_body)

    assert started is False
    assert prepared is not None
    assert await prepared.read() == b"request body"


def test_does_not_support_duplex_streaming() -> None:
    assert AIOHTTPClient.SUPPORTS_DUPLEX_STREAMING is False


async def test_closing_a_read_body_keeps_its_connection() -> None:
    # The client closes the bodies of failed attempts, which it has usually read
    # already, so that close must leave the connection reusable.
    with LocalHTTPServer() as server:
        server.replies = [Reply(status=503, body=b"busy"), Reply(body=b"ok")]
        request = HTTPRequest(
            destination=URI(scheme="http", host="127.0.0.1", port=server.port),
            method="GET",
            fields=Fields(),
        )
        async with AIOHTTPClient() as client:
            failed = await client.send(request)
            assert await read_streaming_blob_async(failed.body) == b"busy"
            await cast(Any, failed.body).close()

            succeeded = await client.send(request)
            assert await read_streaming_blob_async(succeeded.body) == b"ok"

        assert server.ports[0] == server.ports[1]


async def _silent_server() -> tuple[asyncio.Server, int]:
    # Accepts connections and reads the request, but never sends a response.
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            await reader.read()
        finally:
            writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    return server, server.sockets[0].getsockname()[1]


def _local_request(port: int) -> HTTPRequest:
    return HTTPRequest(
        destination=URI(scheme="http", host="127.0.0.1", port=port),
        method="GET",
        fields=Fields(),
    )


async def _seconds_to_fail(client: AIOHTTPClient, port: int, read_timeout: float):
    start = time.monotonic()
    with pytest.raises(ClientTimeoutError):
        await client.send(
            _local_request(port),
            request_config=HTTPRequestConfiguration(read_timeout=read_timeout),
        )
    return time.monotonic() - start


async def test_request_read_timeout_is_passed_to_the_session() -> None:
    client, session = _create_client()
    session.timeout = aiohttp.ClientTimeout(total=300, sock_connect=30)

    await client.send(
        _create_request(), request_config=HTTPRequestConfiguration(read_timeout=2)
    )

    # The session's other timeouts are kept, since a request's timeout replaces them.
    assert session.request.call_args.kwargs["timeout"] == aiohttp.ClientTimeout(
        total=300, sock_connect=30, sock_read=2
    )


async def test_no_request_read_timeout_leaves_the_session_timeout() -> None:
    client, session = _create_client()

    await client.send(_create_request())
    await client.send(
        _create_request(), request_config=HTTPRequestConfiguration(read_timeout=None)
    )

    for call in session.request.call_args_list:
        assert "timeout" not in call.kwargs


async def test_request_read_timeout_fires_when_the_server_is_silent() -> None:
    server, port = await _silent_server()
    async with server, AIOHTTPClient() as client:
        short = await _seconds_to_fail(client, port, 0.2)
        longer = await _seconds_to_fail(client, port, 0.8)

    # The firing time follows the configured value, not a default.
    assert 0.2 <= short < 0.7
    assert 0.8 <= longer < 1.5


async def test_no_request_read_timeout_does_not_fire_early() -> None:
    server, port = await _silent_server()
    async with server, AIOHTTPClient() as client:
        send = asyncio.ensure_future(client.send(_local_request(port)))
        done, _ = await asyncio.wait({send}, timeout=1.0)
        send.cancel()

    assert not done


async def test_request_config_in_the_call_context_is_applied() -> None:
    client, session = _create_client()
    session.timeout = aiohttp.ClientTimeout(total=300, sock_connect=30)
    context = TypedProperties()
    context[HTTP_REQUEST_CONFIG] = HTTPRequestConfiguration(read_timeout=2)

    await client.send(_create_request(), context=context)

    assert session.request.call_args.kwargs["timeout"] == aiohttp.ClientTimeout(
        total=300, sock_connect=30, sock_read=2
    )


async def test_request_config_takes_precedence_over_the_call_context() -> None:
    client, session = _create_client()
    session.timeout = aiohttp.ClientTimeout(total=300, sock_connect=30)
    context = TypedProperties()
    context[HTTP_REQUEST_CONFIG] = HTTPRequestConfiguration(read_timeout=2)

    await client.send(
        _create_request(),
        request_config=HTTPRequestConfiguration(read_timeout=1),
        context=context,
    )

    assert session.request.call_args.kwargs["timeout"].sock_read == 1


async def test_call_context_read_timeout_fires_when_the_server_is_silent() -> None:
    server, port = await _silent_server()
    context = TypedProperties()
    context[HTTP_REQUEST_CONFIG] = HTTPRequestConfiguration(read_timeout=0.3)
    start = time.monotonic()
    async with server, AIOHTTPClient() as client:
        with pytest.raises(ClientTimeoutError):
            await client.send(_local_request(port), context=context)

    assert 0.3 <= time.monotonic() - start < 1.0


async def _send_with_stalled_body(client: AIOHTTPClient, port: int) -> Any:
    response = await client.send(
        _local_request(port), request_config=HTTPRequestConfiguration(read_timeout=0.3)
    )
    assert response.status == 200
    return response.body


async def test_body_read_timeout_is_a_client_timeout_error() -> None:
    with LocalHTTPServer() as server:
        server.replies = [Reply(body=b"x" * 100, stall_after=10)]
        async with AIOHTTPClient() as client:
            body = await _send_with_stalled_body(client, server.port)

            with pytest.raises(ClientTimeoutError) as error:
                await body.read()

    assert isinstance(error.value.__cause__, TimeoutError)
    assert error.value.is_timeout_error
    assert error.value.is_retry_safe


async def test_body_iteration_timeout_is_a_client_timeout_error() -> None:
    with LocalHTTPServer() as server:
        server.replies = [Reply(body=b"x" * 100, stall_after=10)]
        async with AIOHTTPClient() as client:
            body = await _send_with_stalled_body(client, server.port)

            with pytest.raises(ClientTimeoutError):
                _ = [chunk async for chunk in body]


async def test_body_without_a_stall_is_read_in_full() -> None:
    with LocalHTTPServer() as server:
        server.replies = [Reply(body=b"x" * 100)]
        async with AIOHTTPClient() as client:
            body = await _send_with_stalled_body(client, server.port)

            assert await body.read() == b"x" * 100


_CONNECTION_KEY = MagicMock(host="example.com", port=443, ssl=True)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (TimeoutError(), ClientTimeoutError),
        (aiohttp.ServerTimeoutError("read timed out"), ClientTimeoutError),
        (
            aiohttp.ClientConnectorError(_CONNECTION_KEY, OSError(111, "refused")),
            ClientConnectionError,
        ),
        (
            aiohttp.ClientConnectorSSLError(_CONNECTION_KEY, OSError("bad cert")),
            ClientConnectionError,
        ),
        (aiohttp.ServerDisconnectedError(), ClientConnectionError),
        (aiohttp.ClientOSError(104, "reset"), ClientConnectionError),
        (aiohttp.ClientPayloadError("incomplete"), ClientConnectionError),
        (aiohttp.InvalidURL("bad"), ClientTransportError),
    ],
)
def test_errors_map_to_transport_errors(
    error: aiohttp.ClientError | TimeoutError, expected: type[ClientTransportError]
) -> None:
    assert type(_map_error(error)) is expected


async def test_send_maps_errors() -> None:
    error = aiohttp.ServerDisconnectedError()
    client, session = _create_client()
    session.request.side_effect = error

    with pytest.raises(ClientConnectionError) as exc_info:
        await client.send(_create_request())
    assert exc_info.value.__cause__ is error


async def test_response_body_maps_errors() -> None:
    error = aiohttp.ClientPayloadError("incomplete")

    async def chunks() -> AsyncIterator[bytes]:
        yield b"first"
        raise error

    client, session = _create_client()
    session.request.return_value.content.iter_any.return_value = chunks()
    response = await client.send(_create_request())

    with pytest.raises(ClientConnectionError) as exc_info:
        await response.body.read()  # type: ignore[union-attr]
    assert exc_info.value.__cause__ is error
