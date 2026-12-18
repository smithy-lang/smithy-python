# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import gzip
from collections.abc import AsyncIterator
from dataclasses import replace
from io import BytesIO
from types import SimpleNamespace
from typing import Any, cast

import pytest
from smithy_core.aio.types import AsyncBytesReader
from smithy_core.aio.utils import close_async
from smithy_core.schemas import APIOperation, Schema
from smithy_core.shapes import ShapeID, ShapeType
from smithy_core.traits import (
    DynamicTrait,
    RequestCompressionTrait,
    RequiresLengthTrait,
    Trait,
)
from smithy_core.types import TypedProperties
from smithy_http import Field, Fields
from smithy_http.aio.compression import (
    _gzip_stream,  # pyright: ignore[reportPrivateUsage]
)
from smithy_http.compression import REQUEST_COMPRESSION_ENCODING, RequestCompression


def make_policy(
    *,
    encodings: list[str] | None = None,
    modeled: bool = True,
    disabled: bool = False,
    threshold: int = 10240,
    stream: Schema | None = None,
) -> RequestCompression:
    traits: list[Trait | DynamicTrait] = (
        [RequestCompressionTrait({"encodings": encodings or ["gzip"]})]
        if modeled
        else []
    )
    operation = SimpleNamespace(
        schema=Schema(
            id=ShapeID("example#Compress"),
            shape_type=ShapeType.OPERATION,
            traits=traits,
        ),
        input_schema=Schema.collection(id=ShapeID("example#Input")),
        input_stream_member=stream,
    )
    context = TypedProperties(
        {
            "config": SimpleNamespace(
                disable_request_compression=disabled,
                request_min_compression_size_bytes=threshold,
            )
        }
    )
    return RequestCompression.from_operation(
        cast(APIOperation[Any, Any], operation),
        context,
        compress_async_stream=_gzip_stream,
    )


@pytest.mark.parametrize(
    "payload", [b"", b"hello", bytearray(b"hello"), BytesIO(b"hello")]
)
async def test_zero_threshold_gzip_round_trip(
    payload: bytes | bytearray | BytesIO,
) -> None:
    expected = payload.getvalue() if isinstance(payload, BytesIO) else payload
    fields = Fields([Field(name="Content-Length", values=["999"])])
    result = make_policy(threshold=0).compress(payload, fields)
    wire = await AsyncBytesReader(result).read()
    assert gzip.decompress(wire) == expected
    assert fields["Content-Encoding"].as_string() == "gzip"
    assert int(fields["Content-Length"].as_string()) == len(wire)


@pytest.mark.parametrize(
    "size, compressed", [(10239, False), (10240, True), (10241, True)]
)
async def test_automatic_compression_threshold(size: int, compressed: bool) -> None:
    payload = b"x" * size
    fields = Fields()
    result = make_policy().compress(payload, fields)
    wire = await AsyncBytesReader(result).read()
    if compressed:
        assert gzip.decompress(wire) == payload
        assert fields["Content-Encoding"].as_string() == "gzip"
    else:
        assert wire == payload
        assert "Content-Encoding" not in fields


@pytest.mark.parametrize(
    "kwargs", [{"modeled": False}, {"disabled": True}, {"encodings": ["unknown"]}]
)
@pytest.mark.parametrize("threshold", [0, 10240])
async def test_automatic_compression_skips_ineligible_request(
    kwargs: dict[str, Any],
    threshold: int,
) -> None:
    payload = b"x" * 11000
    fields = Fields()
    result = make_policy(threshold=threshold, **kwargs).compress(payload, fields)
    assert await AsyncBytesReader(result).read() == payload
    assert "Content-Encoding" not in fields


async def test_gzip_appends_existing_content_encoding() -> None:
    fields = Fields([Field(name="Content-Encoding", values=["identity"])])
    wire = await AsyncBytesReader(
        make_policy(threshold=0).compress(b"hello", fields)
    ).read()
    assert gzip.decompress(wire) == b"hello"
    assert "identity" in fields["Content-Encoding"].as_string()
    assert "gzip" in fields["Content-Encoding"].as_string()


