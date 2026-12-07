#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from collections.abc import Callable
from typing import Any, ClassVar, Protocol

from ..interceptors.aws_request import AwsRequestInterceptor


class _AwsClientClass(Protocol):
    _sdk_id: ClassVar[str]
    _sdk_version: ClassVar[str]
    _client_plugins: ClassVar[tuple[Callable[[Any], None], ...]]


class AwsRequestPlugin:
    """Adds the AWS request interceptor for one AWS client class."""

    def __init__(self, client: type[_AwsClientClass]) -> None:
        self._client = client

    def __call__(self, config: Any) -> None:
        config.interceptors.append(
            AwsRequestInterceptor(
                ua_suffix=config.user_agent_extra,
                ua_app_id=config.sdk_ua_app_id,
                sdk_version=self._client._sdk_version,  # pyright: ignore[reportPrivateUsage]
                service_id=self._client._sdk_id,  # pyright: ignore[reportPrivateUsage]
            )
        )


def install_aws_request_plugin(client: type[_AwsClientClass]) -> None:
    """Run the AWS request plugin before the client's other plugins.

    A subclass of a client that already has the plugin gets one bound to itself
    instead of a second copy.
    """
    others = tuple(
        plugin
        for plugin in client._client_plugins  # pyright: ignore[reportPrivateUsage]
        if not isinstance(plugin, AwsRequestPlugin)
    )
    client._client_plugins = (AwsRequestPlugin(client), *others)  # pyright: ignore[reportPrivateUsage]
