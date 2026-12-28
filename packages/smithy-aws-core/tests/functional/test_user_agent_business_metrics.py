#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""End-to-end User Agent 2.1 business metrics through a generated AWS client.

Drives the generated awsJson1.0 client (``codegen-output/aws-json-1-0``) and checks
the ``m/`` section of the User-Agent the SDK sends for the features each call uses.
The SigV4a tests use the generated features client (``codegen-output/features``).
"""

import os
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("awsjson10")

from awsjson10.aio.client import AsyncJSONRPC10Client
from awsjson10.aio.config import AsyncJSONRPC10Config
from awsjson10.client import JSONRPC10Client
from awsjson10.config import JSONRPC10Config
from awsjson10.models import GREETING_WITH_ERRORS, GreetingWithErrorsInput
from smithy_aws_core.aio.identity.process import AsyncProcessCredentialsResolver
from smithy_aws_core.auth import sigv4a
from smithy_aws_core.identity.process import ProcessCredentialsResolver
from smithy_core import waiters
from smithy_core.aio import waiters as async_waiters
from smithy_core.aio.pagination import AsyncPaginator
from smithy_core.aio.types import AsyncBytesReader
from smithy_core.auth import EndpointAuthResolver
from smithy_core.pagination import Paginator
from smithy_http import HTTPResponse, tuples_to_fields
from smithy_test import HTTPMockController, mock
from smithy_test.aio import mock_async

_JSON_CONTENT_TYPE = ("content-type", "application/x-amz-json-1.0")


# The mock replaces the credentials resolver, so tests of credential sources
# record requests with this transport instead.
class _RecordingTransport:
    """Returns the given bodies in order, then empty ones, and records the
    User-Agent of every request."""

    def __init__(self, *bodies: bytes) -> None:
        self.user_agents: list[str] = []
        self._bodies = list(bodies)

    def send(
        self, request: Any, *, context: Any = None, request_config: Any = None
    ) -> HTTPResponse:
        self.user_agents.append(request.fields["User-Agent"].as_string())
        return HTTPResponse(
            status=200,
            fields=tuples_to_fields([_JSON_CONTENT_TYPE]),
            body=self._bodies.pop(0) if self._bodies else b"{}",
        )


class _AsyncRecordingTransport(_RecordingTransport):
    async def send(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, request: Any, *, context: Any = None, request_config: Any = None
    ) -> HTTPResponse:
        return super().send(request, request_config=request_config, context=context)


@pytest.fixture(params=[True, False], ids=["sync", "async"])
def sync(request: pytest.FixtureRequest) -> bool:
    return request.param


def _transport(sync: bool, *bodies: bytes) -> _RecordingTransport:
    return (_RecordingTransport if sync else _AsyncRecordingTransport)(*bodies)


def _process_resolver(sync: bool, script: Path) -> Any:
    command = [sys.executable, str(script)]
    if sync:
        return ProcessCredentialsResolver(command)
    return AsyncProcessCredentialsResolver(command)


async def _invoke(sync: bool, calls: int, **config: Any) -> None:
    if sync:
        client = JSONRPC10Client(config=JSONRPC10Config.resolve(**config))
        for _ in range(calls):
            client.empty_input_and_empty_output()
        return
    async_client = AsyncJSONRPC10Client(
        config=await AsyncJSONRPC10Config.resolve(**config)
    )
    for _ in range(calls):
        await async_client.empty_input_and_empty_output()


def _business_metrics(user_agent: str) -> list[str]:
    return [part for part in user_agent.split() if part.startswith("m/")]


def _metric_values(user_agent: str) -> list[str]:
    """Return the metric values in a User-Agent's m/ section."""
    (metrics,) = _business_metrics(user_agent)
    return metrics.removeprefix("m/").split(",")


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Keep the host's AWS settings from changing what each call reports.
    for name in list(os.environ):
        if name.startswith("AWS_"):
            monkeypatch.delenv(name)


def _write_credentials_script(tmp_path: Path) -> Path:
    """Write a credential process script that prints fixed credentials."""
    script = tmp_path / "credentials.py"
    script.write_text(
        "import json\n"
        "print(json.dumps("
        "{'Version': 1, 'AccessKeyId': 'AKID', 'SecretAccessKey': 'secret'}))\n"
    )
    return script


async def _call(
    sync: bool, tmp_path: Path, transport: _RecordingTransport, **config: Any
) -> list[str]:
    # In-code keys, unless the test supplies its own credentials resolver.
    if "aws_credentials_identity_resolver" not in config:
        config = {
            "aws_access_key_id": "AKID",
            "aws_secret_access_key": "secret",
            **config,
        }
    missing = str(tmp_path / "missing")
    await _invoke(
        sync,
        1,
        config_file_path=missing,
        credentials_file_path=missing,
        region="us-west-2",
        transport=transport,
        **config,
    )
    return transport.user_agents


