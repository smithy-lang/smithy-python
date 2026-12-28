# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import asyncio
import base64
import importlib
import importlib.util
import json
import struct
import subprocess
import sys
import tomllib
from collections.abc import Callable, Sequence
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from smithy_cbor import loads
from smithy_core.aio.types import AsyncBytesReader
from smithy_core.exceptions import ClientTimeoutError, EndpointResolutionError
from smithy_core.interceptors import InputContext
from smithy_core.interceptors import Interceptor as SmithyInterceptor
from smithy_core.retries import SimpleRetryStrategy
from smithy_http import HTTPResponse, tuples_to_fields
from smithy_http.interfaces import HTTPRequest, HTTPRequestConfiguration
from smithy_python import aws as _aws
from smithy_python.clients import ClientGenerator, ClientPlan
from smithy_python.dependencies import PYTEST_ASYNCIO, SMITHY_HTTP, SMITHY_TEST
from smithy_python.exceptions import CodegenError
from smithy_python.generation import ClientSettings
from smithy_python.integrations import CodegenIntegration
from smithy_python.model import ShapeId, load_model
from smithy_python.protocols import select_protocol
from smithy_test.aio import mock_async

_CBOR = "smithy.protocols#rpcv2Cbor"


def _shapes() -> dict[str, Any]:
    return {
        "example#Greeter": {
            "type": "service",
            "version": "2026-01-01",
            "operations": [
                {"target": "example#Greet"},
                {"target": "example#Ping"},
                {"target": "example#Empty"},
            ],
            "traits": {_CBOR: {}},
        },
        "example#Greet": {
            "type": "operation",
            "input": {"target": "example#GreetInput"},
            "output": {"target": "example#GreetOutput"},
            "errors": [{"target": "example#InvalidGreeting"}],
            "traits": {"smithy.api#documentation": "Greets someone."},
        },
        "example#GreetInput": {
            "type": "structure",
            "members": {
                "name": {
                    "target": "smithy.api#String",
                    "traits": {"smithy.api#required": {}},
                },
                "friends": {"target": "example#People"},
            },
        },
        "example#People": {"type": "list", "member": {"target": "example#Person"}},
        "example#Person": {
            "type": "structure",
            "members": {"name": {"target": "smithy.api#String"}},
        },
        "example#GreetOutput": {
            "type": "structure",
            "members": {"greeting": {"target": "smithy.api#String"}},
        },
        "example#InvalidGreeting": {
            "type": "structure",
            "members": {"message": {"target": "smithy.api#String"}},
            "traits": {"smithy.api#error": "client"},
        },
        "example#Ping": {"type": "operation"},
        "example#Empty": {
            "type": "operation",
            "input": {"target": "example#EmptyInput"},
            "output": {"target": "example#EmptyOutput"},
        },
        "example#EmptyInput": {"type": "structure", "members": {}},
        "example#EmptyOutput": {"type": "structure", "members": {}},
    }


def _plan(
    shapes: dict[str, Any],
    package: str = "greeter",
    integrations: Sequence[CodegenIntegration] = (),
) -> ClientPlan:
    return ClientPlan.from_model(
        load_model({"smithy": "2.0", "shapes": shapes}),
        ClientSettings(package, "1.0.0", None),
        integrations=integrations,
    )


def _generate(output: Path, package: str, shapes: dict[str, Any] | None = None) -> None:
    generator = ClientGenerator(_plan(shapes or _shapes(), package))
    context = generator.context()
    generator.generate(context)
    context.files.commit(output)


def _text(value: str) -> bytes:
    data = value.encode()
    assert len(data) < 24
    return bytes([0x60 + len(data)]) + data


def _cbor_map(values: dict[str, str]) -> bytes:
    """Encode a small map of short strings, enough for test responses."""
    return bytes([0xA0 + len(values)]) + b"".join(
        _text(key) + _text(value) for key, value in values.items()
    )


_HEADERS = [("Content-Type", "application/cbor"), ("smithy-protocol", "rpc-v2-cbor")]


class _Transport:
    def __init__(
        self,
        status: int = 200,
        body: bytes = b"",
        headers: list[tuple[str, str]] = _HEADERS,
    ) -> None:
        self.status = status
        self.body = body
        self.headers = headers
        self.requests: list[HTTPRequest] = []

    def __deepcopy__(self, memo: dict[int, Any]) -> "_Transport":
        # Clients copy their config, transport included. Keep one recorder.
        return self

    def _respond(self, request: HTTPRequest, body: Any) -> HTTPResponse:
        self.requests.append(request)
        return HTTPResponse(
            status=self.status, fields=tuples_to_fields(self.headers), body=body
        )

    def send(
        self,
        request: HTTPRequest,
        *,
        context: Any = None,
        request_config: HTTPRequestConfiguration | None = None,
    ) -> HTTPResponse:
        return self._respond(request, self.body)


class _AsyncTransport(_Transport):
    async def send(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        request: HTTPRequest,
        *,
        context: Any = None,
        request_config: HTTPRequestConfiguration | None = None,
    ) -> HTTPResponse:
        return self._respond(request, AsyncBytesReader(self.body))


def _body(request: HTTPRequest) -> bytes:
    body: Any = request.body
    if isinstance(body, bytes | bytearray):
        return bytes(body)
    if hasattr(body, "read"):
        result = body.read()
        return asyncio.run(result) if asyncio.iscoroutine(result) else result
    return b"".join(body) if body else b""


@pytest.fixture(scope="module")
def package(tmp_path_factory: pytest.TempPathFactory) -> ModuleType:
    output = tmp_path_factory.mktemp("client")
    _generate(output, "greeter")
    sys.path.insert(0, str(output / "src"))
    try:
        return importlib.import_module("greeter")
    finally:
        sys.path.remove(str(output / "src"))


def _config(package: ModuleType, transport: _Transport, *, aio: bool) -> Any:
    config = package.AsyncConfig if aio else package.Config
    return config(
        endpoint_uri="https://example.com",
        transport=transport,
        retry_strategy=SimpleRetryStrategy(max_attempts=1),
    )


def test_package_loads_no_clients_or_models_until_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter_lazy")
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_lazy")
    assert not [name for name in sys.modules if name.startswith("greeter_lazy.")]
    assert package.Greeter.__module__ == "greeter_lazy.client"
    assert "greeter_lazy.aio.client" not in sys.modules
    models: Any = sys.modules["greeter_lazy.models"]
    assert not models._registry._classes  # pyright: ignore[reportPrivateUsage]


def test_dashed_package_names_the_distribution_and_imports_with_underscores(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter-dashed")
    project = tomllib.loads((tmp_path / "pyproject.toml").read_text())["project"]
    assert project["name"] == "greeter-dashed"
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_dashed")
    assert package.Greeter.__module__ == "greeter_dashed.client"
    assert package.AsyncGreeter.__module__ == "greeter_dashed.aio.client"


@pytest.mark.parametrize("aio", [False, True])
def test_operation_sends_cbor_request_and_returns_output(
    package: ModuleType, aio: bool
) -> None:
    transport = (_AsyncTransport if aio else _Transport)(
        body=_cbor_map({"greeting": "Hello, Ana"})
    )
    client = (package.AsyncGreeter if aio else package.Greeter)(
        _config(package, transport, aio=aio)
    )
    call = client.greet(name="Ana", friends=[{"name": "Bo"}])
    output = asyncio.run(call) if aio else call

    assert type(output).__name__ == "GreetOutput"
    assert output.greeting == "Hello, Ana"
    (request,) = transport.requests
    assert request.method == "POST"
    assert request.destination.host == "example.com"
    assert request.destination.path == "/service/Greeter/operation/Greet"
    assert request.fields["smithy-protocol"].values == ["rpc-v2-cbor"]
    assert request.fields["content-type"].values == ["application/cbor"]
    assert loads(_body(request)) == {"name": "Ana", "friends": [{"name": "Bo"}]}


@pytest.mark.parametrize("aio", [False, True])
def test_modeled_errors_raise_their_generated_types(
    package: ModuleType, aio: bool
) -> None:
    transport = (_AsyncTransport if aio else _Transport)(
        status=400,
        body=_cbor_map({"__type": "example#InvalidGreeting", "message": "No"}),
    )
    client = (package.AsyncGreeter if aio else package.Greeter)(
        _config(package, transport, aio=aio)
    )
    models: Any = importlib.import_module("greeter.models")
    with pytest.raises(models.InvalidGreeting) as error:
        call = client.greet({"name": "Ana"})
        asyncio.run(call) if aio else call
    assert isinstance(error.value, models.ServiceError)
    assert error.value.message == "No"


def test_unit_input_omits_the_body_and_explicit_empty_input_sends_one(
    package: ModuleType,
) -> None:
    transport = _Transport(body=b"")
    client = package.Greeter(_config(package, transport, aio=False))
    client.ping()
    transport.body = _cbor_map({})
    client.empty()
    ping, empty = transport.requests
    assert not _body(ping)
    with pytest.raises(KeyError):
        ping.fields["content-type"]
    assert loads(_body(empty)) == {}
    assert empty.fields["content-type"].values == ["application/cbor"]


def test_required_keyword_input_is_enforced_before_sending(
    package: ModuleType,
) -> None:
    transport = _Transport()
    client = package.Greeter(_config(package, transport, aio=False))
    with pytest.raises(TypeError, match="name"):
        client.greet()
    assert not transport.requests


def test_generated_client_type_checks_for_consumers(tmp_path: Path) -> None:
    _generate(tmp_path, "greeter_typing")
    (tmp_path / "src" / "consumer.py").write_text(
        "from greeter_typing import AsyncGreeter, Config, Greeter, models\n\n"
        "client = Greeter(Config(endpoint_uri='https://example.com'))\n"
        "output: models.GreetOutput = client.greet(name='Ana', friends=[{'name': 'Bo'}])\n"
        "other: models.GreetOutput = client.greet({'name': 'Ana'})\n"
        "client.ping()\n\n\n"
        "async def call(client: AsyncGreeter) -> models.GreetOutput:\n"
        "    return await client.greet(models.GreetInput(name='Ana'))\n"
    )
    checked = subprocess.run(
        [sys.executable, "-m", "pyright", "src"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr


def _add_basic_auth(shapes: dict[str, Any]) -> None:
    shapes["example#Greeter"]["traits"]["smithy.api#httpBasicAuth"] = {}


def _add_rules(shapes: dict[str, Any]) -> None:
    shapes["example#Greeter"]["traits"]["smithy.rules#endpointRuleSet"] = {}


def _remove_protocol(shapes: dict[str, Any]) -> None:
    del shapes["example#Greeter"]["traits"][_CBOR]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_add_basic_auth, r"Operation example#\w+ requires auth"),
        (_add_rules, "smithy.rules#endpointRuleSet"),
        (_remove_protocol, "has no supported protocol"),
    ],
)
def test_unsupported_models_fail_before_writing_files(
    tmp_path: Path, change: Callable[[dict[str, Any]], None], message: str
) -> None:
    shapes = _shapes()
    change(shapes)
    with pytest.raises(CodegenError, match=message):
        _generate(tmp_path, "greeter_unsupported", shapes)
    assert not any(tmp_path.iterdir())


def test_protocol_selection_must_be_modeled_and_supported() -> None:
    plan = _plan(_shapes())
    for protocol, message in (
        (ShapeId("smithy.protocols", "rpcv2Json"), "is not a trait on service"),
        (ShapeId("smithy.protocols", "rpcv2Cbor"), None),
    ):
        settings = ClientSettings("greeter", "1.0.0", None, protocol=protocol)
        generator = ClientGenerator(ClientPlan.from_model(plan.model, settings))
        context = generator.context()
        if message is None:
            generator.generate(context)
        else:
            with pytest.raises(CodegenError, match=message):
                generator.generate(context)


def test_client_optional_input_members_may_be_omitted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    shapes["example#GreetInput"]["members"]["name"]["traits"][
        "smithy.api#clientOptional"
    ] = {}
    _generate(tmp_path, "greeter_client_optional", shapes)
    stub = (tmp_path / "src/greeter_client_optional/models.pyi").read_text()
    assert "name: str | None\n" in stub
    assert "Required[" not in stub

    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_client_optional")
    transport = _Transport(body=_cbor_map({}))
    package.Greeter(_config(package, transport, aio=False)).greet()
    (request,) = transport.requests
    assert loads(_body(request)) == {}


