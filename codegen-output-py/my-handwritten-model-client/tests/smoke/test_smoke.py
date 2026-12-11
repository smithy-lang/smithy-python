from collections.abc import Awaitable, Callable

from my_handwritten_model_client.aio.client import AsyncMyHandwrittenModel
from my_handwritten_model_client.models import ItemNotFound
from pytest import raises
from smithy_core.exceptions import CallError

# Smoke tests from the smokeTests traits of smithy.python.tests.handwritten#MyHandwrittenModel.

type SmokeClient = Callable[..., Awaitable[AsyncMyHandwrittenModel]]


async def test_get_item_not_found(smoke_client: SmokeClient) -> None:
    client = await smoke_client()
    with raises(ItemNotFound):
        await client.get_item(id="missing")


async def test_get_item_failure(smoke_client: SmokeClient) -> None:
    client = await smoke_client()
    # A client-side error, such as missing credentials, doesn't count.
    with raises(CallError) as error:
        await client.get_item(id="bad")
    assert error.value.response_metadata.http_status_code is not None


async def test_list_items_success(smoke_client: SmokeClient) -> None:
    client = await smoke_client()
    await client.list_items(page_size=1)
