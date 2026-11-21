# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import logging
from collections.abc import Callable
from typing import Generic, TypeVar

from smithy_core.codecs import Codec
from smithy_core.deserializers import DeserializeableShape, ShapeDeserializer
from smithy_core.interfaces import BytesReader
from smithy_core.interfaces.eventstream import EventReceiver

from ._private.deserializers import EventDeserializer as _EventDeserializer
from .events import Event
from .exceptions import EventError

__all__ = ["AWSEventReceiver"]

__version__ = "0.9.0"

logger: logging.Logger = logging.getLogger(__name__)

_OE_co = TypeVar("_OE_co", bound=DeserializeableShape, covariant=True)


class AWSEventReceiver(EventReceiver[_OE_co], Generic[_OE_co]):
    """Receives events from an AWS event stream."""

    def __init__(
        self,
        payload_codec: Codec,
        source: BytesReader,
        deserializer: Callable[[ShapeDeserializer], _OE_co],
        is_client_mode: bool = True,
    ) -> None:
        self._payload_codec = payload_codec
        self._source = source
        self._is_client_mode = is_client_mode
        self._deserializer = deserializer
        self._closed = False

    def receive(self) -> _OE_co | None:
        if self._closed:
            return None

        try:
            event = Event.decode(self._source)
        except Exception as e:
            self.close()
            if not isinstance(e, EventError):
                raise OSError("Failed to read from stream.") from e
            raise

        if event is None:
            logger.debug("No event received from the source.")
            return None
        logger.debug("Received raw event: %s", event)

        deserializer = _EventDeserializer(
            event=event,
            payload_codec=self._payload_codec,
            is_client_mode=self._is_client_mode,
        )
        result = self._deserializer(deserializer)
        logger.debug("Successfully deserialized event: %s", result)
        value = getattr(result, "value", None)
        if isinstance(value, Exception):
            raise value
        return result

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if (close := getattr(self._source, "close", None)) is not None:
            close()

    @property
    def closed(self) -> bool:
        """Whether the receiver has been closed."""
        return self._closed
