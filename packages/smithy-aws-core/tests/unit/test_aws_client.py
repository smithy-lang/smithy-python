#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from types import SimpleNamespace
from typing import Any

import pytest
from smithy_aws_core.aio.client import AsyncAwsClient
from smithy_aws_core.client import AwsClient
from smithy_aws_core.interceptors.aws_request import AwsRequestInterceptor
from smithy_http.interceptors.request_config import RequestConfigInterceptor
from smithy_http.interceptors.user_agent import UserAgentInterceptor
from smithy_http.plugins import smithy_request_plugin


def _config() -> Any:
    return SimpleNamespace(
        interceptors=[], user_agent_extra="suffix", sdk_ua_app_id="app-id"
    )


def _generated_client(base: type[Any]) -> type[Any]:
    # Mirrors what code generation writes for an AWS client.
    class GeneratedClient(base):
        _sdk_id = "Hello_World"
        _sdk_version = "1.2.3"

    return GeneratedClient


@pytest.fixture(params=[AwsClient, AsyncAwsClient], ids=["sync", "async"])
def base(request: pytest.FixtureRequest) -> type[Any]:
    return request.param


def test_base_client_adds_smithy_request_plugin(base: type[Any]) -> None:
    assert base._client_plugins == (smithy_request_plugin,)


def test_aws_request_plugin_runs_before_the_clients_own(base: type[Any]) -> None:
    client = _generated_client(base)
    config = _config()

    for plugin in client._client_plugins:
        plugin(config)

    assert [type(i) for i in config.interceptors] == [
        AwsRequestInterceptor,
        UserAgentInterceptor,
        RequestConfigInterceptor,
    ]


def test_aws_request_interceptor_reports_the_client_and_config(
    base: type[Any],
) -> None:
    config = _config()

    _generated_client(base)._client_plugins[0](config)

    interceptor = config.interceptors[0]
    assert interceptor._service_id == "Hello_World"
    assert interceptor._sdk_version == "1.2.3"
    assert interceptor._ua_suffix == "suffix"
    assert interceptor._ua_app_id == "app-id"


def test_subclass_of_a_client_gets_one_aws_request_plugin(base: type[Any]) -> None:
    class CustomerClient(_generated_client(base)):
        _sdk_version = "9.9.9"

    config = _config()
    for plugin in CustomerClient._client_plugins:
        plugin(config)

    assert len(CustomerClient._client_plugins) == 2
    assert [type(i) for i in config.interceptors] == [
        AwsRequestInterceptor,
        UserAgentInterceptor,
        RequestConfigInterceptor,
    ]
    assert config.interceptors[0]._sdk_version == "9.9.9"


def test_client_without_plugins_still_gets_the_aws_request_plugin(
    base: type[Any],
) -> None:
    class BareClient(base):
        _sdk_id = "Hello_World"
        _sdk_version = "1.2.3"

    config = _config()
    for plugin in BareClient._client_plugins:
        plugin(config)

    assert [type(i) for i in config.interceptors] == [
        AwsRequestInterceptor,
        UserAgentInterceptor,
        RequestConfigInterceptor,
    ]


def test_aws_request_plugin_runs_before_clients_own_and_smithy(
    base: type[Any],
) -> None:
    def client_plugin(config: Any) -> None:
        config.interceptors.append("client")

    class GeneratedClient(base):
        _client_plugins = (client_plugin,)
        _sdk_id = "Hello_World"
        _sdk_version = "1.2.3"

    config = _config()
    for plugin in GeneratedClient._client_plugins:  # pyright: ignore[reportPrivateUsage]
        plugin(config)

    assert type(config.interceptors[0]) is AwsRequestInterceptor
    assert config.interceptors[1] == "client"
    assert type(config.interceptors[2]) is UserAgentInterceptor