def test_configs_can_turn_off_modeled_host_prefixes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path / "plain", "greeter_no_prefix")
    config = (tmp_path / "plain/src/greeter_no_prefix/config.py").read_text()
    assert "disable_host_prefix_injection" not in config

    shapes = _shapes()
    shapes["example#Ping"].setdefault("traits", {})["smithy.api#endpoint"] = {
        "hostPrefix": "data."
    }
    _generate(tmp_path / "prefix", "greeter_prefix", shapes)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "prefix/src")
    )
    package = importlib.import_module("greeter_prefix")
    hosts: list[str] = []
    for disable in (None, True):
        transport = _Transport(body=_cbor_map({}))
        config = _config(package, transport, aio=False)
        config.disable_host_prefix_injection = disable
        package.Greeter(config).ping()
        hosts.extend(request.destination.host for request in transport.requests)
    assert hosts == ["data.example.com", "example.com"]


def test_streaming_blob_inputs_get_a_dictionary_form_per_client(
    tmp_path: Path,
) -> None:
    shapes = _shapes()
    shapes["example#GreetInput"]["members"]["data"] = {"target": "example#Stream"}
    shapes["example#Stream"] = {"type": "blob", "traits": {"smithy.api#streaming": {}}}
    _generate(tmp_path, "greeter_streaming", shapes)
    source = tmp_path / "src/greeter_streaming"
    stub = (source / "models.pyi").read_text()
    assert "class GreetInputDict(TypedDict, total=False):" in stub
    assert "class AsyncGreetInputDict(TypedDict, total=False):" in stub
    assert "SyncStreamingBlob\n" in stub
    assert "SyncStreamingBlob | None" not in stub
    assert "models.AsyncGreetInputDict" in (source / "aio/client.py").read_text()
    sync_client = (source / "client.py").read_text()
    assert "models.GreetInputDict" in sync_client
    assert "AsyncGreetInputDict" not in sync_client


def test_configs_get_request_compression_fields_when_an_operation_compresses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path / "plain", "greeter_uncompressed")
    config = (tmp_path / "plain/src/greeter_uncompressed/config.py").read_text()
    assert "request_compression" not in config

    shapes = _shapes()
    shapes["example#Ping"].setdefault("traits", {})["smithy.api#requestCompression"] = {
        "encodings": ["gzip"]
    }
    _generate(tmp_path / "gzip", "greeter_compressed", shapes)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "gzip/src")
    )
    package = importlib.import_module("greeter_compressed")
    for aio in (False, True):
        config = _config(package, _Transport(), aio=aio)
        assert config.disable_request_compression is False
        assert config.request_min_compression_size_bytes == 10240
    config = package.Config(
        disable_request_compression=True, request_min_compression_size_bytes=0
    )
    assert config.disable_request_compression is True
    assert config.request_min_compression_size_bytes == 0


def _event_stream_shapes(side: str) -> dict[str, Any]:
    shapes = _shapes()
    shapes[f"example#Greet{side}"]["members"]["events"] = {"target": "example#Events"}
    shapes["example#Tick"] = {
        "type": "structure",
        "members": {"label": {"target": "smithy.api#String"}},
    }
    shapes["example#Events"] = {
        "type": "union",
        "members": {"tick": {"target": "example#Tick"}},
        "traits": {"smithy.api#streaming": {}},
    }
    return shapes


def test_output_event_stream_operations_are_generated_on_both_clients(
    tmp_path: Path,
) -> None:
    _generate(tmp_path, "greeter_events", _event_stream_shapes("Output"))
    source = tmp_path / "src/greeter_events"
    aio = (source / "aio/client.py").read_text()
    assert "AsyncOutputEventStream[Events, GreetOutput]" in aio
    assert "return await pipeline.output_stream(" in aio
    assert "_EventsDeserializer().deserialize" in aio
    sync = (source / "client.py").read_text()
    assert "OutputEventStream[Events, GreetOutput]" in sync
    assert "from smithy_core.eventstream import OutputEventStream" in sync
    assert "pipeline, call = self._prepare_call(" in sync
    assert "return pipeline.output_stream(" in sync
    assert "_EventsDeserializer().deserialize" in sync
    assert "await" not in sync
    assert "smithy_core.aio" not in sync
    pyproject = (tmp_path / "pyproject.toml").read_text()
    assert '"smithy-aws-core[eventstream]~=' in pyproject


def test_input_event_stream_operations_are_async_only(tmp_path: Path) -> None:
    _generate(tmp_path, "greeter_input_events", _event_stream_shapes("Input"))
    source = tmp_path / "src/greeter_input_events"
    aio = (source / "aio/client.py").read_text()
    assert "AsyncInputEventStream[Events, GreetOutput]" in aio
    sync = (source / "client.py").read_text()
    assert "def greet(" not in sync
    assert "def ping(" in sync
    fixture = (tmp_path / "tests/_typecheck.py").read_text()
    async_calls, sync_calls = fixture.split("def check_sync_calls(")
    assert "await client.greet(" in async_calls
    assert "client.greet(" not in sync_calls
    assert "client.ping(" in sync_calls


def _runtime_dependencies(output: Path) -> list[str]:
    project = tomllib.loads((output / "pyproject.toml").read_text())
    return project["project"]["dependencies"]


def _event_frame(event_type: str, payload: dict[str, str]) -> bytes:
    from smithy_aws_event_stream.events import EventMessage

    return EventMessage(
        headers={
            ":message-type": "event",
            ":event-type": event_type,
            ":content-type": "application/cbor",
        },
        payload=_cbor_map(payload),
    ).encode()


def test_sync_client_receives_output_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter_sync_events", _event_stream_shapes("Output"))
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_sync_events")
    models: Any = importlib.import_module("greeter_sync_events.models")
    body = b"".join(
        (
            _event_frame("initial-response", {"greeting": "Hello, Ana"}),
            _event_frame("tick", {"label": "one"}),
            _event_frame("tick", {"label": "two"}),
        )
    )
    transport = _Transport(
        body=body,
        headers=[
            ("Content-Type", "application/vnd.amazon.eventstream"),
            ("smithy-protocol", "rpc-v2-cbor"),
        ],
    )
    client = package.Greeter(_config(package, transport, aio=False))
    with client.greet(name="Ana") as stream:
        assert stream.output.greeting == "Hello, Ana"
        events = list(stream.output_stream)
    assert events == [
        models.EventsTick(models.Tick(label="one")),
        models.EventsTick(models.Tick(label="two")),
    ]
    (request,) = transport.requests
    assert request.fields["Accept"].as_string() == "application/vnd.amazon.eventstream"


