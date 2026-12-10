#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false
import os
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest

pytest.importorskip("awsjson10")

from awsjson10.aio.client import AsyncJSONRPC10Client
from awsjson10.aio.config import AsyncJSONRPC10Config
from awsjson10.client import JSONRPC10Client
from awsjson10.config import JSONRPC10Config
from smithy_test import mock
from smithy_test.aio import mock_async

_JSON = {"Content-Type": "application/x-amz-json-1.0"}
_FIELDS: dict[str, Any] = {
    "region": "us-west-2",
    "aws_access_key_id": "test-access-key-id",
    "aws_secret_access_key": "test-secret-access-key",
}


@pytest.fixture(autouse=True)
def environment() -> Iterator[None]:
    with patch.dict(
        os.environ,
        {
            "AWS_CONFIG_FILE": os.devnull,
            "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
            "AWS_EC2_METADATA_DISABLED": "true",
        },
        clear=True,
    ):
        yield


@pytest.mark.parametrize(
    ("environment", "connect_timeout"),
    [
        ({}, 3.1),
        ({"AWS_DEFAULTS_MODE": "In-Region"}, 1.1),
        ({"AWS_DEFAULTS_MODE": "mobile"}, 30.0),
        ({"AWS_DEFAULTS_MODE": "legacy"}, 60.0),
        (
            {
                "AWS_DEFAULTS_MODE": "auto",
                "AWS_EXECUTION_ENV": "AWS_Lambda",
                "AWS_REGION": "us-west-2",
            },
            1.1,
        ),
    ],
    ids=["unset", "in-region", "mobile", "legacy", "auto"],
)
def test_default_transport_takes_the_mode_connect_timeout(
    environment: dict[str, str], connect_timeout: float
) -> None:
    with patch.dict(os.environ, environment):
        config = JSONRPC10Config.resolve(**_FIELDS)

    assert config.transport._config.connect_timeout == connect_timeout
    client = JSONRPC10Client(config=config)
    with mock(client) as controller:
        controller.expect_request().respond_with(headers=_JSON, body="{}")

        client.empty_input_and_empty_output()


def test_set_connect_timeout_wins_over_the_mode() -> None:
    config = JSONRPC10Config.resolve(
        **_FIELDS, defaults_mode="mobile", connect_timeout=5
    )

    assert config.transport._config.connect_timeout == 5


async def test_async_default_transport_takes_the_mode_connect_timeout() -> None:
    config = await AsyncJSONRPC10Config.resolve(**_FIELDS, defaults_mode="in-region")

    assert config.transport._session.timeout.sock_connect == 1.1
    async with AsyncJSONRPC10Client(config=config) as client:
        with await mock_async(client) as controller:
            controller.expect_request().respond_with(headers=_JSON, body="{}")

            await client.empty_input_and_empty_output()