async def _call_mocked(
    sync: bool,
    tmp_path: Path,
    metrics: str,
    *,
    throttle_first: bool = False,
    **config: Any,
) -> None:
    missing = str(tmp_path / "missing")
    config = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        **config,
    }
    if sync:
        client = JSONRPC10Client(config=JSONRPC10Config.resolve(**config))
        with _expect_metrics(mock(client), metrics, throttle_first):
            client.empty_input_and_empty_output()
        return
    async_client = AsyncJSONRPC10Client(
        config=await AsyncJSONRPC10Config.resolve(**config)
    )
    with _expect_metrics(await mock_async(async_client), metrics, throttle_first):
        await async_client.empty_input_and_empty_output()


def _expect_metrics(
    controller: HTTPMockController, metrics: str, throttle_first: bool
) -> HTTPMockController:
    expectation = controller.expect_request(
        headers={"User-Agent": lambda ua: _business_metrics(ua) == [metrics]}
    )
    if throttle_first:
        expectation.times(2).respond_with(
            status_code=429,
            headers=dict([_JSON_CONTENT_TYPE]),
            body='{"__type":"ThrottlingException"}',
        )
    expectation.respond_with(headers=dict([_JSON_CONTENT_TYPE]), body="{}")
    return controller


async def test_reports_standard_retry_mode_by_default(
    sync: bool, tmp_path: Path
) -> None:
    await _call_mocked(sync, tmp_path, "m/E,e")


async def test_reports_adaptive_retry_mode(sync: bool, tmp_path: Path) -> None:
    await _call_mocked(sync, tmp_path, "m/F,e", retry_mode="adaptive")


async def test_reports_adaptive_retry_mode_from_environment(
    sync: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_RETRY_MODE", "adaptive")
    await _call_mocked(sync, tmp_path, "m/F,e")


async def test_reports_endpoint_override(sync: bool, tmp_path: Path) -> None:
    await _call_mocked(sync, tmp_path, "m/E,N,e", endpoint_uri="https://localhost:8443")


async def test_reports_endpoint_override_from_environment(
    sync: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_ENDPOINT_URL_JSON_RPC_10", "https://localhost:8443")
    await _call_mocked(sync, tmp_path, "m/E,N,e")


@pytest.mark.parametrize(
    "min_size,metrics",
    [
        pytest.param(0, "m/E,L,e", id="compressed"),
        pytest.param(10240, "m/E,e", id="below-minimum-size"),
    ],
)
async def test_reports_gzip_request_compression(
    sync: bool, tmp_path: Path, min_size: int, metrics: str
) -> None:
    transport = _transport(sync)
    missing = str(tmp_path / "missing")
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        "transport": transport,
        "request_min_compression_size_bytes": min_size,
    }
    if sync:
        client = JSONRPC10Client(config=JSONRPC10Config.resolve(**config))
        client.put_with_content_encoding(data="hello")
    else:
        async_client = AsyncJSONRPC10Client(
            config=await AsyncJSONRPC10Config.resolve(**config)
        )
        await async_client.put_with_content_encoding(data="hello")
    assert [_business_metrics(ua) for ua in transport.user_agents] == [[metrics]]


async def test_reports_paginator_on_every_page(sync: bool, tmp_path: Path) -> None:
    # The first page's greeting is the next page's token; the second page has none.
    transport = _transport(sync, b'{"greeting":"page-2"}')
    missing = str(tmp_path / "missing")
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        "transport": transport,
    }
    request = GreetingWithErrorsInput(greeting="page-1")
    if sync:
        client = JSONRPC10Client(config=JSONRPC10Config.resolve(**config))
        paginator = Paginator(
            request,
            client.greeting_with_errors,
            input_token="greeting",
            output_token=["greeting"],
        )
        pages = list(paginator)
        client.greeting_with_errors(request)
    else:
        async_client = AsyncJSONRPC10Client(
            config=await AsyncJSONRPC10Config.resolve(**config)
        )
        async_paginator = AsyncPaginator(
            request,
            async_client.greeting_with_errors,
            input_token="greeting",
            output_token=["greeting"],
        )
        pages = [page async for page in async_paginator]
        await async_client.greeting_with_errors(request)

    assert len(pages) == 2
    *paged, direct = transport.user_agents
    assert len(paged) == 2
    assert all("C" in _metric_values(user_agent) for user_agent in paged)
    # A call the user makes directly isn't reported as paginated.
    assert "C" not in _metric_values(direct)


