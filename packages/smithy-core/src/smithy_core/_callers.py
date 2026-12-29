#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""The per-call plugin that records a call's caller in its request properties."""

from collections.abc import Callable
from typing import Any

from .callers import CALLER, Caller
from .interceptors import InputContext, Interceptor

__all__ = ["caller_plugin"]


def caller_plugin(caller: Caller) -> Callable[[Any], None]:
    """Return a per-call plugin that records `caller` for the call.

    The plugin adds an interceptor to the call's config, so it only affects calls it's
    passed to.

    Args:
        caller: What made the call.
    """

    def plugin(config: Any) -> None:
        config.interceptors.append(_CallerInterceptor(caller))

    return plugin


class _CallerInterceptor(Interceptor[Any, Any, Any, Any]):
    def __init__(self, caller: Caller) -> None:
        self._caller = caller

    def read_before_execution(self, context: InputContext[Any]) -> None:
        context.properties[CALLER] = self._caller
