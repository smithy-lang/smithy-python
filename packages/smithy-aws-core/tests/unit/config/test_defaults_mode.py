# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import os
from collections.abc import Iterator
from http.client import BadStatusLine
from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import pytest
from smithy_aws_core.aio.config.aws_config import AsyncAwsConfig
from smithy_aws_core.aio.config.context import AsyncSharedConfigContext
from smithy_aws_core.config import http_client_config
from smithy_aws_core.config.aws_config import AwsConfig
from smithy_aws_core.config.context import SharedConfigContext
from smithy_aws_core.config.exceptions import ConfigValidationError
from smithy_aws_core.config.types import ConfigSource


class _FileSystem:
    def __init__(self, files: dict[str, str] | None = None) -> None:
        self._files = files or {}

    def read_file(self, path: str) -> str | None:
        return self._files.get(path)


@pytest.fixture(autouse=True)
def environment() -> Iterator[None]:
    with patch.dict(os.environ, {"AWS_EC2_METADATA_DISABLED": "true"}, clear=True):
        yield


def _resolve(**overrides: Any) -> AwsConfig:
    return AwsConfig.resolve(region="us-west-2", fs=_FileSystem(), **overrides)


@pytest.mark.parametrize(
    ("mode", "connect_timeout"),
    [
        ("standard", 3.1),
        ("in-region", 1.1),
        ("cross-region", 3.1),
        ("mobile", 30.0),
        ("legacy", None),
    ],
)
def test_mode_sets_connect_timeout(mode: str, connect_timeout: float | None) -> None:
    config = _resolve(defaults_mode=mode)

    assert config.connect_timeout == connect_timeout
    assert config.retry_mode == "standard"
    assert config.source_of("connect_timeout") is ConfigSource.DEFAULT


def test_unset_mode_is_standard() -> None:
    config = _resolve()

    assert config.defaults_mode == "standard"
    assert config.connect_timeout == 3.1


def test_mode_is_case_insensitive_from_each_source() -> None:
    assert _resolve(defaults_mode="In-Region").defaults_mode == "in-region"
    with patch.dict(os.environ, {"AWS_DEFAULTS_MODE": "MOBILE"}):
        assert _resolve().defaults_mode == "mobile"
    profile = AwsConfig.resolve(
        region="us-west-2",
        fs=_FileSystem({"/config": "[default]\ndefaults_mode = Cross-Region\n"}),
        config_file_path="/config",
        credentials_file_path="/credentials",
    )
    assert profile.defaults_mode == "cross-region"
    assert profile.source_of("defaults_mode") is ConfigSource.PROFILE


def test_unsupported_mode_is_rejected() -> None:
    with pytest.raises(ConfigValidationError, match="defaults_mode"):
        _resolve(defaults_mode="fast")


def test_set_fields_win_over_the_mode() -> None:
    config = _resolve(defaults_mode="mobile", connect_timeout=5, retry_mode="adaptive")

    assert config.connect_timeout == 5
    assert config.retry_mode == "adaptive"


@pytest.mark.parametrize("connect_timeout", [0, -1, "1", True])
def test_invalid_connect_timeout_is_rejected(connect_timeout: object) -> None:
    with pytest.raises(ConfigValidationError, match="connect_timeout"):
        _resolve(connect_timeout=connect_timeout)


def test_http_client_config_carries_the_connect_timeout() -> None:
    assert http_client_config(_resolve()).connect_timeout == 3.1


@pytest.mark.parametrize(
    ("variables", "mode"),
    [
        ({"AWS_EXECUTION_ENV": "AWS_Lambda", "AWS_REGION": "us-west-2"}, "in-region"),
        (
            {"AWS_EXECUTION_ENV": "AWS_Lambda", "AWS_REGION": "eu-west-1"},
            "cross-region",
        ),
        (
            {"AWS_EXECUTION_ENV": "AWS_Lambda", "AWS_DEFAULT_REGION": "us-west-2"},
            "in-region",
        ),
        # The region variables are only trusted in an AWS execution environment.
        ({"AWS_REGION": "us-west-2"}, "standard"),
    ],
)
def test_auto_reads_the_execution_environment(
    variables: dict[str, str], mode: str
) -> None:
    with patch.dict(os.environ, variables):
        config = _resolve(defaults_mode="auto")

    assert config.defaults_mode == "auto"
    assert config.connect_timeout == _resolve(defaults_mode=mode).connect_timeout


def test_auto_on_mobile() -> None:
    with patch("sys.platform", "ios"):
        assert _resolve(defaults_mode="auto").connect_timeout == 30.0