async def test_reports_waiter_on_every_attempt(sync: bool, tmp_path: Path) -> None:
    # The test service has no waiters, so this one is added to GreetingWithErrors:
    # it retries until the greeting is "ready", which the second response sends.
    kind, namespace, name, _, *members = GREETING_WITH_ERRORS.static_schema
    acceptor = {
        "state": "success",
        "matcher": {
            "output": {
                "path": "greeting",
                "expected": "ready",
                "comparator": "stringEquals",
            }
        },
    }
    operation = replace(
        GREETING_WITH_ERRORS,
        static_schema=(
            kind,
            namespace,
            name,
            {"smithy.waiters#waitable": {"Ready": {"acceptors": [acceptor]}}},
            *members,
        ),
    )
    transport = _transport(sync, b"{}", b'{"greeting":"ready"}')
    missing = str(tmp_path / "missing")
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        "transport": transport,
    }
    request = GreetingWithErrorsInput()
    options: dict[str, Any] = {
        "max_wait_time": 60,
        "min_delay": 0.001,
        "max_delay": 0.001,
    }
    if sync:
        client = JSONRPC10Client(config=JSONRPC10Config.resolve(**config))
        waiters.wait(
            request, operation, client.greeting_with_errors, "Ready", **options
        )
        client.greeting_with_errors(request)
    else:
        async_client = AsyncJSONRPC10Client(
            config=await AsyncJSONRPC10Config.resolve(**config)
        )
        await async_waiters.wait_async(
            request, operation, async_client.greeting_with_errors, "Ready", **options
        )
        await async_client.greeting_with_errors(request)

    *attempts, direct = transport.user_agents
    assert len(attempts) == 2
    assert all("B" in _metric_values(user_agent) for user_agent in attempts)
    # A call the user makes directly isn't reported as a waiter's.
    assert "B" not in _metric_values(direct)


async def test_retried_call_sends_same_business_metrics_once(
    sync: bool, tmp_path: Path
) -> None:
    await _call_mocked(
        sync,
        tmp_path,
        "m/E,N,e",
        throttle_first=True,
        endpoint_uri="https://localhost:8443",
    )


async def test_reports_process_resolver_used_directly(
    sync: bool, tmp_path: Path
) -> None:
    script = _write_credentials_script(tmp_path)
    user_agents = await _call(
        sync,
        tmp_path,
        _transport(sync),
        aws_credentials_identity_resolver=_process_resolver(sync, script),
    )
    assert _business_metrics(user_agents[0]) == ["m/E,w"]


async def _call_with_credential_chain(
    sync: bool, tmp_path: Path, transport: _RecordingTransport, config_file: str = ""
) -> list[str]:
    # No credentials in code, so the client resolves them with its credential chain.
    config_path = tmp_path / "config"
    config_path.write_text(config_file)
    # The second call is served from cached credentials.
    await _invoke(
        sync,
        2,
        config_file_path=str(config_path),
        credentials_file_path=str(tmp_path / "missing"),
        region="us-west-2",
        transport=transport,
    )
    return transport.user_agents


async def test_reports_environment_credentials(
    sync: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKID")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret")
    user_agents = await _call_with_credential_chain(sync, tmp_path, _transport(sync))
    assert [_business_metrics(ua) for ua in user_agents] == [["m/E,g"], ["m/E,g"]]


