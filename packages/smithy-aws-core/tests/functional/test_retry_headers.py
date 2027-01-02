#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""The retry information headers through a generated AWS client.

Drives the generated awsJson1.0 client (``codegen-output/aws-json-1-0``) and checks
the headers of every attempt the sync and async clients send.
"""

import os
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("awsjson10")

from awsjson10.aio.client import AsyncJSONRPC10Client
from awsjson10.aio.config import AsyncJSONRPC10Config
from awsjson10.client import JSONRPC10Client
from awsjson10.config import JSONRPC10Config
from smithy_test import HTTPMockController, mock
from smithy_test.aio import mock_async

_JSON = {"Content-Type": "application/x-amz-json-1.0"}


@pytest.fixture(params=[True, False], ids=["sync", "async"])
def sync(request: pytest.FixtureRequest) -> bool:
    return request.param


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Keep the host's AWS settings, such as AWS_MAX_ATTEMPTS, from changing the headers.
    for name in list(os.environ):
        if name.startswith("AWS_"):
            monkeypatch.delenv(name)


def _expect(controller: HTTPMockController, throttles: int, calls: int) -> None:
    expectation = controller.expect_request().times(throttles + calls)
    for _ in range(throttles):
        expectation.respond_with(429, _JSON, '{"__type":"ThrottlingException"}')
    expectation.respond_with(200, _JSON, "{}")


async def _call(
    sync: bool, tmp_path: Path, header: str, throttles: int = 0, calls: int = 1
) -> list[str]:
    """Return the value of ``header`` on every request the client sends.

    The first ``throttles`` requests are throttled, so the client retries them.
    """
    missing = str(tmp_path / "missing")
    config: dict[str, Any] = {
        "config_file_path": missing,
        "credentials_file_path": missing,
        "region": "us-west-2",
        "aws_access_key_id": "AKID",
        "aws_secret_access_key": "secret",
    }
    if sync:
        client = JSONRPC10Client(config=JSONRPC10Config.resolve(**config))
        with mock(client) as controller:
            _expect(controller, throttles, calls)
            for _ in range(calls):
                client.empty_input_and_empty_output()
    else:
        async_config = await AsyncJSONRPC10Config.resolve(**config)
        async with AsyncJSONRPC10Client(config=async_config) as async_client:
            with await mock_async(async_client) as controller:
                _expect(controller, throttles, calls)
                for _ in range(calls):
                    await async_client.empty_input_and_empty_output()
    return [request.fields[header].as_string() for request in controller.requests]


async def test_sends_same_invocation_id_on_every_attempt(
    sync: bool, tmp_path: Path
) -> None:
    invocation_ids = await _call(sync, tmp_path, "amz-sdk-invocation-id", throttles=2)
    assert len(invocation_ids) == 3
    assert len(set(invocation_ids)) == 1


async def test_sends_a_new_invocation_id_on_each_call(
    sync: bool, tmp_path: Path
) -> None:
    first, second = await _call(sync, tmp_path, "amz-sdk-invocation-id", calls=2)
    assert first != second


async def test_sends_attempt_number_and_max_attempts(
    sync: bool, tmp_path: Path
) -> None:
    assert await _call(sync, tmp_path, "amz-sdk-request", throttles=2) == [
        "attempt=1; max=3",
        "attempt=2; max=3",
        "attempt=3; max=3",
    ]


async def test_signs_retry_headers(sync: bool, tmp_path: Path) -> None:
    (signed,) = await _call(sync, tmp_path, "authorization")
    assert "amz-sdk-invocation-id" in signed
    assert "amz-sdk-request" in signed
