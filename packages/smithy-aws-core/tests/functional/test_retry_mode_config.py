#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import os
from collections.abc import Iterator
from unittest.mock import patch

import pytest

pytest.importorskip("awsjson10")

from awsjson10.client import JSONRPC10Client
from awsjson10.config import JSONRPC10Config
from smithy_test import mock

_JSON = {"Content-Type": "application/x-amz-json-1.0"}


@pytest.fixture(autouse=True)
def environment() -> Iterator[None]:
    with patch.dict(
        os.environ,
        {
            "AWS_CONFIG_FILE": os.devnull,
            "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
            "AWS_MAX_ATTEMPTS": "2",
        },
        clear=True,
    ):
        yield


@pytest.mark.parametrize(
    ("value", "mode"), [("Standard", "standard"), ("ADAPTIVE", "adaptive")]
)
def test_retry_mode_from_the_environment_is_case_insensitive(
    value: str, mode: str
) -> None:
    with patch.dict(os.environ, {"AWS_RETRY_MODE": value}):
        _assert_retries(mode)


def test_uppercase_legacy_falls_back_to_standard() -> None:
    with (
        patch.dict(os.environ, {"AWS_RETRY_MODE": "LEGACY"}),
        pytest.warns(UserWarning, match="legacy"),
    ):
        _assert_retries("standard")


def _assert_retries(mode: str) -> None:
    config = JSONRPC10Config.resolve(
        region="us-west-2",
        aws_access_key_id="test-access-key-id",
        aws_secret_access_key="test-secret-access-key",
    )
    assert config.retry_mode == mode
    client = JSONRPC10Client(config=config)
    with mock(client) as controller:
        controller.expect_request().times(2).respond_with(
            500, _JSON, "{}"
        ).respond_with(200, _JSON, "{}")

        client.empty_input_and_empty_output()

    assert len(controller.requests) == 2
