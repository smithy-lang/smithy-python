# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from typing import Any, Generic, Self, TypeVar

from .deserializers import DeserializeableShape
from .interfaces.eventstream import EventReceiver

__all__ = ["OutputEventStream"]

_O = TypeVar("_O", bound=DeserializeableShape)
_OE = TypeVar("_OE", bound=DeserializeableShape)


class OutputEventStream(Generic[_OE, _O]):
    """An event stream that streams messages from the service.

    To ensure that streams are closed upon exiting, this class may be used as a
    context manager.

    .. code-block:: python

        def main():
            client = ChatClient()
            input = ReceiveMessagesInput(chat_room="aws-python-sdk")

            with client.receive_messages(input=input) as stream:
                for event in stream.output_stream:
                    match event:
                        case MessageStreamMessage():
                            print(event.value)
                        case _:
                            return
    """

    output_stream: EventReceiver[_OE]
    """An event stream that receives events from the service."""

    output: _O
    """The initial response from the service.

    This may include context necessary to interpret output events. It will always be
    available before any events.
    """

    def __init__(self, output_stream: EventReceiver[_OE], output: _O) -> None:
        self.output_stream = output_stream
        self.output = output

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def close(self) -> None:
        """Closes the event stream."""
        self.output_stream.close()