@pytest.mark.parametrize(
    ("instance_region", "connect_timeout"),
    [("us-west-2", 1.1), ("eu-west-1", 3.1), (None, 3.1)],
)
def test_auto_queries_imds_once(
    instance_region: str | None, connect_timeout: float
) -> None:
    with (
        patch.dict(os.environ, {"AWS_EC2_METADATA_DISABLED": "false"}),
        patch.object(
            SharedConfigContext, "imds_region", return_value=instance_region
        ) as imds_region,
    ):
        config = _resolve(defaults_mode="auto")

    assert config.connect_timeout == connect_timeout
    imds_region.assert_called_once()


def test_auto_skips_imds_when_disabled() -> None:
    with patch.object(SharedConfigContext, "imds_region") as imds_region:
        assert _resolve(defaults_mode="auto").connect_timeout == 3.1

    imds_region.assert_not_called()


class _AsyncFileSystem:
    async def read_file(self, path: str) -> str | None:
        return None


async def test_async_auto_queries_imds_once() -> None:
    imds_region = AsyncMock(return_value="us-west-2")
    with (
        patch.dict(os.environ, {"AWS_EC2_METADATA_DISABLED": "false"}),
        patch.object(AsyncSharedConfigContext, "imds_region", new=imds_region),
    ):
        config = await AsyncAwsConfig.resolve(
            region="us-west-2", fs=_AsyncFileSystem(), defaults_mode="auto"
        )

    assert config.connect_timeout == 1.1
    imds_region.assert_awaited_once()


class _Response:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *exc_info: object) -> None:
        pass

    def read(self) -> bytes:
        return self._body


class _Opener:
    def __init__(self, *bodies: bytes) -> None:
        self.requests: list[Any] = []
        self._bodies = list(bodies)

    def open(self, request: Any, timeout: float) -> _Response:
        self.requests.append(request)
        if not self._bodies:
            raise OSError("unreachable")
        return _Response(self._bodies.pop(0))


def test_imds_region_uses_an_imdsv2_token() -> None:
    opener = _Opener(b"token", b"us-west-2")
    with patch("urllib.request.build_opener", return_value=opener):
        assert SharedConfigContext().imds_region("http://imds") == "us-west-2"

    token, region = opener.requests
    assert token.get_method() == "PUT"
    assert token.full_url == "http://imds/latest/api/token"
    assert region.get_header("X-aws-ec2-metadata-token") == "token"


def test_imds_region_is_none_when_imds_is_unreachable() -> None:
    with patch("urllib.request.build_opener", return_value=_Opener()):
        assert SharedConfigContext().imds_region("http://imds") is None


def test_imds_region_is_none_when_imds_sends_a_malformed_response() -> None:
    opener = Mock(open=Mock(side_effect=BadStatusLine("garbage")))
    with patch("urllib.request.build_opener", return_value=opener):
        assert SharedConfigContext().imds_region("http://imds") is None


@pytest.mark.parametrize(
    ("variables", "config_file", "endpoint"),
    [
        ({}, "", "http://169.254.169.254"),
        (
            {"AWS_EC2_METADATA_SERVICE_ENDPOINT_MODE": "IPv6"},
            "",
            "http://[fd00:ec2::254]",
        ),
        (
            {"AWS_EC2_METADATA_SERVICE_ENDPOINT_MODE": "ipv4"},
            "",
            "http://169.254.169.254",
        ),
        (
            {},
            "[default]\nec2_metadata_service_endpoint_mode = IPv6\n",
            "http://[fd00:ec2::254]",
        ),
        (
            {
                "AWS_EC2_METADATA_SERVICE_ENDPOINT": "http://imds.example/",
                "AWS_EC2_METADATA_SERVICE_ENDPOINT_MODE": "IPv6",
            },
            "",
            "http://imds.example",
        ),
        (
            {},
            "[default]\nec2_metadata_service_endpoint = http://imds.example\n",
            "http://imds.example",
        ),
    ],
)
def test_auto_reads_the_imds_endpoint_settings(
    variables: dict[str, str], config_file: str, endpoint: str
) -> None:
    with (
        patch.dict(
            os.environ,
            {"AWS_EC2_METADATA_DISABLED": "false", "AWS_CONFIG_FILE": "/config"}
            | variables,
        ),
        patch.object(
            SharedConfigContext, "imds_region", return_value=None
        ) as imds_region,
    ):
        AwsConfig.resolve(
            region="us-west-2",
            fs=_FileSystem({"/config": config_file}),
            defaults_mode="auto",
        )

    imds_region.assert_called_once_with(endpoint)


def test_auto_skips_imds_for_an_invalid_endpoint_mode() -> None:
    with (
        patch.dict(
            os.environ,
            {
                "AWS_EC2_METADATA_DISABLED": "false",
                "AWS_EC2_METADATA_SERVICE_ENDPOINT_MODE": "IPv5",
            },
        ),
        patch.object(SharedConfigContext, "imds_region") as imds_region,
    ):
        assert _resolve(defaults_mode="auto").connect_timeout == 3.1

    imds_region.assert_not_called()
