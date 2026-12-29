#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Protocol

from smithy_core.aio.interfaces import AsyncClientTransport
from smithy_core.interfaces import TypedProperties

from ...interfaces import (
    HTTPClientConfiguration,
    HTTPErrorIdentifier,
    HTTPRequest,
    HTTPRequestConfiguration,
    HTTPResponse,
)

__all__ = [
    "AsyncHTTPClient",
    "HTTPErrorIdentifier",
    "HTTPRequest",
    "HTTPResponse",
]


class AsyncHTTPClient(AsyncClientTransport[HTTPRequest, HTTPResponse], Protocol):
    """An asynchronous HTTP client interface.

    Header field names and values are not validated before reaching this
    layer. Implementations of `AsyncHTTPClient` are responsible for
    validating and handling those invalid and dangerous characters (such
    as CR, LF, or NUL) as defined in [RFC 9110, Section
    5.5](https://www.rfc-editor.org/rfc/rfc9110#section-5.5).
    """

    def __init__(self, *, client_config: HTTPClientConfiguration | None) -> None:
        """
        Args:
            client_config: Configuration that applies to all requests made with this
                client.
        """
        ...

    async def send(
        self,
        request: HTTPRequest,
        *,
        context: TypedProperties | None = None,
        request_config: HTTPRequestConfiguration | None = None,
    ) -> HTTPResponse:
        """Send HTTP request over the wire and return the response.

        Args:
            request: The request including destination URI, fields, payload.
            context: The properties of the call the request belongs to, if it was
                sent by a client. Configuration passed as `request_config` takes
                precedence over the one found here under
                [`HTTP_REQUEST_CONFIG`][smithy_http.interfaces.HTTP_REQUEST_CONFIG].
            request_config: Configuration specific to this request.

        Raises:
            ClientTransportError: If the request can't be sent or the response
                can't be received, as the most specific subclass that fits. Reading the
                response body raises the same errors.
        """
        ...
