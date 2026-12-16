# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A pytest plugin that answers the features client's generated smoke tests."""

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from features.aio.client import AsyncFieldNotesClient
from features.aio.config import AsyncFieldNotesConfig
from smithy_test.aio import mock_async

_HEADERS = {"Content-Type": "application/cbor", "smithy-protocol": "rpc-v2-cbor"}
_EMPTY = b"\xa0"
# {"__type": "example.features#NoteNotFound"}
_NOT_FOUND = b"\xa1\x66__type\x78\x1dexample.features#NoteNotFound"
# {"__type": "smithy.python.tests.handwritten#ItemNotFound"}
_ITEM_NOT_FOUND = b"\xa1\x66__type\x78\x2csmithy.python.tests.handwritten#ItemNotFound"

_RESPONSES: dict[str, tuple[int, bytes]] = {
    "test_describe_note_not_found": (400, _NOT_FOUND),
    "test_describe_note_failure": (500, _EMPTY),
    "test_get_item_not_found": (400, _ITEM_NOT_FOUND),
    "test_get_item_failure": (500, _EMPTY),
}


@pytest.fixture
async def smoke_client(
    request: pytest.FixtureRequest,
) -> AsyncIterator[Callable[..., Awaitable[AsyncFieldNotesClient]]]:
    status, body = _RESPONSES.get(request.node.name, (200, _EMPTY))
    clients: list[AsyncFieldNotesClient] = []

    async def make(**fields: Any) -> AsyncFieldNotesClient:
        config = await AsyncFieldNotesConfig.resolve(
            endpoint_uri="https://example.com", **fields
        )
        client = AsyncFieldNotesClient(config=config)
        clients.append(client)
        controller = await mock_async(client)
        controller.expect_request().respond_with(status, _HEADERS, body)
        return client

    yield make
    for client in clients:
        await client.close()
