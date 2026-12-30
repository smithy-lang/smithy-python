#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Any

from smithy_core.interceptors import InputContext, Interceptor

from smithy_http.interfaces import HTTP_REQUEST_CONFIG, HTTPRequest

__all__ = ["RequestConfigInterceptor"]


class RequestConfigInterceptor(Interceptor[Any, Any, HTTPRequest, None]):
    """Puts the config's `http_request_config` in the call context.

    The HTTP client reads it from the context under
    [`HTTP_REQUEST_CONFIG`][smithy_http.interfaces.HTTP_REQUEST_CONFIG]. The config is
    the call's own, so a plugin's change to it applies to that call only. A value
    already in the context, such as one an earlier interceptor set, is left as it is.
    """

    def read_before_execution(self, context: InputContext[Any]) -> None:
        if HTTP_REQUEST_CONFIG in context.properties:
            return
        config = getattr(context.properties.get("config"), "http_request_config", None)
        if config is not None:
            context.properties[HTTP_REQUEST_CONFIG] = config
