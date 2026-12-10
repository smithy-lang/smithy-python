#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false
import pytest
from smithy_http.interfaces import HTTPClientConfiguration
from smithy_http.urllib3 import Urllib3HTTPClient, Urllib3HTTPClientConfig


def test_urllib3_applies_the_base_connect_timeout() -> None:
    client = Urllib3HTTPClient(
        client_config=HTTPClientConfiguration(connect_timeout=3.1)
    )

    assert client._config == Urllib3HTTPClientConfig(connect_timeout=3.1)


def test_urllib3_keeps_its_default_for_an_unset_connect_timeout() -> None:
    client = Urllib3HTTPClient(client_config=HTTPClientConfiguration())

    assert client._config.connect_timeout == 60.0


def test_urllib3_uses_its_own_config_as_given() -> None:
    config = Urllib3HTTPClientConfig(connect_timeout=None)

    assert Urllib3HTTPClient(client_config=config)._config is config


async def test_aiohttp_applies_the_base_connect_timeout() -> None:
    pytest.importorskip("aiohttp")
    from smithy_http.aio.aiohttp import AIOHTTPClient

    configured = AIOHTTPClient(
        client_config=HTTPClientConfiguration(connect_timeout=3.1)
    )
    default = AIOHTTPClient()
    try:
        assert configured._session.timeout.sock_connect == 3.1
        assert configured._session.timeout.total == default._session.timeout.total
    finally:
        await configured.close()
        await default.close()


async def test_crt_applies_the_base_connect_timeout() -> None:
    pytest.importorskip("awscrt")
    from smithy_http.aio.crt import AWSCRTHTTPClient

    client = AWSCRTHTTPClient(HTTPClientConfiguration(connect_timeout=3.1))

    assert client._socket_options.connect_timeout_ms == 3100
