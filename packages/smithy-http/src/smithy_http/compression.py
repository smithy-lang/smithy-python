# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Modeled HTTP request compression, applied before signing."""

import gzip
import zlib
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any

from smithy_core.interfaces import (
    AnyStreamingBlob,
    BytesReader,
    TypedProperties,
    is_bytes_reader,
)
from smithy_core.schemas import APIOperation
from smithy_core.shapes import ShapeType
from smithy_core.traits import RequestCompressionTrait, RequiresLengthTrait
from smithy_core.types import PropertyKey
from smithy_core.utils import read_streaming_blob

from . import Field
from .interfaces import Fields

__all__ = ["REQUEST_COMPRESSION_ENCODING", "RequestCompression"]

REQUEST_COMPRESSION_ENCODING = PropertyKey(
    key="request_compression_encoding", value_type=str
)
"""The encoding the request body was compressed with, set only when it was compressed."""

# zlib's balanced default, used for both buffered and streamed bodies.
_COMPRESS_LEVEL = 6


@dataclass(frozen=True, kw_only=True)
class RequestCompression:
    """Compression policy resolved once for a modeled operation."""

    encoding: str | None = None
    minimum_size: int = 10240
    compress_async_stream: Callable[[AnyStreamingBlob], AnyStreamingBlob] | None = None
    """Wraps an async stream in a lazy gzip reader.

    Async clients supply this, since only async code may handle async streams.
    Without it, async streams are sent uncompressed.
    """
    context: TypedProperties | None = field(default=None, repr=False, compare=False)
    """The call context, where the encoding is recorded when the body is compressed."""

    @classmethod
    def from_operation(
        cls,
        operation: APIOperation[Any, Any],
        context: TypedProperties,
        *,
        compress_async_stream: Callable[[AnyStreamingBlob], AnyStreamingBlob]
        | None = None,
    ) -> "RequestCompression":
        """Resolve the compression policy for an operation from client config.

        Args:
            operation: The operation being called.
            context: The call context, whose `config` holds the settings.
            compress_async_stream: Wraps async streams in a gzip reader.

        Raises:
            ValueError: If a compression setting is invalid.
        """
        config = context.get("config")
        disabled = getattr(config, "disable_request_compression", False)
        minimum_size = getattr(config, "request_min_compression_size_bytes", 10240)
        if not isinstance(disabled, bool):
            raise ValueError("disable_request_compression must be a boolean")
        if (
            not isinstance(minimum_size, int)
            or isinstance(minimum_size, bool)
            or not 0 <= minimum_size <= 10485760
        ):
            raise ValueError(
                "request_min_compression_size_bytes must be an integer between 0 and 10485760"
            )
        trait = operation.schema.get_trait(RequestCompressionTrait)
        encodings = trait.encodings if trait is not None else []
        supported = any(encoding.lower() == "gzip" for encoding in encodings)
        if disabled or not supported:
            return cls()
        stream = operation.input_stream_member
        unsafe_stream = stream is not None and (
            RequiresLengthTrait in stream
            or (
                stream.member_target is not None
                and stream.member_target.shape_type == ShapeType.UNION
            )
        )
        if unsafe_stream:
            return cls()
        return cls(
            encoding="gzip",
            minimum_size=minimum_size,
            compress_async_stream=compress_async_stream,
            context=context,
        )

    def compress(
        self, body: AnyStreamingBlob, fields: Fields, *, streaming: bool = False
    ) -> AnyStreamingBlob:
        """Compress buffered content or wrap a stream without reading it eagerly.

        Sync streams stay sync and async streams stay async, so the result can be
        sent by the same kind of transport as the original body.
        """
        if isinstance(body, bytes | bytearray):
            # Request bodies are streams, so bytes are never returned as-is.
            body = BytesIO(body)
        if self.encoding is None:
            return body
        result: AnyStreamingBlob
        if streaming:
            if is_bytes_reader(body):
                result = _SyncGzipReader(body)
            elif self.compress_async_stream is not None:
                result = self.compress_async_stream(body)
            else:
                return body
            if "content-length" in fields:
                del fields["content-length"]
        else:
            payload = read_streaming_blob(body)
            if len(payload) < self.minimum_size:
                return BytesIO(payload)
            compressed = gzip.compress(payload, compresslevel=_COMPRESS_LEVEL, mtime=0)
            result = BytesIO(compressed)
            fields.set_field(
                Field(name="content-length", values=[str(len(compressed))])
            )
        previous = fields["content-encoding"] if "content-encoding" in fields else None
        existing_encoding = previous.as_string() if previous is not None else ""
        encoding = f"{existing_encoding}, gzip" if existing_encoding else "gzip"
        fields.set_field(Field(name="content-encoding", values=[encoding]))
        if self.context is not None:
            self.context[REQUEST_COMPRESSION_ENCODING] = self.encoding
        return result


class _SyncGzipReader:
    """Gzip a sync stream lazily, recompressing from the start to seek."""

    def __init__(self, source: BytesReader) -> None:
        self._source = source
        self._origin: int | None = None
        self._seekable = bool(
            getattr(source, "seekable", lambda: False)()
        ) and callable(getattr(source, "tell", None))
        if self._seekable:
            self._origin = source.tell()  # type: ignore[attr-defined]
        self._position = 0
        self._closed = False
        self._restart()

    def __iter__(self) -> Iterator[bytes]:
        while chunk := self.read(65536):
            yield chunk

    @property
    def closed(self) -> bool:
        return self._closed

    def read(self, size: int = -1, /) -> bytes:
        if self._closed:
            raise ValueError("I/O operation on closed file.")
        self._fill(size)
        if size < 0:
            size = len(self._buffer)
        result = bytes(self._buffer[:size])
        del self._buffer[:size]
        self._position += len(result)
        return result

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return self._seekable

    def tell(self) -> int:
        if not self._seekable:
            raise NotImplementedError
        return self._position

    def seek(self, offset: int, whence: int = 0, /) -> int:
        """Seek compressed bytes by rewinding and recompressing in bounded chunks."""
        if not self._seekable or self._origin is None:
            raise NotImplementedError
        if self._closed:
            raise ValueError("I/O operation on closed file.")
        if whence == 0:
            target = offset
        elif whence == 1:
            target = self._position + offset
        elif whence == 2:
            while self.read(65536):
                pass
            target = self._position + offset
        else:
            raise ValueError(f"Invalid whence: {whence}")
        if target < 0:
            raise ValueError("Negative seek position")
        if target == self._position and whence != 0:
            return self._position
        self._source.seek(self._origin)  # type: ignore[attr-defined]
        self._restart()
        self._position = 0
        while self._position < target:
            if not self.read(min(65536, target - self._position)):
                break
        return self._position

    def close(self) -> None:
        self._closed = True
        if (close := getattr(self._source, "close", None)) is not None:
            close()

    def _restart(self) -> None:
        self._compressor = zlib.compressobj(_COMPRESS_LEVEL, wbits=31)
        self._buffer = bytearray()
        self._done = False

    def _fill(self, size: int) -> None:
        while not self._done and (size < 0 or len(self._buffer) < size):
            chunk = self._source.read(65536)
            if chunk:
                self._buffer += self._compressor.compress(chunk)
            else:
                self._buffer += self._compressor.flush()
                self._done = True
