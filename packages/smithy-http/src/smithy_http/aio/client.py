# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from typing import Any, TypeVar

from smithy_core.aio.client import AsyncClient

from .._private.client import (
    install_smithy_request_plugin as _install_smithy_request_plugin,
)

__all__ = ["AsyncHttpClient"]

_C = TypeVar("_C")


class AsyncHttpClient(AsyncClient[_C]):
    """The base of generated async Smithy HTTP clients.

    It adds the Smithy request plugin after the client's other plugins and before the
    caller's.
    """

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        _install_smithy_request_plugin(cls)
