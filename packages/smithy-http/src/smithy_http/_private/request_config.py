# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from smithy_core.interfaces import TypedProperties

from ..interfaces import HTTP_REQUEST_CONFIG, HTTPRequestConfiguration


def resolve_request_config(
    request_config: HTTPRequestConfiguration | None,
    context: TypedProperties | None,
) -> HTTPRequestConfiguration:
    """Get the configuration that applies to a request.

    A configuration passed to `send` directly wins. Otherwise a request sent
    through a client uses the one in the call context under
    [`HTTP_REQUEST_CONFIG`][smithy_http.interfaces.HTTP_REQUEST_CONFIG], which a Smithy
    HTTP client sets from its config's `http_request_config`. With neither, the
    defaults apply.

    Args:
        request_config: The configuration passed to `send`, if any.
        context: The properties of the call the request belongs to, if any.
    """
    if request_config is not None:
        return request_config
    if context is not None:
        from_context = context.get(HTTP_REQUEST_CONFIG)
        if from_context is not None:
            return from_context
    return HTTPRequestConfiguration()
