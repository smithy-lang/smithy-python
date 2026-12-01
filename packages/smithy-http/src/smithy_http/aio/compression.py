# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Lazy gzip compression for async request streams."""

import zlib
from collections.abc import AsyncGenerator

from smithy_core.aio.interfaces import StreamingBlob
from smithy_core.aio.types import AsyncBytesReader

from ..compression import _COMPRESS_LEVEL  # pyright: ignore[reportPrivateUsage]

__all__: list[str] = []


def _gzip_stream(body: StreamingBlob) -> StreamingBlob:  # type: ignore[reportUnusedFunction]
    """Wrap an async stream so it reads as gzip."""
    return _GzipReader(body)


class _GzipReader(AsyncBytesReader):
    def __init__(self, body: StreamingBlob) -> None:
        self._source = AsyncBytesReader(body)
        self._origin: int | None = None
        self._position = 0
        self._compressed = _gzip_chunks(self._source)
        super().__init__(self._compressed)

    async def read(self, size: int = -1) -> bytes:
        await self._ensure_origin()
        result = await super().read(size)
        self._position += len(result)
        return result

    def seekable(self) -> bool:
        return self._source.seekable()

    def tell(self) -> int:
        if not self.seekable():
            raise NotImplementedError
        if self.closed:
            raise ValueError("I/O operation on closed file.")
        return self._position

    async def seek(self, offset: int, whence: int = 0) -> int:
        """Seek compressed bytes by rewinding and recompressing in bounded chunks.

        Positions beyond EOF are clamped to EOF, as with gzip.GzipFile.
        """
        if not self.seekable():
            raise NotImplementedError
        if self.closed:
            raise ValueError("I/O operation on closed file.")
        await self._ensure_origin()
        if self._origin is None:
            raise NotImplementedError("The source did not return its seek position")
        if whence == 0:
            target = offset
        elif whence == 1:
            target = self._position + offset
        elif whence == 2:
            while await self.read(65536):
                pass
            target = self._position + offset
        else:
            raise ValueError(f"Invalid whence: {whence}")
        if target < 0:
            raise ValueError("Negative seek position")
        # A failed read may advance the source without emitting compressed bytes.
        # Absolute seeks must restart it even when the logical position matches.
        if target == self._position and whence != 0:
            return self._position
        await self._compressed.aclose()
        await self._source.seek(self._origin)
        self._compressed = _gzip_chunks(self._source)
        super().__init__(self._compressed)
        self._position = 0
        while self._position < target:
            if not await self.read(min(65536, target - self._position)):
                break
        return self._position

    async def close(self) -> None:
        try:
            await super().close()
        finally:
            await self._source.close()

    async def _ensure_origin(self) -> None:
        if self._origin is None and self._source.seekable():
            self._origin = await self._source.seek(0, 1)


async def _gzip_chunks(reader: AsyncBytesReader) -> AsyncGenerator[bytes]:
    compressor = zlib.compressobj(_COMPRESS_LEVEL, wbits=31)
    async for chunk in reader.iter_chunks(65536):
        if encoded := compressor.compress(chunk):
            yield encoded
    if encoded := compressor.flush():
        yield encoded
