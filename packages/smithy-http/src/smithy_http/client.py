# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from typing import Any, TypeVar

from smithy_core.client import Client

from ._private.client import (
    install_smithy_request_plugin as _install_smithy_request_plugin,
)

__all__ = ["HttpClient"]

_C = TypeVar("_C")


class HttpClient(Client[_C]):
    """The base of generated sync Smithy HTTP clients.

    It adds the Smithy request plugin after the client's other plugins and before the
    caller's.
    """

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        _install_smithy_request_plugin(cls)
