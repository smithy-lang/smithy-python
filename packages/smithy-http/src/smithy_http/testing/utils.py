#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0

from smithy_core import URI

from smithy_http import HTTPRequest, tuples_to_fields

__all__ = ["create_test_request"]


def create_test_request(
    method: str = "GET",
    host: str = "test.aws.dev",
    path: str | None = None,
    headers: list[tuple[str, str]] | None = None,
    body: bytes = b"",
) -> HTTPRequest:
    """Create test HTTPRequest with defaults.

    Args:
        method: HTTP method (GET, POST, etc.)
        host: Host name (e.g., "test.aws.dev")
        path: Optional path (e.g., "/users")
        headers: Optional headers as list of (name, value) tuples
        body: Request body as bytes

    Returns:
        Configured HTTPRequest for testing
    """
    return HTTPRequest(
        destination=URI(host=host, path=path),
        method=method,
        fields=tuples_to_fields(headers or []),
        body=body,
    )
