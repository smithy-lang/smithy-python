#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import asyncio
from collections.abc import AsyncIterator
from io import BytesIO
from typing import Any, Self
from unittest.mock import Mock

import pytest
from smithy_core.aio.types import (
    AsyncBytesProvider,
    AsyncBytesReader,
    AsyncSeekableBytesReader,
)
from smithy_core.exceptions import SmithyError


class _AsyncIteratorWrapper:
    def __init__(self, source: BytesIO, chunk_size: int = -1):
        self._source = source
        self._chunk_size = chunk_size

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> bytes:
        data = self._source.read(self._chunk_size)
        if data:
            return data
        raise StopAsyncIteration


class _SeekableAsyncIteratorWrapper(_AsyncIteratorWrapper):
    async def seek(self, offset: int, whence: int = 0) -> int:
        return self._source.seek(offset, whence)

    def tell(self) -> int:
        return self._source.tell()


async def test_seekable_async_iterator_rewind_discards_buffered_remainder() -> None:
    reader = AsyncBytesReader(_SeekableAsyncIteratorWrapper(BytesIO(b"payload")))
    assert await reader.read(1) == b"p"
    assert await reader.seek(0) == 0
    assert await reader.read() == b"payload"


async def test_seekable_async_iterator_reports_logical_position() -> None:
    reader = AsyncBytesReader(_SeekableAsyncIteratorWrapper(BytesIO(b"payload")))
    assert await reader.read(1) == b"p"
    assert reader.tell() == 1
    assert await reader.seek(0, 1) == 1
    assert await reader.read() == b"ayload"


@pytest.mark.parametrize(
    "offset, whence, expected", [(1, 1, 2), (-1, 1, 0), (-2, 2, 5)]
)
async def test_seekable_async_iterator_seek_uses_logical_position(
    offset: int, whence: int, expected: int
) -> None:
    payload = b"payload"
    reader = AsyncBytesReader(_SeekableAsyncIteratorWrapper(BytesIO(payload)))
    assert await reader.read(1) == b"p"
    assert await reader.seek(offset, whence) == expected
    assert reader.tell() == expected
    assert await reader.read() == payload[expected:]


async def test_seekable_async_iterator_failed_seek_preserves_buffer() -> None:
    reader = AsyncBytesReader(_SeekableAsyncIteratorWrapper(BytesIO(b"payload")))
    assert await reader.read(1) == b"p"
    with pytest.raises(ValueError):
        await reader.seek(-1)
    assert reader.tell() == 1
    assert await reader.read() == b"ayload"


async def test_seekable_async_iterator_rewinds_nonzero_source_origin() -> None:
    source = BytesIO(b"prefixpayload")
    source.seek(6)
    reader = AsyncBytesReader(_SeekableAsyncIteratorWrapper(source))
    assert await reader.read(1) == b"p"
    assert reader.tell() == 7
    assert await reader.seek(6) == 6
    assert await reader.read() == b"payload"


async def test_read_bytes() -> None:
    reader = AsyncBytesReader(b"foo")
    assert reader.seekable()
    assert reader.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3


async def test_buffered_seekable_read_byes() -> None:
    reader = AsyncSeekableBytesReader(b"foo")
    assert reader.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3


async def test_read_bytearray() -> None:
    reader = AsyncBytesReader(bytearray(b"foo"))
    assert reader.seekable()
    assert reader.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3


async def test_buffered_seekable_read_bytearray() -> None:
    reader = AsyncSeekableBytesReader(bytearray(b"foo"))
    assert reader.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3


async def test_read_byte_stream() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(source)
    assert reader.seekable()
    assert reader.tell() == 0 == source.tell()
    assert await reader.read() == b"foo"
    assert reader.tell() == 3 == source.tell()


async def test_buffered_seekable_read_byte_stream() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(source)
    assert reader.tell() == 0
    assert source.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3
    assert source.tell() == 3


async def test_read_async_byte_stream() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(AsyncBytesReader(source))
    assert reader.seekable()
    assert reader.tell() == 0 == source.tell()
    assert await reader.read() == b"foo"
    assert reader.tell() == 3 == source.tell()


async def test_buffered_seekable_read_async_byte_stream() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(AsyncBytesReader(source))
    assert reader.tell() == 0
    assert source.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3
    assert source.tell() == 3


async def test_read_async_iterator() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(_AsyncIteratorWrapper(source))
    assert not reader.seekable()
    assert source.tell() == 0
    assert await reader.read() == b"foo"
    assert source.tell() == 3

    source = Mock(wraps=BytesIO(b"foo,bar,baz\n"))
    reader = AsyncBytesReader(_AsyncIteratorWrapper(source, chunk_size=6))
    assert source.tell() == 0
    assert await reader.read(4) == b"foo,"
    assert source.tell() == 6
    assert await reader.read(4) == b"bar,"
    assert source.tell() == 12

    assert source.read.call_count == 2
    assert await reader.read(4) == b"baz\n"
    # sufficient bytes have been read from source, assert we don't call read again
    assert source.read.call_count == 2
    assert source.tell() == 12


