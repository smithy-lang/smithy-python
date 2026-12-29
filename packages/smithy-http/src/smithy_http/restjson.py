#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import json
from typing import NamedTuple

from smithy_core.documents import DocumentValue
from smithy_core.utils import expect_type, read_streaming_blob

from .interfaces import Fields, HTTPResponse

__all__ = ["RestJsonErrorInfo", "parse_rest_json_error_info"]


class RestJsonErrorInfo(NamedTuple):
    """Generic error information from a RestJson protocol error."""

    code: str
    """The error code."""

    message: str
    """The generic error message.

    A modeled error may have the error bound somewhere else. This is based off of
    checking the most common locations and is intended for use with excpetions that
    either didn't model the message or which are unknown.
    """

    json_body: dict[str, DocumentValue] | None = None
    """The HTTP response body parsed as JSON."""


def parse_rest_json_error_info(
    http_response: HTTPResponse, check_body: bool = True
) -> RestJsonErrorInfo:
    """Parses generic RestJson error info from an HTTP response.

    Args:
        http_response: The HTTP response to parse.
        check_body: Whether to check the body for the code / message.

    Returns:
        The parsed error information.
    """
    body = read_streaming_blob(http_response.body) if check_body else None
    return _parse_rest_json_error_info(http_response.fields, body)


_REST_JSON_CODE_HEADER = "x-amzn-errortype"

_REST_JSON_CODE_KEYS = {"__type", "code"}

_REST_JSON_MESSAGE_KEYS = {"message", "errormessage", "error_message"}


def _parse_rest_json_error_info(
    fields: Fields, body: bytes | None
) -> RestJsonErrorInfo:
    """Parse error info from response fields and, if given, the response body."""
    code: str | None = None
    message: str | None = None
    json_body: dict[str, DocumentValue] | None = None

    for field in fields:
        if field.name.lower() == _REST_JSON_CODE_HEADER:
            code = field.values[0]
            break

    if body:
        try:
            json_body = json.loads(body)
        except json.JSONDecodeError:
            # In some cases the body might end up being HTML depending on the
            # configuration of the server. In those cases we can simply ignore
            # the body because we can't find the information we need there.
            pass

    if json_body:
        for key, value in json_body.items():
            key_lower = key.lower()
            if not code and key_lower in _REST_JSON_CODE_KEYS:
                code = expect_type(str, value)
            if not message and key_lower in _REST_JSON_MESSAGE_KEYS:
                message = expect_type(str, value)

    # Normalize the error code. Some services may try to send a fully-qualified shape
    # ID or a URI, but we don't want to include those.
    if code:
        if "#" in code:
            code = code.split("#")[1]
        code = code.split(":")[0]

    return RestJsonErrorInfo(code or "Unknown", message or "Unknown", json_body)
