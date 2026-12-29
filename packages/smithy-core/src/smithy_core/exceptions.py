#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass, field
from typing import Any, Literal

from .response import EMPTY_ERROR_RESPONSE_METADATA, ErrorResponseMetadata

__all__ = [
    "AsyncBodyError",
    "CallError",
    "ClientConnectionError",
    "ClientTimeoutError",
    "ClientTransportError",
    "DiscriminatorError",
    "EndpointResolutionError",
    "ExpectationNotMetError",
    "Fault",
    "MissingDependencyError",
    "ModeledError",
    "PaginationError",
    "ResourceLifecycleError",
    "RetryError",
    "SerializationError",
    "SmithyError",
    "SmithyIdentityError",
    "UnsupportedAuthSchemeError",
    "UnsupportedStreamError",
    "UnsupportedTransportError",
    "WaiterError",
    "WaiterFailureError",
    "WaiterTimeoutError",
]


class SmithyError(Exception):
    """Base exception type for all exceptions raised by smithy-python."""


type Fault = Literal["client", "server"] | None
"""Whether the client or server is at fault.

If None, then there was not enough information to determine fault.
"""


@dataclass(kw_only=True)
class CallError(SmithyError):
    """Base exception to be used in application-level errors.

    Implements
    [`interfaces.retries.ErrorRetryInfo`][smithy_core.interfaces.retries.ErrorRetryInfo].
    """

    fault: Fault = None
    """Whether the client or server is at fault.

    If None, then there was not enough information to determine fault.
    """

    message: str = field(default="", kw_only=False)
    """The message of the error."""

    is_retry_safe: bool | None = None
    """Whether the exception is safe to retry.

    A value of True does not mean a retry will occur, but rather that a retry is allowed
    to occur.

    A value of None indicates that there is not enough information available to
    determine if a retry is safe.
    """

    retry_after: float | None = None
    """The amount of time that should pass before a retry.

    Retry strategies MAY adjust this value, for example by clamping it to an
    upper bound.
    """

    is_throttling_error: bool = False
    """Whether the error is a throttling error."""

    is_timeout_error: bool = False
    """Whether the error represents a timeout condition."""

    response_metadata: ErrorResponseMetadata = field(
        default=EMPTY_ERROR_RESPONSE_METADATA, repr=False, compare=False
    )
    """Metadata about the response that produced this error, including its code.

    Members of the metadata are individually optional, and an
    `http_status_code` of `None` indicates that no response
    was received at all.

    This is always set, so it is safe to access without a null check.
    """

    def __post_init__(self) -> None:
        super().__init__(self.message)


@dataclass(kw_only=True)
class ModeledError(CallError):
    """Base exception to be used for modeled errors."""

    fault: Fault = "client"


@dataclass(kw_only=True)
class ClientTransportError(CallError):
    """Exception raised when the client transport fails to send a request or
    receive its response.

    Transports map the errors of the library they wrap to this type or one of its
    subclasses. Subclasses that are safe to retry say so; this type itself isn't
    retried, since the failure is unknown.
    """

    fault: Fault = "client"


@dataclass(kw_only=True)
class ClientConnectionError(ClientTransportError):
    """Exception raised when the client can't connect to the server, or the
    connection is closed or reset before the whole response is received."""

    is_retry_safe: bool | None = True


@dataclass(kw_only=True)
class ClientTimeoutError(ClientTransportError):
    """Exception raised when a client-side timeout occurs.

    This error indicates that the client transport layer encountered a timeout while
    attempting to communicate with the server. This typically occurs when network
    requests take longer than the configured timeout period.
    """

    is_timeout_error: bool = True
    is_retry_safe: bool | None = True


class SerializationError(SmithyError):
    """Base exception type for exceptions raised during serialization."""


class DiscriminatorError(SmithyError):
    """Exception indicating something went wrong when attempting to find the
    discriminator in a document."""


class RetryError(SmithyError):
    """Base exception type for all exceptions raised in retry strategies.

    Args:
        retry_after: An optional delay in seconds that could apply to the
            next attempt. Long-polling operations use this to back off before giving up
            on retries.
    """

    def __init__(self, message: str = "", *, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class ExpectationNotMetError(SmithyError):
    """Exception type for exceptions thrown by unmet assertions."""


class ResourceLifecycleError(SmithyError, RuntimeError):
    """A resource was used after it was closed."""


class SmithyIdentityError(SmithyError):
    """Base exception type for all exceptions raised in identity resolution."""


class MissingDependencyError(SmithyError):
    """Exception type raised when a feature that requires a missing optional dependency
    is called."""


class AsyncBodyError(SmithyError):
    """Exception indicating that a request with an async body type was created in a sync
    context."""


class UnsupportedStreamError(SmithyError):
    """Indicates that a serializer or deserializer's stream method was called, but data
    streams are not supported."""


class UnsupportedTransportError(SmithyError):
    """Indicates that an operation requires a transport capability that the configured
    transport does not declare support for (e.g. duplex event streaming)."""


class UnsupportedAuthSchemeError(SmithyError):
    """Indicates that an endpoint lists auth schemes that do not match the scheme the
    request is signed with."""


class EndpointResolutionError(SmithyError):
    """Exception type for all exceptions raised by endpoint resolution."""


class PaginationError(SmithyError):
    """A paginator could not request the next page.

    Raised when an async paginator is advanced before its previous advance
    finished, which neither ends pagination nor affects that advance.
    """


class WaiterError(SmithyError):
    """A waiter ended without reaching its success state."""

    attempts: int
    """The number of attempts made."""

    last_output: Any
    """The output the last attempt returned, or None."""

    last_error: Exception | None
    """The error the last attempt raised, or None."""

    def __init__(
        self,
        message: str,
        *,
        attempts: int,
        last_output: Any = None,
        last_error: Exception | None = None,
    ) -> None:
        super().__init__(message)
        self.attempts = attempts
        self.last_output = last_output
        self.last_error = last_error


class WaiterFailureError(WaiterError):
    """A waiter reached its failure state.

    A failure acceptor matched or an attempt raised an error no acceptor matched.
    That error is in `last_error`.
    """


class WaiterTimeoutError(WaiterError):
    """A waiter's time limit passed before it reached its success or failure state."""