async def test_seek_unseekable_raises_notimplemented() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(_AsyncIteratorWrapper(source))
    assert not reader.seekable()

    with pytest.raises(NotImplementedError):
        reader.tell()

    with pytest.raises(NotImplementedError):
        await reader.seek(0)


async def test_buffered_seekable_read_async_iterator() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(_AsyncIteratorWrapper(source))
    assert reader.tell() == 0
    assert source.tell() == 0
    assert await reader.read() == b"foo"
    assert reader.tell() == 3
    assert source.tell() == 3

    source = BytesIO(b"foo,bar,baz\n")
    reader = AsyncSeekableBytesReader(_AsyncIteratorWrapper(source, chunk_size=6))
    assert source.tell() == 0
    assert reader.tell() == 0
    assert await reader.read(4) == b"foo,"
    assert source.tell() == 6
    assert reader.tell() == 4
    assert await reader.read(4) == b"bar,"
    assert source.tell() == 12
    assert reader.tell() == 8
    assert await reader.read(4) == b"baz\n"
    assert source.tell() == 12
    assert reader.tell() == 12


async def test_close_closeable_source() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(source)

    assert not reader.closed
    assert not source.closed

    await reader.close()

    assert reader.closed
    assert source.closed

    with pytest.raises(ValueError):
        await reader.read()


async def test_close_async_closeable_source() -> None:
    source = AsyncBytesReader(BytesIO(b"foo"))
    reader = AsyncBytesReader(source)

    assert not reader.closed
    assert not source.closed

    await reader.close()

    assert reader.closed
    assert source.closed

    with pytest.raises(ValueError):
        await reader.read()


async def test_close_non_closeable_source() -> None:
    source = _AsyncIteratorWrapper(BytesIO(b"foo"))
    reader = AsyncBytesReader(source)

    assert not reader.closed
    await reader.close()
    assert reader.closed

    with pytest.raises(ValueError):
        await reader.read()


async def test_seekable_close_closeable_source() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(source)

    assert not reader.closed
    assert not source.closed
    assert reader.tell() == 0

    await reader.close()

    assert reader.closed
    assert source.closed

    with pytest.raises(ValueError):
        await reader.read()

    with pytest.raises(ValueError):
        reader.tell()


async def test_buffered_seekable_close_async_closeable_source() -> None:
    source = AsyncBytesReader(BytesIO(b"foo"))
    reader = AsyncSeekableBytesReader(source)

    assert not reader.closed
    assert not source.closed
    assert reader.tell() == 0

    await reader.close()

    assert reader.closed
    assert source.closed

    with pytest.raises(ValueError):
        await reader.read()

    with pytest.raises(ValueError):
        reader.tell()


async def test_seekable_close_non_closeable_source() -> None:
    source = _AsyncIteratorWrapper(BytesIO(b"foo"))
    reader = AsyncSeekableBytesReader(source)

    assert not reader.closed
    assert reader.tell() == 0
    await reader.close()
    assert reader.closed

    with pytest.raises(ValueError):
        await reader.read()

    with pytest.raises(ValueError):
        reader.tell()


async def test_seek() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(source)

    assert source.tell() == 0
    assert reader.tell() == 0

    assert await reader.seek(2, 0) == 2

    assert source.tell() == 2
    assert reader.tell() == 2

    assert await reader.seek(1, 1) == 3

    assert source.tell() == 3
    assert reader.tell() == 3

    assert await reader.seek(0, 0) == 0

    assert source.tell() == 0
    assert reader.tell() == 0

    source = BytesIO(b"foo")
    reader = AsyncBytesReader(source)

    assert await reader.seek(-3, 2) == 0

    assert source.tell() == 0
    assert reader.tell() == 0


async def test_buffered_seek() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(source)

    assert source.tell() == 0
    assert reader.tell() == 0

    assert await reader.seek(2, 0) == 2

    assert source.tell() == 2
    assert reader.tell() == 2

    assert await reader.seek(1, 1) == 3

    assert source.tell() == 3
    assert reader.tell() == 3

    assert await reader.seek(0, 0) == 0

    assert source.tell() == 3
    assert reader.tell() == 0

    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(source)

    assert await reader.seek(-3, 2) == 0

    assert source.tell() == 3
    assert reader.tell() == 0


async def test_read_as_iterator() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(source)

    result = b""
    async for chunk in reader:
        result += chunk

    assert result == b"foo"


