#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import json
from base64 import b64encode

import pytest

pytest.importorskip("restjson")

from restjson.aio.client import AsyncRestJsonProtocolClient
from restjson.aio.config import AsyncRestJsonProtocolConfig
from restjson.client import RestJsonProtocolClient
from restjson.config import RestJsonProtocolConfig
from restjson.models import MediaTypeHeaderInput
from smithy_core.types import JsonString
from smithy_test import mock
from smithy_test.aio import mock_async

NESTED_JSON = {"a": [1, 2, {"b": None}], "c": "d"}
NON_ASCII = '{"name": "caf\u00e9 \u2603"}'


def _header(value: str) -> str:
    return b64encode(value.encode("utf-8")).decode("ascii")


@pytest.mark.parametrize(
    "value",
    [
        JsonString.from_json(NESTED_JSON),
        JsonString(NON_ASCII),
        "true",
    ],
)
def test_media_type_header_is_base64_encoded(value: str) -> None:
    client = RestJsonProtocolClient(RestJsonProtocolConfig.resolve(region="us-west-2"))
    with mock(client) as controller:
        controller.expect_request(
            method="GET",
            path="/MediaTypeHeader",
            headers={"X-Json": _header(value)},
        )

        client.media_type_header(MediaTypeHeaderInput(json=value))


@pytest.mark.parametrize(
    "value",
    [
        JsonString.from_json(NESTED_JSON),
        JsonString(NON_ASCII),
        "true",
    ],
)
async def test_async_media_type_header_is_base64_encoded(value: str) -> None:
    config = await AsyncRestJsonProtocolConfig.resolve(region="us-west-2")
    async with AsyncRestJsonProtocolClient(config) as client:
        with await mock_async(client) as controller:
            controller.expect_request(
                method="GET",
                path="/MediaTypeHeader",
                headers={"X-Json": _header(value)},
            )

            await client.media_type_header(MediaTypeHeaderInput(json=value))


@pytest.mark.parametrize(
    "value",
    [json.dumps(NESTED_JSON), NON_ASCII, "true"],
)
def test_media_type_header_is_base64_decoded(value: str) -> None:
    client = RestJsonProtocolClient(RestJsonProtocolConfig.resolve(region="us-west-2"))
    with mock(client) as controller:
        controller.expect_request().respond_with(headers={"X-Json": _header(value)})

        output = client.media_type_header(MediaTypeHeaderInput())

    assert output.json == value


async def test_async_media_type_header_is_base64_decoded() -> None:
    config = await AsyncRestJsonProtocolConfig.resolve(region="us-west-2")
    async with AsyncRestJsonProtocolClient(config) as client:
        with await mock_async(client) as controller:
            controller.expect_request().respond_with(
                headers={"X-Json": _header(NON_ASCII)}
            )

            output = await client.media_type_header(MediaTypeHeaderInput())

    assert output.json == NON_ASCII
