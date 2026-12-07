# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from collections.abc import Callable
from typing import Any, ClassVar, Protocol

from ..plugins import smithy_request_plugin


class _HttpClientClass(Protocol):
    _client_plugins: ClassVar[tuple[Callable[[Any], None], ...]]


def install_smithy_request_plugin(client: type[_HttpClientClass]) -> None:
    """Run the Smithy request plugin after the client's other plugins."""
    others = tuple(
        plugin
        for plugin in client._client_plugins  # pyright: ignore[reportPrivateUsage]
        if plugin is not smithy_request_plugin
    )
    client._client_plugins = (  # pyright: ignore[reportPrivateUsage]
        *others,
        smithy_request_plugin,
    )