async def test_buffered_seekable_read_as_iterator() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(source)

    assert reader.tell() == 0

    result = b""
    async for chunk in reader:
        result += chunk

    assert reader.tell() == 3
    assert result == b"foo"


async def test_iter_chunks() -> None:
    source = BytesIO(b"foo")
    reader = AsyncBytesReader(source)

    result = b""
    async for chunk in reader.iter_chunks(chunk_size=1):
        assert len(chunk) == 1
        result += chunk

    assert result == b"foo"


async def test_buffered_seekable_iter_chunks() -> None:
    source = BytesIO(b"foo")
    reader = AsyncSeekableBytesReader(source)

    assert reader.tell() == 0

    result = b""
    async for chunk in reader.iter_chunks(chunk_size=1):
        assert len(chunk) == 1
        result += chunk

    assert reader.tell() == 3
    assert result == b"foo"


async def test_provider_requires_positive_max_chunks() -> None:
    with pytest.raises(ValueError):
        AsyncBytesProvider(max_buffered_chunks=-1)


async def drain_provider(provider: AsyncBytesProvider, dest: list[bytes]) -> None:
    async for chunk in provider:
        dest.append(chunk)


async def test_provider_reads_initial_data() -> None:
    provider = AsyncBytesProvider(intial_data=b"foo")
    result: list[bytes] = []

    # Start the read task in the background.
    read_task = asyncio.create_task(drain_provider(provider, result))

    # Wait for the buffer to drain. At that point all the data should
    # be read, but the read task won't actually be complete yet
    # because it's still waiting on future data.
    await provider.flush()
    assert result == [b"foo"]
    assert not read_task.done()

    # Now actually close the provider, which will let the read task
    # complete.
    await provider.close()
    await read_task

    # The result should not have changed
    assert result == [b"foo"]


async def test_provider_reads_written_data() -> None:
    provider = AsyncBytesProvider()
    result: list[bytes] = []

    # Start the read task in the background.
    read_task = asyncio.create_task(drain_provider(provider, result))
    await provider.write(b"foo")
    await provider.write(b"bar")

    # Wait for the buffer to drain. At that point all the data should
    # be read, but the read task won't actually be complete yet
    # because it's still waiting on future data.
    await provider.flush()
    assert result == [b"foo", b"bar"]
    assert not read_task.done()

    # Now actually close the provider, which will let the read task
    # complete.
    await provider.close()
    await read_task

    # The result should not have changed
    assert result == [b"foo", b"bar"]


async def test_close_stops_writes() -> None:
    provider = AsyncBytesProvider()
    await provider.close()
    with pytest.raises(SmithyError):
        await provider.write(b"foo")


async def test_close_without_flush_deletes_buffered_data() -> None:
    provider = AsyncBytesProvider(b"foo")
    await provider.close(flush=False)
    result: list[bytes] = []
    await drain_provider(provider, result)
    assert result == []

    # We weren't able to read data, which is what we want. But here we dig into
    # the internals to be sure that the buffer is clear and no data is haning
    # around.
    assert len(provider._data) == 0  # type: ignore


async def test_only_max_chunks_buffered() -> None:
    # Initialize the provider with a max buffer of one and immediately have it
    # filled with an initial chunk.
    provider = AsyncBytesProvider(b"foo", max_buffered_chunks=1)

    # Schedule a write task. Using create_task immediately enqueues it, though it
    # won't start executing until its turn in the loop.
    write_task = asyncio.create_task(provider.write(b"bar"))

    # Suspend the current coroutine so the write task can take over. It shouldn't
    # complete because it should be waiting on the buffer to drain. One tenth of
    # a second is way more than enough time for it to complete under normal
    # circumstances.
    await asyncio.sleep(0.1)
    assert not write_task.done()

    # Now begin the read task in the background. Since it's draining the buffer, the
    # write task will become unblocked.
    result: list[bytes] = []
    read_task = asyncio.create_task(drain_provider(provider, result))

    # The read task won't be done until we close the provider, but the write task
    # should be able to complete now.
    await write_task

    # The write task and read task don't necessarily complete at the same time,
    # so we wait until the buffer is empty here.
    await provider.flush()
    assert result == [b"foo", b"bar"]

    # Now we can close the provider and wait for the read task to end.
    await provider.close()
    await read_task


async def test_close_stops_queued_writes() -> None:
    # Initialize the provider with a max buffer of one and immediately have it
    # filled with an initial chunk.
    provider = AsyncBytesProvider(b"foo", max_buffered_chunks=1)

    # Schedule a write task. Using create_task immediately enqueues it, though it
    # can't complete until the buffer is free.
    write_task = asyncio.create_task(provider.write(b"bar"))

    # Now close the provider. The write task will raise an error.
    await provider.close(flush=False)

    with pytest.raises(SmithyError):
        await write_task


