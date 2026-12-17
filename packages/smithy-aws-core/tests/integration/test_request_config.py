#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""A client config's ``http_request_config`` applied over a real connection.

The generated ec2Query client sends over the real urllib3 (sync) and aiohttp
(async) clients to a loopback server that stalls on cue. These cover what the
per-client unit tests can't: a timeout while reading the body, which happens after
``send`` returns, being retried, and a plugin's timeout applying to its call only.
"""

import inspect
import os
import socket
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import pytest

pytest.importorskip("ec2query")
pytest.importorskip("aiohttp")
pytest.importorskip("urllib3")

from ec2query.aio.client import AsyncEC2ProtocolClient
from ec2query.aio.config import AsyncEC2ProtocolConfig
from ec2query.client import EC2ProtocolClient
from ec2query.config import EC2ProtocolConfig
from smithy_core.exceptions import ClientTimeoutError
from smithy_core.retries import (
    ExponentialRetryBackoffStrategy,
    StandardRetryQuota,
    StandardRetryStrategy,
)
from smithy_http.aio.aiohttp import AIOHTTPClient
from smithy_http.interfaces import HTTPRequestConfiguration
from smithy_http.urllib3 import Urllib3HTTPClient

# How long the server stalls. Far longer than the read timeouts used, and released
# early when a test ends so no thread outlives it.
_STALL = 10.0
_SHORT = HTTPRequestConfiguration(read_timeout=0.3)
_LONG = HTTPRequestConfiguration(read_timeout=5.0)

_BODY = (
    b'<EmptyInputAndEmptyOutputResponse xmlns="https://example.com/">'
    b"<requestId>request-id</requestId></EmptyInputAndEmptyOutputResponse>"
)
_HEADERS = b"HTTP/1.1 200 OK\r\nContent-Type: text/xml\r\nConnection: close\r\n"

Behavior = Literal["ok", "stall_body"] | tuple[Literal["slow_ok"], float]


@dataclass
class _Server:
    """A loopback HTTP/1.1 server answering each request with the next behavior.

    ``ok`` responds at once, ``slow_ok`` after a delay, and ``stall_body`` sends the
    headers and part of the body, then never sends the rest. Once the behaviors run
    out it responds ``ok``. Each response closes its connection, so every attempt
    is a new one.
    """

    behaviors: list[Behavior] = field(default_factory=list[Behavior])
    requests: int = 0
    port: int = 0
    _released: threading.Event = field(default_factory=threading.Event)
    _threads: list[threading.Thread] = field(default_factory=list[threading.Thread])

    def __post_init__(self) -> None:
        self._socket = socket.create_server(("127.0.0.1", 0))
        self.port = self._socket.getsockname()[1]
        self._acceptor = threading.Thread(target=self._accept, daemon=True)
        self._acceptor.start()

    def close(self) -> None:
        self._released.set()
        self._socket.close()
        self._acceptor.join(timeout=5)
        for thread in self._threads:
            thread.join(timeout=5)

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self._socket.accept()
            except OSError:
                return
            self.requests += 1
            behavior = self.behaviors.pop(0) if self.behaviors else "ok"
            thread = threading.Thread(
                target=self._serve, args=(conn, behavior), daemon=True
            )
            self._threads.append(thread)
            thread.start()

    def _serve(self, conn: socket.socket, behavior: Behavior) -> None:
        ok = _HEADERS + b"Content-Length: %d\r\n\r\n" % len(_BODY) + _BODY
        with conn:
            try:
                _read_request(conn)
                match behavior:
                    case "ok":
                        conn.sendall(ok)
                    case ("slow_ok", delay):
                        if not self._released.wait(delay):
                            conn.sendall(ok)
                    case "stall_body":
                        # Promise more body than is sent, then go quiet.
                        conn.sendall(
                            _HEADERS
                            + b"Content-Length: %d\r\n\r\n" % (len(_BODY) + 64)
                            + _BODY
                        )
                        self._released.wait(_STALL)
            except OSError:
                # The client gave up on the connection, as a timed out client does.
                pass


def _read_request(conn: socket.socket) -> None:
    data = b""
    while b"\r\n\r\n" not in data:
        if not (chunk := conn.recv(65536)):
            return
        data += chunk
    head, _, body = data.partition(b"\r\n\r\n")
    length = 0
    for line in head.split(b"\r\n")[1:]:
        name, _, value = line.partition(b":")
        if name.strip().lower() == b"content-length":
            length = int(value.strip())
    while len(body) < length:
        if not (chunk := conn.recv(65536)):
            return
        body += chunk


@pytest.fixture(params=[True, False], ids=["sync-urllib3", "async-aiohttp"])
def sync(request: pytest.FixtureRequest) -> bool:
    return request.param


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Keep the host's AWS settings out of the client's config.
    for name in list(os.environ):
        if name.startswith("AWS_"):
            monkeypatch.delenv(name)


@pytest.fixture
def server() -> Iterator[_Server]:
    server = _Server()
    yield server
    server.close()


@pytest.fixture
async def transport(sync: bool) -> AsyncIterator[Any]:
    if sync:
        client = Urllib3HTTPClient()
        yield client
        client.close()
    else:
        client = AIOHTTPClient()
        yield client
        await client.close()


async def _client(
    sync: bool,
    tmp_path: Path,
    server: _Server,
    transport: Any,
    *,
    http_request_config: HTTPRequestConfiguration,
    max_attempts: int = 1,
) -> Any:
    missing = str(tmp_path / "missing")
    no_backoff = ExponentialRetryBackoffStrategy(backoff_scale_value=0)
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "endpoint_uri": f"http://127.0.0.1:{server.port}",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        "http_request_config": http_request_config,
        "retry_strategy": StandardRetryStrategy(
            backoff_strategy=no_backoff,
            throttling_backoff_strategy=no_backoff,
            max_attempts=max_attempts,
            retry_quota=StandardRetryQuota(),
        ),
    }
    if sync:
        return EC2ProtocolClient(
            config=EC2ProtocolConfig.resolve(transport=transport, **config)
        )
    return AsyncEC2ProtocolClient(
        config=await AsyncEC2ProtocolConfig.resolve(transport=transport, **config)
    )


async def _invoke(
    client: Any, plugins: list[Callable[[Any], None]] | None = None
) -> Exception | None:
    try:
        result = client.empty_input_and_empty_output(plugins=plugins)
        if inspect.isawaitable(result):
            await result
    except Exception as e:
        return e
    return None


async def test_body_read_timeout_is_retried(
    sync: bool, tmp_path: Path, server: _Server, transport: Any
) -> None:
    server.behaviors = ["stall_body"]
    client = await _client(
        sync, tmp_path, server, transport, http_request_config=_SHORT, max_attempts=2
    )

    error = await _invoke(client)

    assert error is None
    assert server.requests == 2


async def test_plugin_sets_the_read_timeout_for_one_call(
    sync: bool, tmp_path: Path, server: _Server, transport: Any
) -> None:
    def short_timeout(config: Any) -> None:
        config.http_request_config = _SHORT

    server.behaviors = [("slow_ok", 1.0), ("slow_ok", 1.0)]
    client = await _client(sync, tmp_path, server, transport, http_request_config=_LONG)

    with_plugin = await _invoke(client, plugins=[short_timeout])
    without_plugin = await _invoke(client)

    assert isinstance(with_plugin, ClientTimeoutError)
    # The plugin changed only its own call's config.
    assert without_plugin is None