def test_rpcv2_json_service_sends_json_and_requires_the_json_extra(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"] = {"smithy.protocols#rpcv2Json": {}}
    _generate(tmp_path, "greeter_json", shapes)
    requirements = _runtime_dependencies(tmp_path)
    assert f"smithy-http[aiohttp, json, urllib3]{SMITHY_HTTP.specifier}" in requirements
    assert not any("cbor" in req for req in requirements)

    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_json")
    transport = _Transport(
        body=b'{"greeting": "Hello, Ana"}',
        headers=[
            ("Content-Type", "application/json"),
            ("smithy-protocol", "rpc-v2-json"),
        ],
    )
    output = package.Greeter(_config(package, transport, aio=False)).greet(name="Ana")
    assert output.greeting == "Hello, Ana"
    (request,) = transport.requests
    assert request.fields["smithy-protocol"].values == ["rpc-v2-json"]
    assert json.loads(_body(request)) == {"name": "Ana"}


def test_a_service_with_both_protocols_uses_the_first_by_shape_id() -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["smithy.protocols#rpcv2Json"] = {}
    plan = _plan(shapes)
    assert plan.selection.service is not None
    selected = select_protocol(plan.selection.service, None)
    assert selected.protocol_id == ShapeId("smithy.protocols", "rpcv2Cbor")
    settings = ClientSettings(
        "greeter", "1.0.0", None, protocol=ShapeId("smithy.protocols", "rpcv2Json")
    )
    model = load_model({"smithy": "2.0", "shapes": shapes})
    generator = ClientGenerator(ClientPlan.from_model(model, settings))
    generator.generate(generator.context())


_JSON_HEADERS = [
    ("Content-Type", "application/json"),
    ("smithy-protocol", "rpc-v2-json"),
]


class _PagedTransport(_Transport):
    """Answers each request with the next response, and fails past the last."""

    def __init__(self, *bodies: bytes) -> None:
        super().__init__(headers=_JSON_HEADERS)
        self._bodies = list(bodies)

    def send(
        self,
        request: HTTPRequest,
        *,
        context: Any = None,
        request_config: HTTPRequestConfiguration | None = None,
    ) -> HTTPResponse:
        if not self._bodies:
            raise AssertionError(f"unexpected request {len(self.requests) + 1}")
        return self._respond(request, self._bodies.pop(0))


def _paginated_shapes() -> dict[str, Any]:
    shapes = _shapes()
    service = shapes["example#Greeter"]
    service["traits"] = {
        "smithy.protocols#rpcv2Json": {},
        "smithy.api#paginated": {
            "inputToken": "nextToken",
            "outputToken": "nextToken",
            "pageSize": "maxResults",
        },
    }
    service["operations"].append({"target": "example#ListThings"})
    shapes["example#ListThings"] = {
        "type": "operation",
        "input": {"target": "example#ListThingsInput"},
        "output": {"target": "example#ListThingsOutput"},
        "traits": {
            "smithy.api#readonly": {},
            "smithy.api#paginated": {"items": "things"},
        },
    }
    shapes["example#ListThingsInput"] = {
        "type": "structure",
        "members": {
            "filter": {"target": "smithy.api#String"},
            "nextToken": {"target": "smithy.api#String"},
            "maxResults": {"target": "smithy.api#Integer"},
        },
    }
    shapes["example#ListThingsOutput"] = {
        "type": "structure",
        "members": {
            "nextToken": {"target": "smithy.api#String"},
            "things": {"target": "example#Things"},
        },
    }
    shapes["example#Things"] = {
        "type": "list",
        "member": {"target": "smithy.api#String"},
    }
    return shapes


def test_paginator_lazily_requests_pages_until_the_output_token_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter_paginated", _paginated_shapes())
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_paginated")
    transport = _PagedTransport(
        b'{"things": ["a", "b"], "nextToken": "t1"}',
        b'{"things": [], "nextToken": "t2"}',
        b'{"things": ["c"]}',
    )
    client = package.Greeter(_config(package, transport, aio=False))

    pages = client.paginate_list_things(filter="f", max_results=2)
    assert not transport.requests
    assert iter(pages) is pages

    # An empty page with a token continues. A page without one ends.
    assert [(type(page).__name__, page.things, page.next_token) for page in pages] == [
        ("ListThingsOutput", ["a", "b"], "t1"),
        ("ListThingsOutput", [], "t2"),
        ("ListThingsOutput", ["c"], None),
    ]
    assert [json.loads(_body(request)) for request in transport.requests] == [
        {"filter": "f", "maxResults": 2},
        {"filter": "f", "maxResults": 2, "nextToken": "t1"},
        {"filter": "f", "maxResults": 2, "nextToken": "t2"},
    ]
    assert next(pages, None) is None
    assert len(transport.requests) == 3


class _AsyncPagedTransport(_PagedTransport):
    async def send(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        request: HTTPRequest,
        *,
        context: Any = None,
        request_config: HTTPRequestConfiguration | None = None,
    ) -> HTTPResponse:
        response = super().send(request, request_config=request_config, context=context)
        response.body = AsyncBytesReader(response.body)  # pyright: ignore[reportArgumentType]
        return response


def _scan_shapes() -> dict[str, Any]:
    """Adds pagination exercising names, nested paths, maps, and unions.

    ``PaginateListThings`` takes the name ``ListThings``'s paginator prefers.
    ``ScanItems`` overrides the service's tokens with a keyword-named input
    token and nested map outputs. ``Count`` inherits every setting and has no
    items.
    """
    shapes = _paginated_shapes()
    operations = shapes["example#Greeter"]["operations"]
    for name in ("PaginateListThings", "ScanItems", "Count"):
        operations.append({"target": f"example#{name}"})
        shapes[f"example#{name}"] = {
            "type": "operation",
            "input": {"target": f"example#{name}Input"},
            "output": {"target": f"example#{name}Output"},
        }
        shapes[f"example#{name}Input"] = {"type": "structure", "members": {}}
        shapes[f"example#{name}Output"] = {"type": "structure", "members": {}}
    shapes["example#ScanItems"]["traits"] = {
        "smithy.api#paginated": {
            "inputToken": "from",
            "outputToken": "page.lastKey",
            "pageSize": "limit",
            "items": "page.entries",
        }
    }
    shapes["example#ScanItemsInput"]["members"] = {
        "from": {"target": "example#Key"},
        "limit": {"target": "smithy.api#Integer"},
    }
    shapes["example#ScanItemsOutput"]["members"] = {
        "page": {"target": "example#ScanPage"}
    }
    shapes["example#ScanPage"] = {
        "type": "structure",
        "members": {
            "lastKey": {"target": "example#Key"},
            "entries": {"target": "example#Entries"},
        },
    }
    shapes["example#Key"] = {
        "type": "map",
        "key": {"target": "smithy.api#String"},
        "value": {"target": "example#AttributeValue"},
    }
    shapes["example#AttributeValue"] = {
        "type": "union",
        "members": {
            "s": {"target": "smithy.api#String"},
            "b": {"target": "smithy.api#Blob"},
        },
    }
    shapes["example#Entries"] = {
        "type": "map",
        "key": {"target": "smithy.api#String"},
        "value": {"target": "example#Thing"},
        "traits": {"smithy.api#sparse": {}},
    }
    shapes["example#Thing"] = {
        "type": "structure",
        "members": {"name": {"target": "smithy.api#String"}},
    }
    shapes["example#Count"]["traits"] = {"smithy.api#paginated": {}}
    shapes["example#CountInput"]["members"] = {
        "nextToken": {"target": "smithy.api#String"},
        "maxResults": {"target": "smithy.api#Integer"},
    }
    shapes["example#CountOutput"]["members"] = {
        "nextToken": {"target": "smithy.api#String"},
        "total": {"target": "smithy.api#Integer"},
    }
    return shapes


def test_paginators_type_check_with_their_page_and_item_types(
    tmp_path: Path,
) -> None:
    shapes = _scan_shapes()
    # An input member named like the SDK option is escaped, so the SDK keyword
    # and the input's dictionary keys don't overlap.
    shapes["example#CountInput"]["members"]["stopOnSameToken"] = {
        "target": "smithy.api#String"
    }
    _generate(tmp_path, "greeter_pages_typing", shapes)
    (tmp_path / "pyrightconfig.json").write_text(
        json.dumps({"typeCheckingMode": "strict", "enableExperimentalFeatures": True})
    )
    (tmp_path / "src" / "consumer.py").write_text(
        # An ignore comment that hides no error is itself an error.
        "# pyright: reportUnnecessaryTypeIgnoreComment=true\n"
        "from typing import assert_type\n\n"
        "from smithy_core.aio.pagination import AsyncItemPaginator, AsyncPaginator\n"
        "from smithy_core.pagination import ItemPaginator, Paginator\n\n"
        "from greeter_pages_typing import AsyncGreeter, Config, Greeter, models\n\n"
        "type Entry = tuple[str, models.Thing | None]\n"
        "client = Greeter(Config(endpoint_uri='https://example.com'))\n"
        "assert_type(client.paginate_list_things(), models.PaginateListThingsOutput)\n"
        "assert_type(\n"
        "    client.paginate_list_things_(filter='f', max_results=1),\n"
        "    ItemPaginator[models.ListThingsOutput, str],\n"
        ")\n"
        "scan = client.paginate_scan_items({'from_': {'k': {'s': 'v'}}})\n"
        "assert_type(scan, ItemPaginator[models.ScanItemsOutput, Entry])\n"
        "for page in scan:\n"
        "    assert_type(page, models.ScanItemsOutput)\n"
        "for entry in client.paginate_scan_items(models.ScanItemsInput()).items():\n"
        "    assert_type(entry, Entry)\n"
        "assert_type(client.paginate_count(), Paginator[models.CountOutput])\n"
        "polled = client.paginate_count(next_token='t', stop_on_same_token=False)\n"
        "assert_type(polled, Paginator[models.CountOutput])\n"
        "modeled = client.paginate_count(\n"
        "    stop_on_same_token_='t', stop_on_same_token=False\n"
        ")\n"
        "assert_type(modeled, Paginator[models.CountOutput])\n"
        "assert_type(client.count({'stop_on_same_token_': 't'}), models.CountOutput)\n"
        "client.paginate_count(stop_on_same_token='no')  # pyright: ignore\n"
        "client.paginate_count({}, stop_on_same_token=None)  # pyright: ignore\n"
        "client.paginate_count({'stop_on_same_token': 't'})  # pyright: ignore\n"
        "client.count(stop_on_same_token='t')  # pyright: ignore\n\n\n"
        "async def run(client: AsyncGreeter) -> None:\n"
        "    count = client.paginate_count(next_token='t')\n"
        "    assert_type(count, AsyncPaginator[models.CountOutput])\n"
        "    request = models.ScanItemsInput()\n"
        "    scan = client.paginate_scan_items(request, stop_on_same_token=False)\n"
        "    assert_type(scan, AsyncItemPaginator[models.ScanItemsOutput, Entry])\n"
        "    things = client.paginate_list_things_()\n"
        "    assert_type(things, AsyncItemPaginator[models.ListThingsOutput, str])\n"
        "    async for thing in things.items():\n"
        "        assert_type(thing, str)\n"
    )
    checked = subprocess.run(
        [sys.executable, "-m", "pyright", "src"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr


class _AddToken:
    """A per-call plugin whose interceptor changes the request token in place.

    It changes the token's string union values and adds an entry.
    """

    def __init__(self, models: Any) -> None:
        self.models = models
        self.calls = 0

    def __call__(self, config: Any) -> None:
        self.calls += 1
        models = self.models

        class Interceptor(SmithyInterceptor[Any, Any, Any, Any]):
            def modify_before_serialization(self, context: InputContext[Any]) -> Any:
                token = context.request.from_
                if token is not None:
                    for value in token.values():
                        if isinstance(value, models.AttributeValueS):
                            value.value = "changed"
                    token["extra"] = models.AttributeValueS(value="x")
                return context.request

        config.interceptors.append(Interceptor())


@pytest.mark.parametrize("aio", [False, True], ids=["sync", "async"])
async def test_union_map_tokens_are_isolated_and_compared_by_value(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, aio: bool
) -> None:
    name = "greeter_scan_aio" if aio else "greeter_scan"
    _generate(tmp_path, name, _scan_shapes())
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module(name)
    models: Any = importlib.import_module(f"{name}.models")
    key = base64.b64encode(b"\x00k1").decode()
    bodies = (
        json.dumps(
            {
                "page": {
                    "lastKey": {"id": {"b": key}},
                    "entries": {"a": {"name": "x"}, "b": None},
                }
            }
        ).encode(),
        json.dumps({"page": {"lastKey": {"id": {"b": key}}}}).encode(),
    )
    transport = (_AsyncPagedTransport if aio else _PagedTransport)(*bodies)
    client = (package.AsyncGreeter if aio else package.Greeter)(
        _config(package, transport, aio=aio)
    )
    plugin = _AddToken(models)
    value = models.AttributeValueS(value="original")
    initial = {"id": value}
    request = models.ScanItemsInput(from_=initial, limit=5)
    pages = client.paginate_scan_items(request, plugins=[plugin])
    # A change to the caller's token after the paginator is made is not sent.
    initial["late"] = models.AttributeValueS(value="late")

    async def advance() -> Any:
        return await anext(pages) if aio else next(pages)

    first = await advance()
    # The interceptor's changes to the first request reached neither the
    # caller's map nor its union values.
    assert initial == {"id": value, "late": models.AttributeValueS(value="late")}
    assert value == models.AttributeValueS(value="original")
    assert first.page.last_key == {"id": models.AttributeValueB(value=b"\x00k1")}
    assert first.page.entries == {"a": models.Thing(name="x"), "b": None}
    first.page.last_key["id"].value = b"changed by caller"
    second = await advance()
    # The second response repeats the token its request sent, so pagination ends
    # after it. The interceptor's addition to that request changed neither the
    # stored token nor the comparison.
    assert second.page.last_key == {"id": models.AttributeValueB(value=b"\x00k1")}
    if aio:
        with pytest.raises(StopAsyncIteration):
            await anext(pages)
    else:
        assert next(pages, None) is None
    assert [json.loads(_body(request)) for request in transport.requests] == [
        {"limit": 5, "from": {"id": {"s": "changed"}, "extra": {"s": "x"}}},
        {"limit": 5, "from": {"id": {"b": key}, "extra": {"s": "x"}}},
    ]
    assert plugin.calls == 2


def test_paginator_input_styles_validate_early_and_copy_the_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter_pages_input", _scan_shapes())
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_pages_input")
    models: Any = importlib.import_module("greeter_pages_input.models")
    transport = _PagedTransport(*[b'{"total": 1}'] * 3)
    client = package.Greeter(_config(package, transport, aio=False))

    request = models.CountInput(next_token="start", max_results=3)
    values = {"next_token": "start", "max_results": 3}
    for pages in (
        client.paginate_count(request),
        client.paginate_count(values),
        client.paginate_count(**values),
    ):
        assert [page.total for page in pages] == [1]
    assert request == models.CountInput(next_token="start", max_results=3)
    assert values == {"next_token": "start", "max_results": 3}
    assert [json.loads(_body(sent)) for sent in transport.requests] == [
        {"nextToken": "start", "maxResults": 3}
    ] * 3

    with pytest.raises(TypeError, match="unknown"):
        client.paginate_count(unknown=1)
    with pytest.raises(TypeError, match="not both"):
        client.paginate_count(request, max_results=1)
    assert len(transport.requests) == 3


@pytest.mark.parametrize("aio", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("style", ["keywords", "model", "dict"])
async def test_paginators_continue_on_repeated_tokens_when_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, aio: bool, style: str
) -> None:
    name = f"greeter_pages_poll_{style}" + ("_aio" if aio else "")
    _generate(tmp_path, name, _paginated_shapes())
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module(name)
    models: Any = importlib.import_module(f"{name}.models")
    # The first response repeats the starting token, and the second repeats the
    # token its request sent.
    bodies = (b'{"nextToken": "t1"}', b'{"nextToken": "t1"}', b'{"things": ["a"]}')
    transport = (_AsyncPagedTransport if aio else _PagedTransport)(*bodies)
    client = (package.AsyncGreeter if aio else package.Greeter)(
        _config(package, transport, aio=aio)
    )
    calls: list[object] = []
    options: dict[str, Any] = {"plugins": [calls.append], "stop_on_same_token": False}
    values = {"filter": "f", "next_token": "t1"}
    if style == "keywords":
        pages = client.paginate_list_things(**values, **options)
    elif style == "model":
        pages = client.paginate_list_things(models.ListThingsInput(**values), **options)
    else:
        pages = client.paginate_list_things(values, **options)

    collected = [page async for page in pages] if aio else list(pages)
    assert [page.next_token for page in collected] == ["t1", "t1", None]
    # The SDK option is not sent.
    assert [json.loads(_body(request)) for request in transport.requests] == [
        {"filter": "f", "nextToken": "t1"}
    ] * 3
    assert len(calls) == 3


@pytest.mark.parametrize("aio", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("style", ["keywords", "model", "dict"])
async def test_input_members_named_like_the_sdk_option_are_escaped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, aio: bool, style: str
) -> None:
    # A modeled stopOnSameToken, also the input token, and a sibling already named
    # like its escape. Output members keep their names.
    shapes = _scan_shapes()
    members = shapes["example#CountInput"]["members"]
    members["stopOnSameToken"] = {"target": "smithy.api#String"}
    members["stop_on_same_token_"] = {"target": "smithy.api#String"}
    shapes["example#Count"]["traits"] = {
        "smithy.api#paginated": {"inputToken": "stopOnSameToken"}
    }
    output = shapes["example#CountOutput"]["members"]
    output["stopOnSameToken"] = {"target": "smithy.api#String"}
    name = f"greeter_pages_names_{style}" + ("_aio" if aio else "")
    _generate(tmp_path, name, shapes)
    # Neither the generated model nor the ordinary call depends on the paginator's
    # input style, so the model is checked once and the call once per mode.
    keywords = style == "keywords"
    if keywords and not aio:
        stub = (tmp_path / "src" / name / "models.pyi").read_text()
        typed_dict = stub.split("class CountInputDict(")[1].split("\nclass ")[0]
        assert "stop_on_same_token__: str | None" in typed_dict
        assert "stop_on_same_token_: str | None" in typed_dict
        assert "stop_on_same_token: " not in typed_dict

    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module(name)
    models: Any = importlib.import_module(f"{name}.models")
    # The first response repeats the starting token, which the SDK option allows.
    bodies = [
        b'{"nextToken": "t1", "stopOnSameToken": "out"}',
        b'{"nextToken": "t2"}',
        b"{}",
    ]
    if keywords:
        bodies.append(b"{}")
    transport = (_AsyncPagedTransport if aio else _PagedTransport)(*bodies)
    client = (package.AsyncGreeter if aio else package.Greeter)(
        _config(package, transport, aio=aio)
    )
    values = {"stop_on_same_token__": "t1", "stop_on_same_token_": "s"}
    if style == "keywords":
        pages = client.paginate_count(**values, stop_on_same_token=False)
    elif style == "model":
        request = models.CountInput(**values)
        pages = client.paginate_count(request, stop_on_same_token=False)
    else:
        pages = client.paginate_count(values, stop_on_same_token=False)

    collected = [page async for page in pages] if aio else list(pages)
    assert [page.next_token for page in collected] == ["t1", "t2", None]
    assert collected[0].stop_on_same_token == "out"
    expected: list[dict[str, str]] = [
        {"stopOnSameToken": "t1", "stop_on_same_token_": "s"},
        {"stopOnSameToken": "t1", "stop_on_same_token_": "s"},
        {"stopOnSameToken": "t2", "stop_on_same_token_": "s"},
    ]
    if keywords:
        # The ordinary operation method takes the same escaped field.
        if aio:
            await client.count(stop_on_same_token__="x")
        else:
            client.count(stop_on_same_token__="x")
        expected.append({"stopOnSameToken": "x"})
    assert [json.loads(_body(request)) for request in transport.requests] == expected


@pytest.mark.parametrize("target", ["Byte", "Short", "Long"])
def test_page_size_may_target_any_integral_type(target: str) -> None:
    shapes = _scan_shapes()
    integral = f"smithy.api#{target}"
    # Count inherits the service's pageSize, and ScanItems names its own.
    shapes["example#CountInput"]["members"]["maxResults"]["target"] = integral
    shapes["example#ScanItemsInput"]["members"]["limit"]["target"] = integral
    generator = ClientGenerator(_plan(shapes))
    generator.generate(generator.context())


def test_paginated_clients_load_no_models_until_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter_pages_lazy", _scan_shapes())
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    importlib.import_module("greeter_pages_lazy.client")
    importlib.import_module("greeter_pages_lazy.aio.client")
    models: Any = sys.modules["greeter_pages_lazy.models"]
    assert not models._registry._classes  # pyright: ignore[reportPrivateUsage]


def _set_scan(**settings: str) -> Callable[[dict[str, Any]], None]:
    def change(shapes: dict[str, Any]) -> None:
        shapes["example#ScanItems"]["traits"]["smithy.api#paginated"].update(settings)

    return change


def _drop_service_tokens(shapes: dict[str, Any]) -> None:
    del shapes["example#Greeter"]["traits"]["smithy.api#paginated"]["inputToken"]


def _set_service(**settings: str) -> Callable[[dict[str, Any]], None]:
    def change(shapes: dict[str, Any]) -> None:
        shapes["example#Greeter"]["traits"]["smithy.api#paginated"].update(settings)

    return change


def _string_count_page_size(shapes: dict[str, Any]) -> None:
    shapes["example#CountInput"]["members"]["maxResults"]["target"] = (
        "smithy.api#String"
    )


def _string_scan_input_token(shapes: dict[str, Any]) -> None:
    shapes["example#ScanItemsInput"]["members"]["from"]["target"] = "smithy.api#String"


def _map_count_input_token(shapes: dict[str, Any]) -> None:
    shapes["example#CountInput"]["members"]["nextToken"]["target"] = "example#Key"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_drop_service_tokens, "example#Count needs an inputToken"),
        (_set_scan(inputToken="limitless"), "inputToken 'limitless'"),
        (
            _set_scan(inputToken="limit"),
            "example#ScanItems has inputToken 'limit' targeting a integer",
        ),
        (
            _string_scan_input_token,
            "example#ScanItems has inputToken 'from' targeting a string, but "
            "outputToken 'page.lastKey' targets a map",
        ),
        (
            _map_count_input_token,
            "example#Count has inputToken 'nextToken' targeting a map, but "
            "outputToken 'nextToken' targets a string",
        ),
        (_set_scan(outputToken="page.missing"), "'missing' is not a member"),
        (_set_scan(outputToken="page.lastKey.id"), "'id' is not a member"),
        (_set_scan(outputToken="page"), "outputToken 'page' targeting a structure"),
        (_set_scan(items="page.lastKey.x"), "'x' is not a member"),
        (_set_scan(items="page"), "items 'page' targeting a structure"),
        # An inherited pageSize, then an operation's own, that isn't a member.
        (
            _set_service(pageSize="pageLimit"),
            "example#Count names pageSize 'pageLimit'",
        ),
        (_set_scan(pageSize="size"), "example#ScanItems names pageSize 'size'"),
        # An inherited pageSize, then an operation's own, that isn't an integer.
        (
            _string_count_page_size,
            "example#Count has pageSize 'maxResults' targeting a string",
        ),
        (
            _set_scan(pageSize="from"),
            "example#ScanItems has pageSize 'from' targeting a map",
        ),
    ],
)
def test_unresolvable_pagination_fails_naming_the_operation(
    change: Callable[[dict[str, Any]], None], message: str
) -> None:
    shapes = _scan_shapes()
    change(shapes)
    generator = ClientGenerator(_plan(shapes))
    with pytest.raises(CodegenError, match=message):
        generator.generate(generator.context())