async def test_close_with_flush() -> None:
    # Initialize the provider with a max buffer of one and immediately have it
    # filled with an initial chunk.
    provider = AsyncBytesProvider(b"foo", max_buffered_chunks=1)

    # Schedule a write task. Using create_task immediately enqueues it, though it
    # can't complete until the buffer is free.
    write_task = asyncio.create_task(provider.write(b"bar"))

    # Now flush the provider and close it. The read task will be able to read the
    # alredy buffered data, but the write task will fail.
    close_task = asyncio.create_task(provider.close(flush=True))

    # There is a timing issue to when a write will fail. If they're in the queue
    # before the close task, they may still make it through. Here the current
    # coroutine is suspended so that both the write task and close task have a
    # chance to check their conditions and set necessary state.
    await asyncio.sleep(0.1)

    # Now we can start the read task. We can immediately await it because the close
    # task will complete in the background, which will then stop the iteration.
    result: list[bytes] = []
    await drain_provider(provider, result)

    # Ensure that the close task is complete.
    await close_task

    # The write will have been blocked by the close task, so the read task will
    # only see the initial data. The write task will raise an exception as the
    # provider closed before it could write its data.
    assert result == [b"foo"]
    with pytest.raises(SmithyError):
        await write_task


async def test_aexit_flushes() -> None:
    # Initialize a provider, keeping track of it in the top scope just to make
    # sure it doesn't get GC'd
    provider = AsyncBytesProvider()

    # Use the provider in a context manager. When this exits, it should flush
    # and close the provider.
    async with provider:
        # Write some data to the provider.
        await provider.write(b"foo")

        # Start the task to read data from the provider and exit. Explictly do
        # not await it here because the exit function should pass priority while
        # it waits for the queue to drain.
        result: list[bytes] = []
        drain_task = asyncio.create_task(drain_provider(provider, result))

    # The queue should have been read by this point.
    assert result == [b"foo"]

    # The draining task should be able to complete without errors. When next it
    # tries to get a chunk, the provider's iterator will exit.
    await drain_task


class _AwaitableReader:
    """A reader whose plain read() returns an awaitable, like an AwaitableBytesReader."""

    def __init__(self, data: bytes) -> None:
        self._data = BytesIO(data)

    def read(self, size: int = -1) -> Any:
        async def read() -> bytes:
            return self._data.read(size)

        return read()


async def test_read_awaitable_bytes_reader() -> None:
    reader = AsyncBytesReader(_AwaitableReader(b"foo"))

    assert await reader.read(2) == b"fo"
    assert await reader.read() == b"o"


async def test_buffered_seekable_read_awaitable_bytes_reader() -> None:
    reader = AsyncSeekableBytesReader(_AwaitableReader(b"foo"))

    assert await reader.read() == b"foo"
    await reader.seek(0)
    assert await reader.read() == b"foo"


async def _small_chunks(count: int, size: int) -> AsyncIterator[bytes]:
    for i in range(count):
        yield bytes([i % 256]) * size


async def test_read_many_small_items_from_iterator() -> None:
    expected = b"".join([bytes([i % 256]) * 16 for i in range(10_000)])
    reader = AsyncBytesReader(_small_chunks(10_000, 16))

    assert await reader.read(128 * 1024) == expected[: 128 * 1024]
    assert await reader.read() == expected[128 * 1024 :]


async def _large_items(data: bytes, size: int) -> AsyncIterator[bytes]:
    for i in range(0, len(data), size):
        yield data[i : i + size]


async def test_reads_of_any_size_return_the_items_in_order() -> None:
    expected = bytes(range(256)) * 1000
    reader = AsyncBytesReader(_large_items(expected, 100_000))

    chunks: list[bytes] = []
    for size in [1, 1000, 70_000, 3, 150_000, 99_996, 0, 10]:
        chunks.append(chunk := await reader.read(size))
        assert type(chunk) is bytes
        assert len(chunk) == min(size, len(expected) - sum(map(len, chunks[:-1])))
    chunks.append(await reader.read())

    assert b"".join(chunks) == expected
    assert await reader.read() == b""


@pytest.mark.parametrize("source", ["reader", "iterable"])
async def test_iterates_in_64_kib_chunks(source: str) -> None:
    data = b"x" * (300 * 1024)
    reader = AsyncBytesReader(
        BytesIO(data) if source == "reader" else _large_items(data, 1_000_000)
    )

    chunks = [chunk async for chunk in reader]

    assert [len(chunk) for chunk in chunks] == [64 * 1024] * 4 + [44 * 1024]
