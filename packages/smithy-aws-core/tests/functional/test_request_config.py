#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""A client config's ``http_request_config`` reaching the transport.

The client puts it in the call context under ``HTTP_REQUEST_CONFIG``, where the
HTTP clients read it. Drives the generated awsJson1.0 client (``codegen-output/aws-json-1-0``) and checks
what the pipeline hands the transport's ``send``.
"""

import inspect
import os
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("awsjson10")

from awsjson10.aio.client import AsyncJSONRPC10Client
from awsjson10.aio.config import AsyncJSONRPC10Config
from awsjson10.client import JSONRPC10Client
from awsjson10.config import JSONRPC10Config
from smithy_core.interceptors import InputContext, Interceptor
from smithy_http import HTTPResponse, tuples_to_fields
from smithy_http.interfaces import HTTP_REQUEST_CONFIG, HTTPRequestConfiguration


class _RecordingTransport:
    """Returns empty responses and records the context of every send."""

    TIMEOUT_EXCEPTIONS = ()

    def __init__(self) -> None:
        self.contexts: list[Any] = []

    def send(self, request: Any, *, context: Any) -> HTTPResponse:
        self.contexts.append(context)
        return HTTPResponse(
            status=200,
            fields=tuples_to_fields([("content-type", "application/x-amz-json-1.0")]),
            body=b"{}",
        )


class _AsyncRecordingTransport(_RecordingTransport):
    async def send(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, request: Any, *, context: Any
    ) -> HTTPResponse:
        return super().send(request, context=context)


@pytest.fixture(params=[True, False], ids=["sync", "async"])
def sync(request: pytest.FixtureRequest) -> bool:
    return request.param


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Keep the host's AWS settings out of the client's config.
    for name in list(os.environ):
        if name.startswith("AWS_"):
            monkeypatch.delenv(name)


async def _call(sync: bool, tmp_path: Path, **overrides: Any) -> _RecordingTransport:
    """Make one call with the given config overrides, returning its transport."""
    missing = str(tmp_path / "missing")
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
        **overrides,
    }
    if sync:
        transport = _RecordingTransport()
        client: Any = JSONRPC10Client(
            config=JSONRPC10Config.resolve(transport=transport, **config)
        )
    else:
        transport = _AsyncRecordingTransport()
        client = AsyncJSONRPC10Client(
            config=await AsyncJSONRPC10Config.resolve(transport=transport, **config)
        )

    result = client.empty_input_and_empty_output()
    if inspect.isawaitable(result):
        await result
    return transport


@pytest.mark.parametrize(
    "http_request_config",
    [HTTPRequestConfiguration(read_timeout=5.0), None],
    ids=["set", "unset"],
)
async def test_client_config_request_config_reaches_the_transport(
    sync: bool,
    tmp_path: Path,
    http_request_config: HTTPRequestConfiguration | None,
) -> None:
    overrides = (
        {}
        if http_request_config is None
        else {"http_request_config": http_request_config}
    )

    transport = await _call(sync, tmp_path, **overrides)

    [context] = transport.contexts
    assert context.get(HTTP_REQUEST_CONFIG) is http_request_config


class _OverrideInterceptor(Interceptor[Any, Any, Any, Any]):
    """Stands in for a caller setting one call's request configuration."""

    def __init__(self, request_config: HTTPRequestConfiguration) -> None:
        self.request_config = request_config

    def read_before_execution(self, context: InputContext[Any]) -> None:
        context.properties[HTTP_REQUEST_CONFIG] = self.request_config


async def test_callers_interceptor_takes_precedence_over_the_client_config(
    sync: bool, tmp_path: Path
) -> None:
    override = HTTPRequestConfiguration(read_timeout=1.0)

    transport = await _call(
        sync,
        tmp_path,
        http_request_config=HTTPRequestConfiguration(read_timeout=5.0),
        interceptors=[_OverrideInterceptor(override)],
    )

    [context] = transport.contexts
    assert context[HTTP_REQUEST_CONFIG] is override
