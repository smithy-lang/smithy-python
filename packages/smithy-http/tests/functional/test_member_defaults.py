#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import json
from typing import Any

import pytest

pytest.importorskip("rpcv2json")

from rpcv2json.client import RpcV2JsonProtocol
from rpcv2json.config import Config
from rpcv2json.models import (
    ClientOptionalDefaults,
    Defaults,
    OperationWithDefaultsInput,
)
from smithy_core.retries import SimpleRetryStrategy
from smithy_test import mock

_JSON = {"Content-Type": "application/json", "Smithy-Protocol": "rpc-v2-json"}


@pytest.mark.parametrize(
    ("request_input", "sent"),
    [
        (OperationWithDefaultsInput(), {}),
        (
            OperationWithDefaultsInput(
                top_level_default="hi", other_top_level_default=0
            ),
            {"topLevelDefault": "hi", "otherTopLevelDefault": 0},
        ),
        (
            OperationWithDefaultsInput(
                client_optional_defaults=ClientOptionalDefaults()
            ),
            {"clientOptionalDefaults": {}},
        ),
    ],
    ids=["unset", "set-to-default", "client-optional"],
)
def test_top_level_members_are_sent_only_when_set(
    request_input: OperationWithDefaultsInput, sent: dict[str, Any]
) -> None:
    assert _send(request_input) == sent


def test_nested_members_are_sent_with_their_defaults() -> None:
    sent = _send(OperationWithDefaultsInput(defaults=Defaults(default_integer=20)))

    assert sent["defaults"]["defaultString"] == "hi"
    assert sent["defaults"]["zeroInteger"] == 0
    assert sent["defaults"]["defaultInteger"] == 20


def test_response_members_take_their_defaults() -> None:
    client = _client()
    with mock(client) as controller:
        controller.expect_request().respond_with(headers=_JSON, body="{}")

        output = client.operation_with_defaults()

    assert output.default_string == "hi"
    assert output.zero_integer == 0
    assert output.default_list == []


def _send(request_input: OperationWithDefaultsInput) -> dict[str, Any]:
    client = _client()
    with mock(client) as controller:
        controller.expect_request().respond_with(headers=_JSON, body="{}")

        client.operation_with_defaults(request_input)

    (request,) = controller.requests
    return json.loads(request.body)  # pyright: ignore[reportArgumentType]


def _client() -> RpcV2JsonProtocol:
    return RpcV2JsonProtocol(
        Config(
            endpoint_uri="https://example.com",
            retry_strategy=SimpleRetryStrategy(max_attempts=1),
        )
    )
