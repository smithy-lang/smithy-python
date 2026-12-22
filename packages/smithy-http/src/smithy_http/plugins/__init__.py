#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Any, Protocol

from smithy_core.interceptors import Interceptor

from smithy_http.interceptors.request_config import RequestConfigInterceptor
from smithy_http.interceptors.user_agent import UserAgentInterceptor

__all__ = ["smithy_request_plugin"]


class _InterceptorConfig(Protocol):
    interceptors: list[Interceptor[Any, Any, Any, Any]]


def smithy_request_plugin(config: _InterceptorConfig) -> None:
    """Add the interceptors every Smithy HTTP client applies to its requests."""
    config.interceptors.append(UserAgentInterceptor())
    config.interceptors.append(RequestConfigInterceptor())