async def test_async_paginator_is_returned_without_awaiting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _generate(tmp_path, "greeter_pages_aio", _paginated_shapes())
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_pages_aio")
    transport = _AsyncPagedTransport(
        b'{"things": ["a"], "nextToken": "t1"}',
        b'{"nextToken": "t2"}',
        b'{"things": ["b"]}',
    )
    client = package.AsyncGreeter(_config(package, transport, aio=True))
    things = client.paginate_list_things(filter="f")
    assert not transport.requests
    assert [thing async for thing in things.items()] == ["a", "b"]
    assert [
        json.loads(_body(request)).get("nextToken") for request in transport.requests
    ] == [
        None,
        "t1",
        "t2",
    ]


def _add_endpoint_rules(shapes: dict[str, Any]) -> None:
    nodes = (-1, 1, -1, 0, 100_000_001, 100_000_002)
    traits = shapes["example#Greeter"]["traits"]
    traits["smithy.rules#clientContextParams"] = {
        "Stage": {"type": "string", "documentation": "The deployment stage."}
    }
    traits["smithy.rules#endpointBdd"] = {
        "version": "1.1",
        "parameters": {
            "Stage": {"type": "string"},
            "Name": {"type": "string"},
            "Op": {"type": "string"},
        },
        "conditions": [{"fn": "isSet", "argv": [{"ref": "Stage"}]}],
        "results": [
            {
                "conditions": [],
                "type": "endpoint",
                "endpoint": {"url": "https://{Name}-{Op}.{Stage}.example.com"},
            },
            {"conditions": [], "type": "error", "error": "Stage is not set"},
        ],
        "root": 2,
        "nodeCount": 2,
        "nodes": base64.b64encode(struct.pack(">6i", *nodes)).decode(),
    }
    shapes["example#GreetInput"]["members"]["name"]["traits"][
        "smithy.rules#contextParam"
    ] = {"name": "Name"}
    shapes["example#Greet"]["traits"]["smithy.rules#staticContextParams"] = {
        "Op": {"value": "greet"}
    }


def test_endpoint_rules_read_config_input_and_operation_parameters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_endpoint_rules(shapes)
    _generate(tmp_path, "greeter_rules", shapes)
    config_source = (tmp_path / "src/greeter_rules/config.py").read_text()
    assert "stage: str | None\n" in config_source
    assert '"The deployment stage."' in config_source

    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_rules")
    transport = _Transport(body=_cbor_map({"greeting": "Hi"}))
    retry = SimpleRetryStrategy(max_attempts=1)
    client = package.Greeter(
        package.Config(stage="beta", transport=transport, retry_strategy=retry)
    )
    client.greet(name="ana")
    (request,) = transport.requests
    assert request.destination.host == "ana-greet.beta.example.com"

    unstaged = package.Greeter(
        package.Config(transport=transport, retry_strategy=retry)
    )
    with pytest.raises(EndpointResolutionError, match="Stage is not set"):
        unstaged.greet(name="ana")


def test_a_service_without_rules_requires_an_endpoint_uri(
    package: ModuleType,
) -> None:
    transport = _Transport()
    client = package.Greeter(
        package.Config(
            transport=transport, retry_strategy=SimpleRetryStrategy(max_attempts=1)
        )
    )
    with pytest.raises(EndpointResolutionError, match="must configure an endpoint"):
        client.ping()
    assert not transport.requests


def _add_endpoint_tests(shapes: dict[str, Any], *inputs: dict[str, Any]) -> None:
    _add_endpoint_rules(shapes)
    traits = shapes["example#Greeter"]["traits"]
    traits["smithy.rules#endpointBdd"]["parameters"]["Region"] = {
        "type": "string",
        "builtIn": "AWS::Region",
        "default": "us-east-1",
        "required": True,
    }
    traits["smithy.rules#endpointTests"] = {
        "version": "1.0",
        "testCases": [
            {
                "documentation": "A case",
                "params": {"Stage": "beta"},
                "expect": {"endpoint": {"url": "https://beta.example.com"}},
                "operationInputs": list(inputs),
            }
        ],
    }


def _endpoint_tests(tmp_path: Path, shapes: dict[str, Any]) -> str:
    _generate(tmp_path, "greeter_endpoint_tests", shapes)
    return (tmp_path / "tests/test_endpoints.py").read_text()


