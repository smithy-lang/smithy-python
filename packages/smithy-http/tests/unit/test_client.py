# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from types import SimpleNamespace
from typing import Any

import pytest
from smithy_http.aio.client import AsyncHttpClient
from smithy_http.client import HttpClient
from smithy_http.interceptors.request_config import RequestConfigInterceptor
from smithy_http.interceptors.user_agent import UserAgentInterceptor
from smithy_http.plugins import smithy_request_plugin


@pytest.fixture(params=[HttpClient, AsyncHttpClient], ids=["sync", "async"])
def base(request: pytest.FixtureRequest) -> type[Any]:
    return request.param


def test_base_client_adds_no_plugins_itself(base: type[Any]) -> None:
    assert base._client_plugins == ()


def test_http_client_runs_smithy_request_plugin_after_clients_own(
    base: type[Any],
) -> None:
    def client_plugin(config: Any) -> None:
        config.interceptors.append("client")

    class GeneratedClient(base):
        _client_plugins = (client_plugin,)

    config = SimpleNamespace(interceptors=[])
    for plugin in GeneratedClient._client_plugins:  # pyright: ignore[reportPrivateUsage]
        plugin(config)

    assert GeneratedClient._client_plugins == (  # pyright: ignore[reportPrivateUsage]
        client_plugin,
        smithy_request_plugin,
    )
    assert config.interceptors[0] == "client"
    assert type(config.interceptors[1]) is UserAgentInterceptor
    assert type(config.interceptors[2]) is RequestConfigInterceptor


def test_subclass_gets_one_smithy_request_plugin(base: type[Any]) -> None:
    class GeneratedClient(base):
        _client_plugins = (smithy_request_plugin,)

    class CustomerClient(GeneratedClient):
        pass

    assert CustomerClient._client_plugins == (  # pyright: ignore[reportPrivateUsage]
        smithy_request_plugin,
    )
