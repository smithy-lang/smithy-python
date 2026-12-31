# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false
"""Sets every config field of the restJson1 clients through each form a caller can use.

Pyright checks each literal against the generated overrides type, and the tests
fail when the overrides type gains or loses a field this file doesn't set.
"""

import dataclasses
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from restjson.aio.client import AsyncRestJsonProtocolClient
from restjson.aio.config import (
    AsyncRestJsonProtocolConfig,
    AsyncRestJsonProtocolConfigOverrides,
)
from restjson.client import RestJsonProtocolClient
from restjson.config import (
    RestJsonProtocolConfig,
    RestJsonProtocolConfigOverrides,
)
from smithy_aws_core.aio.auth.sigv4 import AsyncSigV4AuthScheme
from smithy_aws_core.aio.config.filesystem import AsyncDefaultFileSystem
from smithy_aws_core.aio.identity.static import AsyncStaticCredentialsResolver
from smithy_aws_core.aio.protocols import AsyncRestJsonClientProtocol
from smithy_aws_core.auth.sigv4 import SigV4AuthScheme
from smithy_aws_core.config.filesystem import DefaultFileSystem
from smithy_aws_core.identity.components import AWSCredentialsIdentity
from smithy_aws_core.identity.static import StaticCredentialsResolver
from smithy_aws_core.protocols import RestJsonClientProtocol
from smithy_core.aio.interfaces import AsyncEndpointResolver
from smithy_core.auth import DefaultAuthSchemeResolver
from smithy_core.endpoints import EndpointResolverParams, StaticEndpointResolver
from smithy_core.interfaces import Endpoint
from smithy_core.retries import RetryStrategyOptions
from smithy_core.shapes import ShapeID
from smithy_http.aio.aiohttp import AIOHTTPClient
from smithy_http.interfaces import HTTPRequestConfiguration
from smithy_http.urllib3 import Urllib3HTTPClient

_PROFILE = "maximal"
_FILE_LOCATORS = {"profile", "fs", "config_file_path", "credentials_file_path"}
_SIGV4 = ShapeID("aws.auth#sigv4")
_IDENTITY = AWSCredentialsIdentity(
    access_key_id="AKIAIOSFODNN7EXAMPLE",
    secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    session_token="session-token",
)


@pytest.fixture(autouse=True)
def environment() -> Iterator[None]:
    with patch.dict(os.environ, {}, clear=True):
        yield


@pytest.fixture
def files(tmp_path: Path) -> tuple[str, str]:
    config = tmp_path / "config"
    config.write_text(f"[profile {_PROFILE}]\nregion = us-east-1\n")
    credentials = tmp_path / "credentials"
    credentials.write_text("")
    return str(config), str(credentials)


class _AsyncStaticEndpoint(AsyncEndpointResolver):
    async def resolve_endpoint(self, params: EndpointResolverParams[Any]) -> Endpoint:
        return StaticEndpointResolver().resolve_endpoint(params)


def _sync_overrides(files: tuple[str, str]) -> RestJsonProtocolConfigOverrides:
    return {
        "auth_scheme_preference": ["sigv4"],
        "auth_scheme_resolver": DefaultAuthSchemeResolver(),
        "auth_schemes": {_SIGV4: SigV4AuthScheme(service="restjson")},
        "aws_access_key_id": _IDENTITY.access_key_id,
        "aws_credentials_identity_resolver": StaticCredentialsResolver(
            identity=_IDENTITY
        ),
        "aws_secret_access_key": _IDENTITY.secret_access_key,
        "aws_session_token": _IDENTITY.session_token,
        "config_file_path": files[0],
        "connect_timeout": 5.0,
        "credentials_file_path": files[1],
        "defaults_mode": "standard",
        "disable_host_prefix_injection": True,
        "disable_request_compression": True,
        "endpoint_resolver": StaticEndpointResolver(),
        "fs": DefaultFileSystem(),
        "endpoint_uri": "https://example.com",
        "http_request_config": HTTPRequestConfiguration(read_timeout=7.0),
        "ignore_configured_endpoint_urls": True,
        "interceptors": [],
        "max_attempts": 3,
        "profile": _PROFILE,
        "protocol": RestJsonClientProtocol,
        "region": "us-west-2",
        "request_min_compression_size_bytes": 20480,
        "retry_mode": "standard",
        "retry_strategy": RetryStrategyOptions(max_attempts=3),
        "sdk_ua_app_id": "maximal-app",
        "transport": Urllib3HTTPClient(),
        "use_dualstack_endpoint": False,
        "use_fips_endpoint": False,
        "user_agent_extra": "maximal-extra",
    }