def test_endpoint_tests_set_config_and_keyword_arguments(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_endpoint_tests(
        shapes,
        {
            "operationName": "Greet",
            "builtInParams": {"AWS::Region": "us-east-1"},
            "clientParams": {"Stage": "beta"},
            "operationParams": {"name": "ana", "friends": [{"name": "bo"}]},
        },
    )
    tests = _endpoint_tests(tmp_path, shapes)
    assert '    {"stage": "beta"},\n' in tests
    assert "AsyncGreeter.greet,\n" in tests
    assert '{"name": "ana", "friends": [{"name": "bo"}]},' in tests
    # A built-in at its default needs no config field.
    assert "mark.skip" not in tests
    project = tomllib.loads((tmp_path / "pyproject.toml").read_text())
    requirements = project["dependency-groups"]["test"]
    assert f"smithy-test{SMITHY_TEST.specifier}" in requirements
    assert f"pytest-asyncio{PYTEST_ASYNCIO.specifier}" in requirements


def test_endpoint_tests_skip_inputs_the_client_cannot_express(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#GreetInput"]["members"]["photo"] = {"target": "smithy.api#Blob"}
    _add_endpoint_tests(
        shapes,
        {
            "operationName": "Greet",
            "builtInParams": {"AWS::Region": "us-west-2"},
            "clientParams": {"Other": "x"},
            "operationParams": {"name": "ana", "photo": "abc"},
        },
    )
    tests = _endpoint_tests(tmp_path, shapes)
    assert (
        'marks=mark.skip(reason="No config field sets the built-in AWS::Region; '
        "Other is not a client context parameter; "
        "Endpoint tests can't set blob values\"),"
    ) in tests


@pytest.mark.parametrize(
    ("operation_input", "message"),
    [
        ({"operationName": "Missing"}, "operation Missing is not in service"),
        (
            {"operationName": "Greet", "operationParams": {"nope": 1}},
            "sets nope, which it doesn't have",
        ),
    ],
)
def test_endpoint_tests_reject_unknown_operations_and_members(
    tmp_path: Path, operation_input: dict[str, Any], message: str
) -> None:
    shapes = _shapes()
    _add_endpoint_tests(shapes, operation_input)
    with pytest.raises(CodegenError, match=message):
        _generate(tmp_path, "greeter_bad_endpoint_tests", shapes)


def test_services_without_endpoint_tests_get_no_test_module(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_endpoint_rules(shapes)
    _generate(tmp_path, "greeter_no_endpoint_tests", shapes)
    assert not (tmp_path / "tests/test_endpoints.py").exists()


def _add_smoke_tests(shapes: dict[str, Any]) -> None:
    shapes["example#Greet"]["traits"]["smithy.test#smokeTests"] = [
        {
            "id": "GreetInvalid",
            "params": {"name": "ana", "friends": [{"name": "bo"}]},
            "expect": {"failure": {"errorId": "example#InvalidGreeting"}},
        },
        {"id": "GreetFailure", "params": {"name": "x"}, "expect": {"failure": {}}},
    ]
    shapes["example#Ping"]["traits"] = {
        "smithy.test#smokeTests": [
            {"id": "PingSuccess", "expect": {"success": {}}},
            {
                "id": "PingVendor",
                "vendorParams": {"color": "blue"},
                "vendorParamsShape": "example#VendorParams",
                "expect": {"success": {}},
            },
        ]
    }


def test_smoke_tests_run_against_the_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_smoke_tests(shapes)
    _generate(tmp_path, "greeter_smoke", shapes)
    tests_source = (tmp_path / "tests/smoke/test_smoke.py").read_text()
    assert (
        '@mark.skip(reason="No integration reads the vendor params '
        'example#VendorParams")'
    ) in tests_source
    assert 'await client.greet(name="ana", friends=[Person(name="bo")])' in tests_source
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "tests/smoke")
    )
    package = importlib.import_module("greeter_smoke")
    tests = importlib.import_module("test_smoke")
    error = _cbor_map({"__type": "example#InvalidGreeting"})
    responses = {
        "test_greet_invalid": (400, error),
        "test_greet_failure": (500, _cbor_map({})),
        "test_ping_success": (200, _cbor_map({})),
    }

    async def run(name: str, status: int, body: bytes) -> list[HTTPRequest]:
        config = package.AsyncConfig(
            endpoint_uri="https://example.com",
            retry_strategy=SimpleRetryStrategy(max_attempts=1),
        )
        async with package.AsyncGreeter(config=config) as client:
            controller = await mock_async(client)
            controller.expect_request().respond_with(status, dict(_HEADERS), body)

            async def smoke_client(**fields: Any) -> Any:
                assert fields == {}
                return client

            await getattr(tests, name)(smoke_client)
        return controller.requests

    for name, (status, body) in responses.items():
        (request,) = asyncio.run(run(name, status, body))
        assert request.destination.host == "example.com"

    class _TimeOut(SmithyInterceptor[Any, Any, Any, Any]):
        def read_before_transmit(self, context: Any) -> None:
            raise ClientTimeoutError(message="no response")

    async def run_without_response() -> None:
        config = package.AsyncConfig(
            endpoint_uri="https://example.com",
            retry_strategy=SimpleRetryStrategy(max_attempts=1),
            interceptors=[_TimeOut()],
        )
        async with package.AsyncGreeter(config=config) as client:

            async def smoke_client(**fields: Any) -> Any:
                return client

            await tests.test_greet_failure(smoke_client)

    with pytest.raises(AssertionError):
        asyncio.run(run_without_response())


def _add_value_smoke_test(shapes: dict[str, Any], *, documents: bool) -> None:
    http_date = {"smithy.api#timestampFormat": "http-date"}
    shapes["example#Greeter"]["operations"].append({"target": "example#Put"})
    params: dict[str, Any] = {
        "blob": "data",
        "at": "2026-01-02T03:04:05Z",
        "epoch": 1.5,
        "httpDate": "Fri, 02 Jan 2026 03:04:05 GMT",
        "amount": 1.5,
        "score": 2,
        "special": "NaN",
        "meta": {"a": [1, 2]},
        "detail": {"blob": "x", "at": "2026-01-02T03:04:05Z"},
        "times": [1],
        "blobs": {"k": "v"},
        "documents": [{"b": 1}],
    }
    members: dict[str, Any] = {
        "blob": {"target": "smithy.api#Blob"},
        "at": {"target": "smithy.api#Timestamp"},
        "epoch": {"target": "smithy.api#Timestamp"},
        "httpDate": {"target": "smithy.api#Timestamp", "traits": http_date},
        "amount": {"target": "smithy.api#BigDecimal"},
        "score": {"target": "smithy.api#Double"},
        "special": {"target": "smithy.api#Double"},
        "meta": {"target": "smithy.api#Document"},
        "detail": {"target": "example#Detail"},
        "times": {"target": "example#Times"},
        "blobs": {"target": "example#Blobs"},
        "documents": {"target": "example#Documents"},
    }
    if not documents:
        # The rpcv2Cbor protocol of the test service can't serialize documents.
        for name in ("meta", "documents"):
            del members[name]
            del params[name]
    shapes["example#Put"] = {
        "type": "operation",
        "input": {"target": "example#PutInput"},
        "output": {"target": "example#EmptyOutput"},
        "traits": {
            "smithy.test#smokeTests": [
                {
                    "id": "PutValues",
                    "params": params,
                    "expect": {"success": {}},
                }
            ]
        },
    }
    shapes["example#PutInput"] = {"type": "structure", "members": members}
    shapes["example#Detail"] = {
        "type": "structure",
        "members": {
            "blob": {"target": "smithy.api#Blob"},
            "at": {"target": "smithy.api#Timestamp"},
        },
    }
    shapes["example#Times"] = {
        "type": "list",
        "member": {"target": "smithy.api#Timestamp"},
    }
    shapes["example#Blobs"] = {
        "type": "map",
        "key": {"target": "smithy.api#String"},
        "value": {"target": "smithy.api#Blob"},
    }
    shapes["example#Documents"] = {
        "type": "list",
        "member": {"target": "smithy.api#Document"},
    }


def test_smoke_test_values_are_written_from_the_shapes_of_the_input(
    tmp_path: Path,
) -> None:
    shapes = _shapes()
    _add_value_smoke_test(shapes, documents=True)
    _generate(tmp_path, "greeter_values", shapes)
    source = (tmp_path / "tests/smoke/test_smoke.py").read_text()
    noon = "datetime(2026, 1, 2, 3, 4, 5, 0, timezone.utc)"
    for expected in (
        "blob=b'data'",
        f"at={noon}",
        "epoch=datetime(1970, 1, 1, 0, 0, 1, 500000, timezone.utc)",
        f"http_date={noon}",
        'amount=Decimal("1.5")',
        "score=float(2)",
        'special=float("nan")',
        'meta=Document({"a": [1, 2]})',
        f"detail=Detail(blob=b'x', at={noon})",
        "times=[datetime(1970, 1, 1, 0, 0, 1, 0, timezone.utc)]",
        "blobs={\"k\": b'v'}",
        'documents=[Document({"b": 1})]',
    ):
        assert expected in source, expected
    assert "skip" not in source


def test_smoke_test_values_are_accepted_by_the_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_value_smoke_test(shapes, documents=False)
    _generate(tmp_path, "greeter_accepts", shapes)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_accepts")
    spec = importlib.util.spec_from_file_location(
        "greeter_accepts_smoke", tmp_path / "tests/smoke/test_smoke.py"
    )
    assert spec is not None and spec.loader is not None
    tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tests)

    async def run() -> list[HTTPRequest]:
        config = package.AsyncConfig(
            endpoint_uri="https://example.com",
            retry_strategy=SimpleRetryStrategy(max_attempts=1),
        )
        async with package.AsyncGreeter(config=config) as client:
            controller = await mock_async(client)
            controller.expect_request().respond_with(200, dict(_HEADERS), _cbor_map({}))

            async def smoke_client(**fields: Any) -> Any:
                return client

            await tests.test_put_values(smoke_client)
        return controller.requests

    (request,) = asyncio.run(run())
    assert request.destination.host == "example.com"


def test_services_without_smoke_tests_get_no_smoke_module(tmp_path: Path) -> None:
    _generate(tmp_path, "greeter_no_smoke")
    assert not (tmp_path / "tests/smoke").exists()


def _add_api_key(shapes: dict[str, Any], **trait: Any) -> None:
    shapes["example#Greeter"]["traits"]["smithy.api#httpApiKeyAuth"] = trait or {
        "name": "key",
        "in": "query",
    }


