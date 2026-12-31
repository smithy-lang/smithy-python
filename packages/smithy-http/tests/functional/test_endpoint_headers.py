#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from features.aio.client import AsyncFieldNotesClient
from features.aio.config import AsyncFieldNotesConfig
from features.client import FieldNotesClient
from features.config import FieldNotesConfig
from smithy_test import mock
from smithy_test.aio import mock_async


def test_endpoint_headers_are_sent() -> None:
    client = FieldNotesClient(
        FieldNotesConfig.resolve(region="us-west-2", stage="beta")
    )
    with mock(client) as controller:
        controller.expect_request(
            hostname="thing.beta.example.com", headers={"x-kind": "put"}
        )

        client.put_thing(name="thing")


async def test_async_endpoint_headers_are_sent() -> None:
    config = await AsyncFieldNotesConfig.resolve(region="us-west-2", stage="beta")
    async with AsyncFieldNotesClient(config) as client:
        with await mock_async(client) as controller:
            controller.expect_request(
                hostname="thing.beta.example.com", headers={"x-kind": "put"}
            )

            await client.put_thing(name="thing")