def _async_overrides(files: tuple[str, str]) -> AsyncRestJsonProtocolConfigOverrides:
    return {
        "auth_scheme_preference": ["sigv4"],
        "auth_scheme_resolver": DefaultAuthSchemeResolver(),
        "auth_schemes": {_SIGV4: AsyncSigV4AuthScheme(service="restjson")},
        "aws_access_key_id": _IDENTITY.access_key_id,
        "aws_credentials_identity_resolver": AsyncStaticCredentialsResolver(
            identity=_IDENTITY
        ),
        "aws_secret_access_key": _IDENTITY.secret_access_key,
        "aws_session_token": _IDENTITY.session_token,
        "config_file_path": files[0],
        "connect_timeout": 5.0,
        "credentials_file_path": files[1],
        "defaults_mode": "standard",
        "disable_host_prefix_injection": True,
        "disable_request_compression": True,
        "endpoint_resolver": _AsyncStaticEndpoint(),
        "fs": AsyncDefaultFileSystem(),
        "endpoint_uri": "https://example.com",
        "http_request_config": HTTPRequestConfiguration(read_timeout=7.0),
        "ignore_configured_endpoint_urls": True,
        "interceptors": [],
        "max_attempts": 3,
        "profile": _PROFILE,
        "protocol": AsyncRestJsonClientProtocol,
        "region": "us-west-2",
        "request_min_compression_size_bytes": 20480,
        "retry_mode": "standard",
        "retry_strategy": RetryStrategyOptions(max_attempts=3),
        "sdk_ua_app_id": "maximal-app",
        "transport": AIOHTTPClient(),
        "use_dualstack_endpoint": False,
        "use_fips_endpoint": False,
        "user_agent_extra": "maximal-extra",
    }


def _assert_sets_every_field(
    values: dict[str, Any], config_type: type, overrides_type: Any
) -> None:
    fields = {f.name for f in dataclasses.fields(config_type) if f.name[0] != "_"}
    declared = set(overrides_type.__required_keys__ | overrides_type.__optional_keys__)
    assert declared == fields | _FILE_LOCATORS
    assert set(values) == declared


def _assert_resolved(config: Any, values: dict[str, Any]) -> None:
    for name, value in values.items():
        if name in _FILE_LOCATORS:
            continue
        if name == "protocol":
            assert isinstance(config.protocol, value)
        else:
            assert getattr(config, name) == value, name


def test_sync_sets_every_field(files: tuple[str, str]) -> None:
    overrides = _sync_overrides(files)
    _assert_sets_every_field(
        dict(overrides), RestJsonProtocolConfig, RestJsonProtocolConfigOverrides
    )

    config = RestJsonProtocolConfig.resolve(**overrides)
    _assert_resolved(config, dict(overrides))
    resolved_client = RestJsonProtocolClient(config)
    assert resolved_client._ensure_setup().region == "us-west-2"

    passthrough_client = RestJsonProtocolClient(**overrides)
    _assert_resolved(
        passthrough_client._ensure_setup(), _without_sdk_interceptors(overrides)
    )


async def test_async_sets_every_field(files: tuple[str, str]) -> None:
    overrides = _async_overrides(files)
    _assert_sets_every_field(
        dict(overrides),
        AsyncRestJsonProtocolConfig,
        AsyncRestJsonProtocolConfigOverrides,
    )

    config = await AsyncRestJsonProtocolConfig.resolve(**overrides)
    _assert_resolved(config, dict(overrides))
    resolved_client = AsyncRestJsonProtocolClient(config)
    assert (await resolved_client._ensure_setup()).region == "us-west-2"

    passthrough_client = AsyncRestJsonProtocolClient(**overrides)
    _assert_resolved(
        await passthrough_client._ensure_setup(), _without_sdk_interceptors(overrides)
    )


def _without_sdk_interceptors(values: Any) -> dict[str, Any]:
    # Setup appends the SDK's interceptors to the client's own copy of the list.
    return {name: value for name, value in values.items() if name != "interceptors"}
