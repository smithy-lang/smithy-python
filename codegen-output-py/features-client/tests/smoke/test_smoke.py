from collections.abc import Awaitable, Callable

from features_client.aio.client import AsyncFieldNotesClient
from features_client.models import NoteNotFound
from pytest import mark, raises
from smithy_core.exceptions import CallError

# Smoke tests from the smokeTests traits of example.features#FieldNotes.

type SmokeClient = Callable[..., Awaitable[AsyncFieldNotesClient]]


async def test_describe_note_not_found(smoke_client: SmokeClient) -> None:
    client = await smoke_client(region="us-west-2")
    with raises(NoteNotFound):
        await client.describe_note(id="missing")


async def test_describe_note_failure(smoke_client: SmokeClient) -> None:
    client = await smoke_client(region="us-west-2")
    # A client-side error, such as missing credentials, doesn't count.
    with raises(CallError) as error:
        await client.describe_note(id="bad")
    assert error.value.response_metadata.http_status_code is not None


async def test_ping_success(smoke_client: SmokeClient) -> None:
    client = await smoke_client()
    await client.ping()


@mark.skip(reason="No config field sets the vendor param useFips")
async def test_ping_fips(smoke_client: SmokeClient) -> None:
    client = await smoke_client(region="us-west-2")
    await client.ping()


async def test_put_thing_success(smoke_client: SmokeClient) -> None:
    client = await smoke_client(region="eu-west-1")
    await client.put_thing(name="thing", tag={"key": "k", "value": "v"}, plugins_=["p"])