async def test_streaming_gzip_is_lazy_and_lossless() -> None:
    reads: list[bytes] = []

    async def source() -> AsyncIterator[bytes]:
        for part in (b"first", b"", b"second" * 20000):
            reads.append(part)
            yield part

    fields = Fields([Field(name="Content-Length", values=["123"])])
    result = make_policy().compress(source(), fields, streaming=True)
    assert reads == []
    assert "Content-Length" not in fields
    wire = await AsyncBytesReader(result).read()
    assert gzip.decompress(wire) == b"first" + b"second" * 20000
    assert len(reads) == 3


async def test_closing_compressed_stream_closes_underlying_source() -> None:
    source = BytesIO(b"hello")
    result = make_policy().compress(source, Fields(), streaming=True)
    await close_async(result)
    assert source.closed


async def test_closing_partially_read_compressed_async_generator_closes_source() -> (
    None
):
    closed = False

    async def source() -> AsyncIterator[bytes]:
        nonlocal closed
        try:
            yield b"x" * 65536
            yield b"second chunk"
        finally:
            closed = True

    stream = source()
    result = AsyncBytesReader(make_policy().compress(stream, Fields(), streaming=True))
    assert await result.read(1)
    assert not closed
    await close_async(result)
    assert closed
    with pytest.raises(StopAsyncIteration):
        await anext(stream)


@pytest.mark.parametrize("kind", ["requires_length", "eventstream"])
async def test_incompatible_streams_are_skipped(kind: str) -> None:
    target = Schema(
        id=ShapeID("example#Stream"),
        shape_type=ShapeType.BLOB if kind == "requires_length" else ShapeType.UNION,
        traits=[RequiresLengthTrait()] if kind == "requires_length" else [],
    )
    stream = Schema.member(ShapeID("example#Input$payload"), target, 0)
    fields = Fields()
    body = b"wire-stream"
    assert (
        await AsyncBytesReader(
            make_policy(stream=stream).compress(body, fields, streaming=True)
        ).read()
        == body
    )
    assert "Content-Encoding" not in fields


@pytest.mark.parametrize("encoding", [None, "gzip"])
def test_compress_never_returns_raw_bytes(encoding: str | None) -> None:
    # Signers and transports iterate request bodies, so bytes must become a stream.
    body = RequestCompression(encoding=encoding, minimum_size=1024).compress(
        b"small", Fields()
    )
    assert isinstance(body, BytesIO)
    assert body.read() == b"small"


def test_records_encoding_when_compressed() -> None:
    context = TypedProperties()
    policy = replace(make_policy(threshold=0), context=context)
    policy.compress(b"hello", Fields())
    assert context[REQUEST_COMPRESSION_ENCODING] == "gzip"


def test_records_encoding_when_stream_is_compressed() -> None:
    context = TypedProperties()
    policy = replace(make_policy(), context=context)
    policy.compress(BytesIO(b"hello"), Fields(), streaming=True)
    assert context[REQUEST_COMPRESSION_ENCODING] == "gzip"


def test_from_operation_records_in_the_call_context() -> None:
    policy = make_policy(threshold=0)
    policy.compress(b"hello", Fields())
    assert policy.context is not None
    assert policy.context[REQUEST_COMPRESSION_ENCODING] == "gzip"


@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({"threshold": 10}, id="below-threshold"),
        pytest.param({"disabled": True}, id="disabled"),
        pytest.param({"modeled": False}, id="not-modeled"),
    ],
)
def test_does_not_record_encoding_when_not_compressed(kwargs: dict[str, Any]) -> None:
    context = TypedProperties()
    policy = replace(make_policy(**kwargs), context=context)
    policy.compress(b"hello", Fields())
    assert REQUEST_COMPRESSION_ENCODING not in context