def test_api_key_auth_signs_requests_in_the_query(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_api_key(shapes)
    _generate(tmp_path, "greeter_api_key", shapes)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_api_key")
    transport = _Transport(body=_cbor_map({}))
    config = package.Config(
        api_key="s3cret",
        endpoint_uri="https://example.com",
        transport=transport,
        retry_strategy=SimpleRetryStrategy(max_attempts=1),
    )
    package.Greeter(config).greet(name="Ana")
    (request,) = transport.requests
    assert request.destination.query == "key=s3cret"


def test_operations_with_an_empty_auth_trait_are_sent_unsigned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_api_key(shapes)
    shapes["example#Greet"]["traits"]["smithy.api#auth"] = []
    _generate(tmp_path, "greeter_unsigned", shapes)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_unsigned")
    assert type(package.Config().auth_scheme_resolver).__name__ == (
        "HTTPAuthSchemeResolver"
    )
    transport = _Transport(body=_cbor_map({}))
    config = package.Config(
        api_key="s3cret",
        endpoint_uri="https://example.com",
        transport=transport,
        retry_strategy=SimpleRetryStrategy(max_attempts=1),
    )
    package.Greeter(config).greet(name="Ana")
    (request,) = transport.requests
    assert request.destination.query is None


def test_s3_sigv4_options_sign_the_path_as_sent(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4(shapes)
    shapes["example#Greeter"]["traits"]["aws.auth#sigv4"] = {"name": "s3"}
    _aws_generate(tmp_path, "greeter_s3_signing", shapes)
    auth = (tmp_path / "src/greeter_s3_signing/auth.py").read_text()
    assert '"uri_encode_path": False' in auth
    assert '"normalize_path": False' in auth
    assert '"content_checksum_enabled": True' in auth


def test_an_operation_needs_one_supported_auth_scheme(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_api_key(shapes)
    _add_basic_auth(shapes)
    # Basic auth is unsupported, but API key auth is a fallback.
    _generate(tmp_path / "fallback", "greeter_fallback", shapes)
    shapes["example#Greet"]["traits"]["smithy.api#auth"] = ["smithy.api#httpBasicAuth"]
    with pytest.raises(CodegenError, match=r"Operation example#\w+ requires auth"):
        _generate(tmp_path / "basic", "greeter_basic", shapes)


def _add_bearer(shapes: dict[str, Any]) -> None:
    shapes["example#Greeter"]["traits"]["smithy.api#httpBearerAuth"] = {}


def test_bearer_auth_signs_requests_in_the_authorization_header(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_bearer(shapes)
    _generate(tmp_path, "greeter_bearer", shapes)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_bearer")
    transport = _Transport(body=_cbor_map({}))
    config = package.Config(
        token="s3cret",
        endpoint_uri="https://example.com",
        transport=transport,
        retry_strategy=SimpleRetryStrategy(max_attempts=1),
    )
    package.Greeter(config).greet(name="Ana")
    (request,) = transport.requests
    assert request.fields["Authorization"].as_string() == "Bearer s3cret"


def test_bearer_auth_defaults_to_the_static_token_resolver(tmp_path: Path) -> None:
    # A service outside AWS has no token provider chain, so the config reads the
    # token it was given and the client needs no setup step.
    shapes = _shapes()
    _add_bearer(shapes)
    _generate(tmp_path, "greeter_bearer_static", shapes)
    source = tmp_path / "src/greeter_bearer_static"
    config = (source / "config.py").read_text()
    assert (
        "self.token_identity_resolver = token_identity_resolver or "
        "StaticTokenResolver()"
    ) in config
    assert 'ShapeID("smithy.api#httpBearerAuth"): BearerAuthScheme()' in config
    assert "_post_setup" not in (source / "client.py").read_text()
    async_config = (source / "aio/config.py").read_text()
    assert "AsyncStaticTokenResolver()" in async_config
    assert "AsyncBearerAuthScheme()" in async_config


def test_api_key_auth_trait_must_name_a_location(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_api_key(shapes, name="key", **{"in": "body"})
    with pytest.raises(CodegenError, match="Invalid httpApiKeyAuth trait"):
        _generate(tmp_path, "greeter_bad_api_key", shapes)


def _aws_generate(output: Path, package: str, shapes: dict[str, Any]) -> None:
    generator = ClientGenerator(
        _plan(shapes, package, _aws.AWS_INTEGRATIONS),
        integrations=_aws.AWS_INTEGRATIONS,
    )
    context = generator.context()
    generator.generate(context)
    context.files.commit(output)


def test_aws_services_get_named_resolving_clients(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Hello World"}
    _aws_generate(tmp_path, "greeter_aws", shapes)
    source = tmp_path / "src/greeter_aws"
    config = (source / "config.py").read_text()
    assert "class HelloWorldConfig(AwsConfig):" in config
    assert 'EndpointUriResolver("hello_world")' in config
    client = (source / "aio/client.py").read_text()
    assert (
        "class AsyncHelloWorldClient(AsyncAwsClient[AsyncHelloWorldConfig]):" in client
    )
    assert "return await AsyncHelloWorldConfig.resolve(**inputs)" in client
    assert "smithy_request_plugin" not in client
    assert '_sdk_id = "Hello_World"' in client
    assert not (source / "aws_request.py").exists()
    assert f"smithy-aws-core{_aws.SMITHY_AWS_CORE.specifier}" in _runtime_dependencies(
        tmp_path
    )


def test_rest_json_services_use_the_aws_core_protocol(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"] = {"aws.protocols#restJson1": {}}
    shapes["example#Greet"]["traits"] = {
        "smithy.api#http": {"method": "POST", "uri": "/greet"}
    }
    with pytest.raises(CodegenError, match="has no supported protocol"):
        _generate(tmp_path / "core", "greeter_core", shapes)

    model = load_model({"smithy": "2.0", "shapes": shapes})
    settings = ClientSettings("greeter_rest", "1.0.0", None)
    generator = ClientGenerator(
        ClientPlan.from_model(model, settings, protocols=_aws.AWS_PROTOCOLS),
        protocols=_aws.AWS_PROTOCOLS,
    )
    context = generator.context()
    generator.generate(context)
    output = tmp_path / "rest"
    context.files.commit(output)
    source = output / "src/greeter_rest"
    assert (
        "RestJsonClientProtocol(_PROTOCOL_SETTINGS)"
        in (source / "config.py").read_text()
    )
    assert (
        "AsyncRestJsonClientProtocol(_PROTOCOL_SETTINGS)"
        in (source / "aio/config.py").read_text()
    )
    assert (
        f"smithy-aws-core[json]{_aws.SMITHY_AWS_CORE.specifier}"
        in _runtime_dependencies(output)
    )
    # The service schema keeps the protocol trait, which the AST doesn't define.
    assert "aws.protocols#restJson1" in "".join(
        path.read_text() for path in (source / "_private").glob("schemas*.py")
    )


@pytest.mark.parametrize(
    ("trait", "protocol"),
    [
        ("awsJson1_0", "AwsJson10ClientProtocol"),
        ("awsJson1_1", "AwsJson11ClientProtocol"),
    ],
)
def test_aws_json_services_use_the_aws_core_protocol(
    tmp_path: Path, trait: str, protocol: str
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"] = {
        f"aws.protocols#{trait}": {},
        "aws.protocols#awsQueryCompatible": {},
    }
    model = load_model({"smithy": "2.0", "shapes": shapes})
    settings = ClientSettings("greeter_aws_json", "1.0.0", None)
    generator = ClientGenerator(
        ClientPlan.from_model(model, settings, protocols=_aws.AWS_PROTOCOLS),
        protocols=_aws.AWS_PROTOCOLS,
    )
    context = generator.context()
    generator.generate(context)
    context.files.commit(tmp_path)
    source = tmp_path / "src/greeter_aws_json"
    assert f"{protocol}(_PROTOCOL_SETTINGS)" in (source / "config.py").read_text()
    assert (
        f"Async{protocol}(_PROTOCOL_SETTINGS)" in (source / "aio/config.py").read_text()
    )
    assert (
        f"smithy-aws-core[json]{_aws.SMITHY_AWS_CORE.specifier}"
        in _runtime_dependencies(tmp_path)
    )
    # The runtime reads query compatibility from the service schema.
    assert "aws.protocols#awsQueryCompatible" in "".join(
        path.read_text() for path in (source / "_private").glob("schemas*.py")
    )


@pytest.mark.parametrize(
    ("trait", "protocol"),
    [("awsQuery", "AwsQueryClientProtocol"), ("ec2Query", "Ec2QueryClientProtocol")],
)
def test_query_services_use_the_aws_core_protocol(
    tmp_path: Path, trait: str, protocol: str
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"] = {f"aws.protocols#{trait}": {}}
    model = load_model({"smithy": "2.0", "shapes": shapes})
    settings = ClientSettings("greeter_query", "1.0.0", None)
    generator = ClientGenerator(
        ClientPlan.from_model(model, settings, protocols=_aws.AWS_PROTOCOLS),
        protocols=_aws.AWS_PROTOCOLS,
    )
    context = generator.context()
    generator.generate(context)
    context.files.commit(tmp_path)
    source = tmp_path / "src/greeter_query"
    # Async clients use the sync protocol, since query has no event streams.
    for path in ("config.py", "aio/config.py"):
        assert f" {protocol}(_PROTOCOL_SETTINGS)" in (source / path).read_text()
    assert (
        f"smithy-aws-core[xml]{_aws.SMITHY_AWS_CORE.specifier}"
        in _runtime_dependencies(tmp_path)
    )


def test_rest_xml_services_use_the_aws_core_protocol(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"] = {
        "aws.protocols#restXml": {},
        "smithy.api#xmlNamespace": {"uri": "https://example.com/greeter"},
    }
    shapes["example#Greet"]["traits"] = {
        "smithy.api#http": {"method": "POST", "uri": "/greet"}
    }
    model = load_model({"smithy": "2.0", "shapes": shapes})
    settings = ClientSettings("greeter_xml", "1.0.0", None)
    generator = ClientGenerator(
        ClientPlan.from_model(model, settings, protocols=_aws.AWS_PROTOCOLS),
        protocols=_aws.AWS_PROTOCOLS,
    )
    context = generator.context()
    generator.generate(context)
    context.files.commit(tmp_path)
    source = tmp_path / "src/greeter_xml"
    config = (source / "config.py").read_text()
    assert "RestXmlClientProtocol(_PROTOCOL_SETTINGS)" in config
    assert 'xml_namespace="https://example.com/greeter",' in config
    assert (
        "AsyncRestXmlClientProtocol(_PROTOCOL_SETTINGS)"
        in (source / "aio/config.py").read_text()
    )
    assert (
        f"smithy-aws-core[xml]{_aws.SMITHY_AWS_CORE.specifier}"
        in _runtime_dependencies(tmp_path)
    )


def test_aws_clients_get_checksums_only_for_checksum_operations(
    tmp_path: Path,
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    _aws_generate(tmp_path / "plain", "greeter_no_checksums", shapes)
    source = tmp_path / "plain/src/greeter_no_checksums"
    assert not (source / "checksums.py").exists()
    assert "checksum_calculation" not in (source / "config.py").read_text()

    shapes["example#Greet"]["traits"] = {
        "aws.protocols#httpChecksum": {"requestChecksumRequired": True}
    }
    _aws_generate(tmp_path / "checked", "greeter_checksums", shapes)
    source = tmp_path / "checked/src/greeter_checksums"
    assert "FlexibleChecksumsInterceptor()" in (source / "checksums.py").read_text()
    assert (
        "AsyncFlexibleChecksumsInterceptor()"
        in (source / "aio/checksums.py").read_text()
    )
    config = (source / "config.py").read_text()
    assert "request_checksum_calculation" in config
    assert "response_checksum_validation" not in config
    assert (
        f"smithy-aws-core[checksums]{_aws.SMITHY_AWS_CORE.specifier}"
        in _runtime_dependencies(tmp_path / "checked")
    )


@pytest.mark.parametrize("compressible", [False, True])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_aws_compression_settings_follow_operation_trait(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    compressible: bool,
    asynchronous: bool,
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    if compressible:
        shapes["example#Greet"]["traits"]["smithy.api#requestCompression"] = {
            "encodings": ["gzip"]
        }
    name = f"compression_{compressible}_{asynchronous}".lower()
    _aws_generate(tmp_path, name, shapes)
    source = tmp_path / "src" / name
    mode = "aio/" if asynchronous else ""
    config_source = (source / mode / "config.py").read_text()
    assert ("disable_request_compression" in config_source) is compressible
    assert ("request_min_compression_size_bytes" in config_source) is compressible
    monkeypatch.setattr(sys, "path", [str(tmp_path / "src"), *sys.path])
    module = importlib.import_module(f"{name}.{mode.replace('/', '.')}config")
    config_type = getattr(
        module, "AsyncGreeterConfig" if asynchronous else "GreeterConfig"
    )
    kwargs: dict[str, Any] = {
        "region": "us-west-2",
        "config_file_path": str(tmp_path / "config"),
        "credentials_file_path": str(tmp_path / "credentials"),
    }
    if compressible:
        monkeypatch.delenv("AWS_DISABLE_REQUEST_COMPRESSION", raising=False)
        monkeypatch.delenv("AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES", raising=False)
        defaults = (
            await config_type.resolve(**kwargs)
            if asynchronous
            else config_type.resolve(**kwargs)
        )
        assert defaults.disable_request_compression is False
        assert defaults.request_min_compression_size_bytes == 10240
    monkeypatch.setenv("AWS_DISABLE_REQUEST_COMPRESSION", "true")
    monkeypatch.setenv("AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES", "256")
    config = (
        await config_type.resolve(**kwargs)
        if asynchronous
        else config_type.resolve(**kwargs)
    )
    assert hasattr(config, "disable_request_compression") is compressible
    assert hasattr(config, "request_min_compression_size_bytes") is compressible
    if compressible:
        assert config.disable_request_compression is True
        assert config.request_min_compression_size_bytes == 256
        kwargs.update(
            disable_request_compression=False, request_min_compression_size_bytes=0
        )
        config = (
            await config_type.resolve(**kwargs)
            if asynchronous
            else config_type.resolve(**kwargs)
        )
        assert config.disable_request_compression is False
        assert config.request_min_compression_size_bytes == 0


def test_integrations_apply_only_to_services_they_match(tmp_path: Path) -> None:
    _aws_generate(tmp_path, "greeter_plain", _shapes())
    assert "class Config:" in (tmp_path / "src/greeter_plain/config.py").read_text()
    assert not (tmp_path / "src/greeter_plain/aws_request.py").exists()


def test_bearer_auth_outside_aws_keeps_the_static_token_resolver(
    tmp_path: Path,
) -> None:
    # The token chain reads an AWS config, which a service without aws.api#service
    # lacks, so the AWS integrations leave its bearer auth alone.
    shapes = _shapes()
    _add_bearer(shapes)
    _aws_generate(tmp_path, "greeter_bearer_plain", shapes)
    source = tmp_path / "src/greeter_bearer_plain"
    config = (source / "config.py").read_text()
    assert "class Config:" in config
    assert "token_identity_resolver or StaticTokenResolver()" in config
    assert "_post_setup" not in (source / "client.py").read_text()


def test_aws_services_need_an_sdk_id(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {}
    with pytest.raises(CodegenError, match="without an sdkId"):
        _aws_generate(tmp_path, "greeter_no_sdk_id", shapes)


def test_client_context_fields_must_not_take_aws_config_fields(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_endpoint_rules(shapes)
    traits = shapes["example#Greeter"]["traits"]
    traits["aws.api#service"] = {"sdkId": "Greeter"}
    traits["smithy.rules#clientContextParams"] = {"Region": {"type": "string"}}
    with pytest.raises(CodegenError, match="which the config already has"):
        _aws_generate(tmp_path, "greeter_region", shapes)


def test_aws_clients_with_dashed_package_names_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    _aws_generate(tmp_path, "aws-greeter-dashed", shapes)
    source = tmp_path / "src/aws_greeter_dashed"
    assert "from . import __version__" in (source / "client.py").read_text()
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("aws_greeter_dashed")
    client = package.AsyncGreeterClient
    assert client._sdk_version == package.__version__
    plugin = client._client_plugins[0]
    assert type(plugin).__name__ == "AwsRequestPlugin"
    config = SimpleNamespace(interceptors=[], user_agent_extra=None, sdk_ua_app_id=None)
    plugin(config)
    assert type(config.interceptors[0]).__name__ == "AwsRequestInterceptor"


def test_aws_configs_resolve_host_prefix_injection_from_the_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    shapes["example#Ping"].setdefault("traits", {})["smithy.api#endpoint"] = {
        "hostPrefix": "data."
    }
    _aws_generate(tmp_path, "greeter_aws_prefix", shapes)
    config_file = tmp_path / "config"
    config_file.write_text("[default]\ndisable_host_prefix_injection = true\n")
    monkeypatch.delenv("AWS_DISABLE_HOST_PREFIX_INJECTION", raising=False)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    package = importlib.import_module("greeter_aws_prefix")
    config = package.GreeterConfig.resolve(
        profile="default",
        config_file_path=str(config_file),
        credentials_file_path=str(tmp_path / "credentials"),
        region="us-east-1",
    )
    assert config.disable_host_prefix_injection is True


def _s3_shapes(sdk_id: str = "S3") -> dict[str, Any]:
    shapes = _shapes()
    traits = shapes["example#Greeter"]["traits"]
    traits["aws.api#service"] = {"sdkId": sdk_id}
    traits["smithy.rules#clientContextParams"] = {
        "Accelerate": {"type": "boolean", "documentation": "Use S3 Accelerate."},
        "UseArnRegion": {"type": "boolean"},
        "DisableMultiRegionAccessPoints": {"type": "boolean"},
        "DisableS3ExpressSessionAuth": {"type": "boolean"},
        "ForcePathStyle": {"type": "boolean"},
    }
    return shapes


@pytest.mark.parametrize("sdk_id", ["S3", "S3 Control"])
def test_s3_configs_name_and_resolve_client_context_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sdk_id: str
) -> None:
    package = "greeter_s3_" + sdk_id.replace(" ", "_").lower()
    _aws_generate(tmp_path, package, _s3_shapes(sdk_id))
    config_file = tmp_path / "config"
    config_file.write_text(
        "[default]\n"
        "s3_disable_multiregion_access_points = true\n"
        "s3_disable_express_session_auth = false\n"
    )
    for name in (
        "AWS_S3_USE_ARN_REGION",
        "AWS_S3_DISABLE_MULTIREGION_ACCESS_POINTS",
        "AWS_S3_DISABLE_EXPRESS_SESSION_AUTH",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AWS_S3_USE_ARN_REGION", "true")
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    module = importlib.import_module(f"{package}.config")
    config_class = getattr(module, sdk_id.replace(" ", "") + "Config")
    config = config_class.resolve(
        profile="default",
        config_file_path=str(config_file),
        credentials_file_path=str(tmp_path / "credentials"),
        region="us-east-1",
    )
    assert config.use_arn_region is True
    assert config.disable_multi_region_access_points is True
    assert config.disable_s3_express_session_auth is False
    # Accelerate is renamed but set in code only, like ForcePathStyle.
    assert config.use_accelerate_endpoint is None
    assert config.force_path_style is None
    assert not hasattr(config, "accelerate")
    source = (tmp_path / "src" / package / "config.py").read_text()
    assert '"use_accelerate_endpoint": FieldSpec(default=None),' in source
    assert '"force_path_style": FieldSpec(default=None),' in source
    # The rules read the renamed field.
    endpoints = (tmp_path / "src" / package / "_private/endpoints.py").read_text()
    assert '"accelerate"' not in endpoints


def test_other_services_keep_client_context_field_names(tmp_path: Path) -> None:
    _aws_generate(tmp_path, "greeter_not_s3", _s3_shapes("Not S3"))
    source = (tmp_path / "src/greeter_not_s3/config.py").read_text()
    assert '"accelerate": FieldSpec(default=None),' in source
    assert '"use_arn_region": FieldSpec(default=None),' in source
    assert "use_accelerate_endpoint" not in source


def test_s3_client_context_fields_must_be_booleans(tmp_path: Path) -> None:
    shapes = _s3_shapes()
    params = shapes["example#Greeter"]["traits"]["smithy.rules#clientContextParams"]
    params["UseArnRegion"] = {"type": "string"}
    with pytest.raises(CodegenError, match=r"UseArnRegion .* to be a boolean"):
        _aws_generate(tmp_path, "greeter_s3_bad", shapes)


def test_api_gateway_clients_send_the_json_accept_header(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from smithy_core import URI
    from smithy_http import Field, Fields, HTTPRequest

    shapes = _shapes()
    service = shapes.pop("example#Greeter")
    service["traits"]["aws.api#service"] = {"sdkId": "API Gateway"}
    shapes["com.amazonaws.apigateway#BackplaneControlService"] = service
    _aws_generate(tmp_path, "greeter_apigw", shapes)
    source = tmp_path / "src/greeter_apigw"
    for mode in ("", "aio/"):
        assert "accept_header_plugin" in (source / mode / "client.py").read_text()
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    module = importlib.import_module("greeter_apigw.accept_header")
    interceptor = module._AcceptHeaderInterceptor()

    def send(fields: Fields) -> HTTPRequest:
        request = HTTPRequest(
            destination=URI(host="example.com"), method="GET", fields=fields
        )
        return interceptor.modify_before_signing(
            SimpleNamespace(transport_request=request)
        )

    assert send(Fields()).fields["Accept"].as_string() == "application/json"
    custom = Fields([Field(name="Accept", values=["text/plain"])])
    assert send(custom).fields["Accept"].as_string() == "text/plain"


def test_other_clients_send_no_accept_header_plugin(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "API Gateway"}
    _aws_generate(tmp_path, "greeter_not_apigw", shapes)
    source = tmp_path / "src/greeter_not_apigw"
    assert not (source / "accept_header.py").exists()
    assert "accept_header_plugin" not in (source / "client.py").read_text()


@pytest.mark.parametrize("sdk_id", ["DynamoDB", "DynamoDB Streams"])
def test_dynamodb_clients_apply_dynamodb_retry_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sdk_id: str
) -> None:
    from smithy_core.retries import (
        AdaptiveRetryStrategy,
        RetryStrategyOptions,
        StandardRetryStrategy,
    )

    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": sdk_id}
    package = "greeter_" + sdk_id.replace(" ", "_").lower()
    _aws_generate(tmp_path, package, shapes)
    source = tmp_path / "src" / package
    for mode in ("", "aio/"):
        client = (source / mode / "client.py").read_text()
        assert "dynamodb_retry_plugin" in client
    for name in ("AWS_MAX_ATTEMPTS", "AWS_RETRY_MODE", "AWS_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.syspath_prepend(  # pyright: ignore[reportUnknownMemberType]
        str(tmp_path / "src")
    )
    config_class = getattr(
        importlib.import_module(f"{package}.config"),
        sdk_id.replace(" ", "") + "Config",
    )
    plugin = importlib.import_module(f"{package}.retries").dynamodb_retry_plugin

    def resolve(**overrides: Any) -> Any:
        return config_class.resolve(
            config_file_path=str(tmp_path / "config"),
            credentials_file_path=str(tmp_path / "credentials"),
            region="us-east-1",
            **overrides,
        )

    config = resolve()
    plugin(config)
    assert isinstance(config.retry_strategy, StandardRetryStrategy)
    assert config.retry_strategy.max_attempts == 4

    config = resolve(max_attempts=7, retry_mode="adaptive")
    plugin(config)
    assert isinstance(config.retry_strategy, AdaptiveRetryStrategy)
    assert config.retry_strategy.max_attempts == 7

    config = resolve(retry_strategy=RetryStrategyOptions(max_attempts=2))
    plugin(config)
    assert config.retry_strategy.max_attempts == 2

    # A strategy the user built is kept as it is.
    strategy = StandardRetryStrategy(max_attempts=9)
    config = resolve(retry_strategy=strategy)
    plugin(config)
    assert config.retry_strategy is strategy


def test_other_aws_clients_keep_the_default_retries(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    _aws_generate(tmp_path, "greeter_no_ddb", shapes)
    source = tmp_path / "src/greeter_no_ddb"
    assert not (source / "retries.py").exists()
    assert "dynamodb_retry_plugin" not in (source / "client.py").read_text()


def _add_sigv4(shapes: dict[str, Any]) -> None:
    traits = shapes["example#Greeter"]["traits"]
    traits["aws.api#service"] = {"sdkId": "Greeter"}
    traits["aws.auth#sigv4"] = {"name": "greeter"}


def test_sigv4_services_sign_with_the_signing_name(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4(shapes)
    _aws_generate(tmp_path, "greeter_sigv4", shapes)
    source = tmp_path / "src/greeter_sigv4"
    config = (source / "aio/config.py").read_text()
    assert 'ShapeID("aws.auth#sigv4"): AsyncSigV4AuthScheme(service="greeter")' in (
        config
    )
    client = (source / "aio/client.py").read_text()
    assert "async def _post_setup(self, config: AsyncGreeterConfig) -> None:" in client
    assert "config_file, profile_name = await self._profile_overrides(config)" in client
    assert "await AsyncIdentityChain.create(" in client
    assert "token_identity_resolver" not in client
    assert "return await AsyncGreeterConfig.resolve(**inputs)" in client
    assert "_SHARED_FIELDS" not in config
    models = (source / "models.py").read_text()
    assert '"aws.auth#sigv4",' in models


def test_unsigned_payload_operations_keep_the_trait(tmp_path: Path) -> None:
    # The SigV4 auth schemes read the trait from the operation's schema.
    shapes = _shapes()
    _add_sigv4(shapes)
    shapes["example#Greet"]["traits"]["aws.auth#unsignedPayload"] = {}
    _aws_generate(tmp_path, "greeter_unsigned_payload", shapes)
    schemas = (
        tmp_path / "src/greeter_unsigned_payload/_private/schemas.py"
    ).read_text()
    assert "'aws.auth#unsignedPayload'" in schemas


def _add_sigv4a(shapes: dict[str, Any]) -> None:
    _add_sigv4(shapes)
    shapes["example#Greeter"]["traits"]["aws.auth#sigv4a"] = {"name": "greeter"}


def test_sigv4a_services_sign_with_the_signing_name(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4a(shapes)
    _aws_generate(tmp_path, "greeter_sigv4a", shapes)
    source = tmp_path / "src/greeter_sigv4a"
    config = (source / "aio/config.py").read_text()
    assert 'ShapeID("aws.auth#sigv4a"): AsyncSigV4aAuthScheme(service="greeter")' in (
        config
    )
    assert '"sigv4a_signing_region_set": FieldSpec(' in config
    assert "resolver=resolve_sigv4a_signing_region_set_program" in config
    # The option is always offered. Without the sigv4a extra the pipeline skips
    # it, so another scheme signs.
    auth = (source / "auth.py").read_text()
    assert "def _generate_sigv4a_option(" in auth
    assert "HAS_SIGV4A" not in auth
    assert (
        f"smithy-aws-core[sigv4a]{_aws.SMITHY_AWS_CORE.specifier}"
        in _runtime_dependencies(tmp_path)
    )
    # The sigv4 trait brings the credentials chain.
    client = (source / "aio/client.py").read_text()
    assert client.count("await AsyncIdentityChain.create(") == 1


def test_sigv4a_only_operations_offer_the_sigv4a_option(tmp_path: Path) -> None:
    # The pipeline raises MissingDependencyError for such an operation when the
    # sigv4a extra is missing, rather than sending it unsigned.
    shapes = _shapes()
    _add_sigv4a(shapes)
    shapes["example#Greet"]["traits"]["smithy.api#auth"] = ["aws.auth#sigv4a"]
    _aws_generate(tmp_path, "greeter_sigv4a_only", shapes)
    auth = (tmp_path / "src/greeter_sigv4a_only/auth.py").read_text()
    greet = auth[auth.index('== "example#Greet"') :]
    greet = greet[: greet.index("return auth_options")]
    assert "_generate_sigv4a_option(auth_parameters)" in greet
    assert "_generate_sigv4_option(" not in greet


@pytest.mark.parametrize(
    ("sdk_id", "backfilled"),
    [
        ("CloudFront KeyValueStore", True),
        ("EventBridge", True),
        ("S3", True),
        ("SESv2", True),
        ("Greeter", False),
    ],
)
def test_endpoint_auth_services_get_the_sigv4a_trait(
    tmp_path: Path, sdk_id: str, backfilled: bool
) -> None:
    shapes = _shapes()
    _add_sigv4(shapes)
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": sdk_id}
    _aws_generate(tmp_path, "greeter_backfill", shapes)
    source = tmp_path / "src/greeter_backfill"
    config = (source / "config.py").read_text()
    assert (
        'ShapeID("aws.auth#sigv4a"): SigV4aAuthScheme(service="greeter")' in config
    ) is backfilled
    # SigV4 stays the model default.
    auth = (source / "auth.py").read_text()
    if backfilled:
        assert auth.index("_generate_sigv4_option(auth_parameters)") < auth.index(
            "_generate_sigv4a_option(auth_parameters)"
        )
    else:
        assert "_generate_sigv4a_option" not in auth


def test_the_sigv4a_backfill_keeps_the_service_auth_order(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4(shapes)
    _add_bearer(shapes)
    traits = shapes["example#Greeter"]["traits"]
    traits["aws.api#service"] = {"sdkId": "S3"}
    traits["smithy.api#auth"] = ["smithy.api#httpBearerAuth", "aws.auth#sigv4"]
    _aws_generate(tmp_path, "greeter_backfill_order", shapes)
    auth = (tmp_path / "src/greeter_backfill_order/auth.py").read_text()
    calls = [
        auth.index(f"_generate_{name}_option(auth_parameters)")
        for name in ("bearer", "sigv4", "sigv4a")
    ]
    assert calls == sorted(calls)


def test_the_sigv4a_backfill_adds_sigv4a_to_the_auth_trait(tmp_path: Path) -> None:
    # The service already has the trait, but its auth trait leaves it out.
    shapes = _shapes()
    _add_sigv4a(shapes)
    traits = shapes["example#Greeter"]["traits"]
    traits["aws.api#service"] = {"sdkId": "S3"}
    traits["smithy.api#auth"] = ["aws.auth#sigv4"]
    _aws_generate(tmp_path, "greeter_backfill_auth", shapes)
    auth = (tmp_path / "src/greeter_backfill_auth/auth.py").read_text()
    assert auth.index("_generate_sigv4_option(auth_parameters)") < auth.index(
        "_generate_sigv4a_option(auth_parameters)"
    )


def test_sigv4a_configs_resolve_the_signing_region_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shapes = _shapes()
    _add_sigv4a(shapes)
    _aws_generate(tmp_path, "greeter_region_set", shapes)
    monkeypatch.setattr(sys, "path", [str(tmp_path / "src"), *sys.path])
    config_type = importlib.import_module("greeter_region_set.config").GreeterConfig
    kwargs: dict[str, Any] = {
        "region": "us-west-2",
        "config_file_path": str(tmp_path / "config"),
        "credentials_file_path": str(tmp_path / "credentials"),
    }
    monkeypatch.delenv("AWS_SIGV4A_SIGNING_REGION_SET", raising=False)
    assert config_type.resolve(**kwargs).sigv4a_signing_region_set is None
    monkeypatch.setenv("AWS_SIGV4A_SIGNING_REGION_SET", "us-west-2, us-east-1")
    config = config_type.resolve(**kwargs)
    assert config.sigv4a_signing_region_set == ["us-west-2", "us-east-1"]
    config = config_type.resolve(**kwargs, sigv4a_signing_region_set=["*"])
    assert config.sigv4a_signing_region_set == ["*"]


def test_sigv4a_trait_needs_a_signing_name(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4a(shapes)
    shapes["example#Greeter"]["traits"]["aws.auth#sigv4a"] = {}
    with pytest.raises(CodegenError, match=r"aws\.auth#sigv4a trait: needs a name"):
        _aws_generate(tmp_path, "greeter_no_sigv4a_name", shapes)


@pytest.mark.parametrize(
    ("sdk_id", "endpoint_chooses"),
    [("EventBridge", True), ("Greeter", False)],
    ids=["endpoint-auth-service", "other-service"],
)
def test_only_the_endpoint_auth_services_let_the_endpoint_choose(
    tmp_path: Path, sdk_id: str, endpoint_chooses: bool
) -> None:
    shapes = _shapes()
    _add_sigv4a(shapes)
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": sdk_id}
    _aws_generate(tmp_path, "greeter_endpoint_auth", shapes)
    config = (tmp_path / "src/greeter_endpoint_auth/config.py").read_text()
    assert (
        "default_factory=lambda: EndpointAuthResolver(HTTPAuthSchemeResolver())"
        in config
    ) is endpoint_chooses
    assert ("default_factory=HTTPAuthSchemeResolver)" in config) is not (
        endpoint_chooses
    )


def test_aws_bearer_auth_falls_back_to_the_token_chain(tmp_path: Path) -> None:
    shapes = _shapes()
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    _add_bearer(shapes)
    _aws_generate(tmp_path, "greeter_bearer_aws", shapes)
    source = tmp_path / "src/greeter_bearer_aws"
    config = (source / "config.py").read_text()
    assert 'ShapeID("smithy.api#httpBearerAuth"): BearerAuthScheme()' in config
    # The resolver has no default, so _post_setup chooses one.
    assert '"token_identity_resolver": FieldSpec(default=None),' in config
    assert "StaticTokenResolver" not in config
    # A deep copy of the config shares the resolver, which caches the token.
    assert (
        "_SHARED_FIELDS: ClassVar[tuple[str, ...]] = (\n"
        "        *AwsConfig._SHARED_FIELDS,\n"
        '        "token_identity_resolver",\n'
        "    )"
    ) in config
    client = (source / "client.py").read_text()
    assert "def _post_setup(self, config: GreeterConfig) -> None:" in client
    assert "if config.token_identity_resolver is None:" in client
    assert "config.token_identity_resolver = StaticTokenResolver()" in client
    assert "config.token_identity_resolver = IdentityChain.create(" in client
    assert "TokenIdentity," in client
    assert "aws_credentials_identity_resolver" not in client
    async_client = (source / "aio/client.py").read_text()
    assert "AsyncStaticTokenResolver()" in async_client
    assert "await AsyncIdentityChain.create(" in async_client


def test_sigv4_and_bearer_auth_share_one_setup_step(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4(shapes)
    _add_bearer(shapes)
    _aws_generate(tmp_path, "greeter_both", shapes)
    client = (tmp_path / "src/greeter_both/client.py").read_text()
    assert client.count("def _post_setup(") == 1
    assert client.count("def _profile_overrides(") == 1
    assert client.index("config.aws_credentials_identity_resolver = ") < client.index(
        "config.token_identity_resolver = StaticTokenResolver()"
    )


def test_sigv4_needs_the_aws_integrations(tmp_path: Path) -> None:
    # Without its definition in the AST, sigv4 is still an auth scheme, so a
    # client that can't sign it isn't generated as unsigned.
    shapes = _shapes()
    _add_sigv4(shapes)
    with pytest.raises(CodegenError, match=r"requires auth \(aws\.auth#sigv4\)"):
        _generate(tmp_path, "greeter_unsigned", shapes)


def test_sigv4_trait_needs_a_signing_name(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_sigv4(shapes)
    shapes["example#Greeter"]["traits"]["aws.auth#sigv4"] = {}
    with pytest.raises(CodegenError, match="needs a name"):
        _aws_generate(tmp_path, "greeter_no_signing_name", shapes)


def _add_aws_rules(shapes: dict[str, Any]) -> None:
    nodes = (-1, 1, -1, 0, 100_000_001, 100_000_002)
    shapes["example#Greeter"]["traits"]["smithy.rules#endpointBdd"] = {
        "version": "1.1",
        "parameters": {
            "Region": {"type": "string", "builtIn": "AWS::Region"},
            "UseFIPS": {
                "type": "boolean",
                "builtIn": "AWS::UseFIPS",
                "required": True,
                "default": False,
                "documentation": "Whether to use FIPS.",
            },
        },
        "conditions": [
            {"fn": "aws.partition", "argv": [{"ref": "Region"}], "assign": "p"}
        ],
        "results": [
            {
                "conditions": [],
                "type": "endpoint",
                "endpoint": {"url": "https://{Region}.{p#dnsSuffix}"},
            },
            {"conditions": [], "type": "error", "error": "No region"},
        ],
        "root": 2,
        "nodeCount": 2,
        "nodes": base64.b64encode(struct.pack(">6i", *nodes)).decode(),
    }


def test_aws_rules_use_the_aws_rules_extension(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_aws_rules(shapes)
    shapes["example#Greeter"]["traits"]["aws.api#service"] = {"sdkId": "Greeter"}
    _aws_generate(tmp_path, "greeter_aws_rules", shapes)
    config = (tmp_path / "src/greeter_aws_rules/aio/config.py").read_text()
    assert "BddEndpointResolver(BDD, extensions=[AWS_RULES_EXTENSION])" in config
    assert "use_fips_endpoint: bool | None = None" in config
    assert "resolver=resolve_use_fips_endpoint_program" in config


def test_non_aws_services_with_aws_rules_use_the_extension(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_aws_rules(shapes)
    _aws_generate(tmp_path, "greeter_plain_aws_rules", shapes)
    config = (tmp_path / "src/greeter_plain_aws_rules/config.py").read_text()
    assert "class Config:" in config
    assert "BddEndpointResolver(BDD, extensions=[AWS_RULES_EXTENSION])" in config


def test_aws_rule_functions_need_the_aws_integrations(tmp_path: Path) -> None:
    shapes = _shapes()
    _add_aws_rules(shapes)
    with pytest.raises(CodegenError, match=r"rules call aws\.partition"):
        _generate(tmp_path, "greeter_no_aws_rules", shapes)


def _waiter_shapes() -> dict[str, Any]:
    shapes = _shapes()
    greeted = {
        "documentation": "Waits until someone is greeted.",
        "minDelay": 1,
        "maxDelay": 3,
        "acceptors": [
            {
                "state": "success",
                "matcher": {
                    "output": {
                        "path": "greeting",
                        "expected": "hi",
                        "comparator": "stringEquals",
                    }
                },
            },
            {"state": "retry", "matcher": {"errorType": "InvalidGreeting"}},
        ],
    }
    shapes["example#Greet"]["traits"]["smithy.waiters#waitable"] = {
        "Greeted": greeted,
        "Refused": {
            "deprecated": True,
            "acceptors": [
                {"state": "success", "matcher": {"errorType": "InvalidGreeting"}}
            ],
        },
    }
    shapes["example#Greeter"]["operations"].append(
        {"target": "example#WaitUntilGreeted"}
    )
    shapes["example#WaitUntilGreeted"] = {"type": "operation"}
    shapes["example#GreetInput"]["members"]["maxWaitTime"] = {
        "target": "smithy.api#Integer"
    }
    return shapes


def test_waiters_are_named_documented_and_type_check(tmp_path: Path) -> None:
    _generate(tmp_path, "greeter_waiters", _waiter_shapes())
    client = (tmp_path / "src/greeter_waiters/client.py").read_text()
    assert "def wait_until_greeted(\n" in client
    assert "def wait_until_greeted_(\n" in client
    assert "def wait_until_refused(\n" in client
    docs = " ".join(client.split())
    assert "Waits until someone is greeted." in docs
    assert "Defaults to 1." in docs
    assert "This waiter is deprecated." in docs
    assert '"Greeted",\n' in client and "self.greet,\n" in client
    schemas = (tmp_path / "src/greeter_waiters/_private/schemas.py").read_text()
    assert "'smithy.waiters#waitable'" in schemas and "'minDelay': 1" in schemas
    (tmp_path / "pyrightconfig.json").write_text(
        json.dumps({"typeCheckingMode": "strict", "enableExperimentalFeatures": True})
    )
    (tmp_path / "src" / "consumer.py").write_text(
        "# pyright: reportUnnecessaryTypeIgnoreComment=true\n"
        "from typing import assert_type\n\n"
        "from greeter_waiters import AsyncGreeter, Config, Greeter, models\n\n"
        "client = Greeter(Config(endpoint_uri='https://example.com'))\n"
        "assert_type(client.wait_until_greeted(), models.WaitUntilGreetedOutput)\n"
        "assert_type(\n"
        "    client.wait_until_greeted_(name='n', max_wait_time=10),\n"
        "    models.GreetOutput | None,\n"
        ")\n"
        "assert_type(\n"
        "    client.wait_until_greeted_(\n"
        "        {'name': 'n', 'max_wait_time_': 1},\n"
        "        max_wait_time=10.5,\n"
        "        min_delay=0.5,\n"
        "        max_delay=2,\n"
        "    ),\n"
        "    models.GreetOutput | None,\n"
        ")\n"
        "client.wait_until_greeted_(name='n')  # pyright: ignore\n"
        "client.wait_until_greeted_(name='n', max_wait_time='1')  # pyright: ignore\n"
        "client.greet(name='n', max_wait_time=1)  # pyright: ignore\n\n\n"
        "async def run(client: AsyncGreeter) -> None:\n"
        "    refused = await client.wait_until_refused(name='n', max_wait_time=1)\n"
        "    assert_type(refused, models.GreetOutput | None)\n"
    )
    checked = subprocess.run(
        [sys.executable, "-m", "pyright", "src"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr


def _set_waiter(**settings: Any) -> Callable[[dict[str, Any]], None]:
    def change(shapes: dict[str, Any]) -> None:
        waiters = shapes["example#Greet"]["traits"]["smithy.waiters#waitable"]
        waiters["Greeted"].update(settings)

    return change


def _set_waitable(value: Any) -> Callable[[dict[str, Any]], None]:
    def change(shapes: dict[str, Any]) -> None:
        shapes["example#Greet"]["traits"]["smithy.waiters#waitable"] = value

    return change


def _add_ping_waiter(name: str) -> Callable[[dict[str, Any]], None]:
    def change(shapes: dict[str, Any]) -> None:
        acceptor = {"state": "success", "matcher": {"success": True}}
        shapes["example#Ping"]["traits"] = {
            "smithy.waiters#waitable": {name: {"acceptors": [acceptor]}}
        }

    return change


@pytest.mark.parametrize(
    "change, message",
    [
        (
            _set_waitable({"greeted": {"acceptors": []}}),
            "example#Greet has waiter 'greeted', but waiter names must be",
        ),
        (
            _add_ping_waiter("GREETED"),
            "operations example#Greet and example#Ping have waiters named 'Greeted' "
            "and 'GREETED'",
        ),
        (_set_waiter(minDelay=1.5), "waiter 'Greeted' with a minDelay that is not"),
        (_set_waiter(maxDelay="2"), "waiter 'Greeted' with a maxDelay that is not"),
        (
            _set_waiter(minDelay=5, maxDelay=4),
            "waiter 'Greeted' with a minDelay of 5, above its maxDelay of 4",
        ),
    ],
)
def test_invalid_waiters_fail_naming_the_waiter(
    change: Callable[[dict[str, Any]], None], message: str
) -> None:
    shapes = _waiter_shapes()
    change(shapes)
    generator = ClientGenerator(_plan(shapes))
    with pytest.raises(CodegenError, match=message):
        generator.generate(generator.context())