async def test_reports_resolved_account_id(
    sync: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKID")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setenv("AWS_ACCOUNT_ID", "123456789012")
    user_agents = await _call_with_credential_chain(sync, tmp_path, _transport(sync))
    assert _business_metrics(user_agents[0]) == ["m/E,g,T"]


@pytest.mark.parametrize(
    "config_file",
    [
        "[default]\naws_access_key_id = AKID\naws_secret_access_key = secret\n",
        "[default]\n"
        "aws_access_key_id = AKID\n"
        "aws_secret_access_key = secret\n"
        "aws_session_token = token\n",
    ],
    ids=["static_keys", "session_keys"],
)
async def test_reports_profile_credentials(
    sync: bool, tmp_path: Path, config_file: str
) -> None:
    user_agents = await _call_with_credential_chain(
        sync, tmp_path, _transport(sync), config_file
    )
    assert [_business_metrics(ua) for ua in user_agents] == [["m/E,n"], ["m/E,n"]]


async def test_reports_profile_credential_process(sync: bool, tmp_path: Path) -> None:
    script = _write_credentials_script(tmp_path)
    # Quoted so that paths with spaces stay one argument each.
    config_file = f'[default]\ncredential_process = "{sys.executable}" "{script}"\n'
    user_agents = await _call_with_credential_chain(
        sync, tmp_path, _transport(sync), config_file
    )
    assert _business_metrics(user_agents[0]) == ["m/E,v,w"]


# The awsJson1.0 test service has no SigV4a, so SigV4a is checked through the
# generated features client (codegen-output/features), which has both traits and
# a global endpoint whose rules return only SigV4a.
class _CborTransport(_RecordingTransport):
    def __init__(self) -> None:
        super().__init__()
        self.authorizations: list[str] = []

    def send(
        self, request: Any, *, context: Any = None, request_config: Any = None
    ) -> HTTPResponse:
        self.user_agents.append(request.fields["User-Agent"].as_string())
        self.authorizations.append(request.fields["Authorization"].as_string())
        return HTTPResponse(
            status=200,
            fields=tuples_to_fields(
                [
                    ("Content-Type", "application/cbor"),
                    ("smithy-protocol", "rpc-v2-cbor"),
                ]
            ),
            # CBOR {"id": "n1"}
            body=b"\xa1\x62id\x62n1",
        )


class _AsyncCborTransport(_CborTransport):
    async def send(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, request: Any, *, context: Any = None, request_config: Any = None
    ) -> HTTPResponse:
        response = super().send(request, request_config=request_config, context=context)
        return replace(response, body=AsyncBytesReader(response.body))


async def _put_note(sync: bool, tmp_path: Path, **overrides: Any) -> _CborTransport:
    features = pytest.importorskip("features")
    transport = _CborTransport() if sync else _AsyncCborTransport()
    missing = str(tmp_path / "missing")
    endpoint_id = overrides.pop("endpoint_id", None)
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        "transport": transport,
        **overrides,
    }
    if sync:
        client = features.FieldNotesClient(
            config=features.FieldNotesConfig.resolve(**config)
        )
        client.put_note(text="hi", endpoint_id=endpoint_id)
        client.put_note(text="hi", endpoint_id=endpoint_id)
    else:
        async_client = features.AsyncFieldNotesClient(
            config=await features.AsyncFieldNotesConfig.resolve(**config)
        )
        await async_client.put_note(text="hi", endpoint_id=endpoint_id)
        await async_client.put_note(text="hi", endpoint_id=endpoint_id)
    return transport


def _endpoint_auth_resolver() -> EndpointAuthResolver:
    auth = pytest.importorskip("features.auth")
    return EndpointAuthResolver(auth.HTTPAuthSchemeResolver())


@pytest.mark.parametrize(
    "overrides,algorithm,metrics",
    [
        pytest.param({}, "AWS4-HMAC-SHA256", "m/E,e,Z,W,M", id="sigv4-by-default"),
        pytest.param(
            {"auth_scheme_preference": ["sigv4a"]},
            "AWS4-ECDSA-P256-SHA256",
            "m/E,e,Z,W,S,M",
            id="sigv4a-by-preference",
        ),
        pytest.param(
            {"endpoint_id": "abcde.veo", "auth_scheme_resolver": "endpoint"},
            "AWS4-ECDSA-P256-SHA256",
            "m/E,e,Z,W,S,M",
            id="sigv4a-by-endpoint",
        ),
        pytest.param(
            {"endpoint_id": "abcde.veo"},
            "AWS4-HMAC-SHA256",
            "m/E,e,Z,W,M",
            id="endpoint-sigv4a-ignored-by-modeled-resolver",
        ),
    ],
)
async def test_reports_sigv4a_signing(
    sync: bool,
    tmp_path: Path,
    overrides: dict[str, Any],
    algorithm: str,
    metrics: str,
) -> None:
    if overrides.get("auth_scheme_resolver") == "endpoint":
        overrides = {**overrides, "auth_scheme_resolver": _endpoint_auth_resolver()}
    transport = await _put_note(sync, tmp_path, **overrides)
    assert [a.split(" ")[0] for a in transport.authorizations] == [algorithm] * 2
    # Every call reports it, once.
    assert [_business_metrics(ua) for ua in transport.user_agents] == [[metrics]] * 2


async def test_sigv4a_fallback_to_sigv4_does_not_report_sigv4a_signing(
    sync: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Without cryptography, the preferred SigV4a is skipped and SigV4 signs.
    monkeypatch.setattr(sigv4a, "_HAS_SIGV4A", False)
    transport = await _put_note(sync, tmp_path, auth_scheme_preference=["sigv4a"])
    assert [a.split(" ")[0] for a in transport.authorizations] == [
        "AWS4-HMAC-SHA256"
    ] * 2
    assert [_business_metrics(ua) for ua in transport.user_agents] == [
        ["m/E,e,Z,W,M"]
    ] * 2
