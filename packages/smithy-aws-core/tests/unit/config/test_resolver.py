# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for the config resolution pipeline.

Tests AsyncAwsConfig.resolve(), resolver functions, AsyncSharedConfigContext,
provenance tracking, and precedence behavior.
"""

import os
import warnings
from collections.abc import Awaitable, Callable
from copy import deepcopy
from dataclasses import dataclass
from inspect import signature
from typing import Any, ClassVar
from unittest.mock import patch

import pytest
from smithy_aws_core.aio.config.aws_config import (
    AsyncAwsConfig,
    AsyncAwsConfigOverrides,
)
from smithy_aws_core.aio.config.context import AsyncSharedConfigContext
from smithy_aws_core.aio.identity.environment import (
    AsyncEnvironmentCredentialsResolver,
)
from smithy_aws_core.aio.identity.static import AsyncStaticCredentialsResolver
from smithy_aws_core.config.aws_config import AwsConfig, AwsConfigOverrides
from smithy_aws_core.config.exceptions import (
    ConfigError,
    ConfigValidationError,
    ProfileNotFoundError,
)
from smithy_aws_core.config.resolvers import (
    EndpointUriResolver,
    _endpoint_uri,  # pyright: ignore[reportPrivateUsage]
    _max_attempts,  # pyright: ignore[reportPrivateUsage]
    _region,  # pyright: ignore[reportPrivateUsage]
    _retry_mode,  # pyright: ignore[reportPrivateUsage]
    _sdk_ua_app_id,  # pyright: ignore[reportPrivateUsage]
    resolve_account_id_endpoint_mode_program,
    resolve_bool_program,
    resolve_disable_host_prefix_injection_program,
    resolve_disable_request_compression_program,
    resolve_request_checksum_calculation_program,
    resolve_request_min_compression_size_bytes_program,
    resolve_response_checksum_validation_program,
    resolve_sigv4a_signing_region_set_program,
    resolve_use_dualstack_endpoint_program,
    resolve_use_fips_endpoint_program,
)
from smithy_aws_core.config.types import UNSET, ConfigSource, FieldSpec, Resolved
from smithy_aws_core.config.validators import (
    validate_disable_request_compression,
    validate_request_checksum_calculation,
    validate_request_min_compression_size_bytes,
    validate_response_checksum_validation,
    validate_sigv4a_signing_region_set,
)
from smithy_core.aio.program import run_program_async
from smithy_core.retries import StandardRetryStrategy
from smithy_http.aio.identity.token import AsyncStaticTokenResolver
from smithy_http.aio.testing import AsyncMockHTTPClient
from smithy_http.identity import TokenIdentity
from smithy_http.interfaces import HTTPRequestConfiguration


class NullFileSystem:
    async def read_file(self, path: str) -> str | None:
        return None


class FakeFileSystem:
    def __init__(self, files: dict[str, str]):
        self._files = files

    async def read_file(self, path: str) -> str | None:
        return self._files.get(path)


async def resolve_region(ctx: AsyncSharedConfigContext) -> Resolved[str | None]:
    return await run_program_async(_region(ctx))


async def resolve_retry_mode(ctx: AsyncSharedConfigContext) -> Resolved[str | None]:
    return await run_program_async(_retry_mode(ctx))


async def resolve_max_attempts(ctx: AsyncSharedConfigContext) -> Resolved[int | None]:
    return await run_program_async(_max_attempts(ctx))


async def resolve_endpoint_uri(ctx: AsyncSharedConfigContext) -> Resolved[str | None]:
    return await run_program_async(_endpoint_uri(ctx))


async def resolve_sdk_ua_app_id(ctx: AsyncSharedConfigContext) -> Resolved[str | None]:
    return await run_program_async(_sdk_ua_app_id(ctx))


async def resolve_bool(
    ctx: AsyncSharedConfigContext,
    *,
    env_vars: tuple[str, ...] = (),
    profile_keys: tuple[str, ...] = (),
) -> Resolved[bool | None]:
    return await run_program_async(
        resolve_bool_program(ctx, env_vars=env_vars, profile_keys=profile_keys)
    )


async def resolve_use_fips_endpoint(
    ctx: AsyncSharedConfigContext,
) -> Resolved[bool | None]:
    return await run_program_async(resolve_use_fips_endpoint_program(ctx))


async def resolve_use_dualstack_endpoint(
    ctx: AsyncSharedConfigContext,
) -> Resolved[bool | None]:
    return await run_program_async(resolve_use_dualstack_endpoint_program(ctx))


async def resolve_disable_host_prefix_injection(
    ctx: AsyncSharedConfigContext,
) -> Resolved[bool | None]:
    return await run_program_async(resolve_disable_host_prefix_injection_program(ctx))


async def resolve_account_id_endpoint_mode(
    ctx: AsyncSharedConfigContext,
) -> Resolved[str | None]:
    return await run_program_async(resolve_account_id_endpoint_mode_program(ctx))


async def resolve_request_checksum_calculation(
    ctx: AsyncSharedConfigContext,
) -> Resolved[str | None]:
    return await run_program_async(resolve_request_checksum_calculation_program(ctx))


async def resolve_response_checksum_validation(
    ctx: AsyncSharedConfigContext,
) -> Resolved[str | None]:
    return await run_program_async(resolve_response_checksum_validation_program(ctx))


def _compression_fields(base: type[Any]) -> dict[str, FieldSpec]:
    return {
        **base._FIELDS,
        "disable_request_compression": FieldSpec(
            default=False,
            resolver=resolve_disable_request_compression_program,
            validator=validate_disable_request_compression,
        ),
        "request_min_compression_size_bytes": FieldSpec(
            default=10240,
            resolver=resolve_request_min_compression_size_bytes_program,
            validator=validate_request_min_compression_size_bytes,
        ),
    }


@dataclass(kw_only=True, repr=False, init=False)
class _CompressionServiceConfig(AsyncAwsConfig):
    disable_request_compression: bool = False
    request_min_compression_size_bytes: int = 10240
    _FIELDS: ClassVar[dict[str, FieldSpec]] = _compression_fields(AsyncAwsConfig)

    @classmethod
    async def resolve(cls, **overrides: Any) -> Any:
        return await super().resolve(**overrides)


@dataclass(kw_only=True, repr=False, init=False)
class _SyncCompressionServiceConfig(AwsConfig):
    disable_request_compression: bool = False
    request_min_compression_size_bytes: int = 10240
    _FIELDS: ClassVar[dict[str, FieldSpec]] = _compression_fields(AwsConfig)

    @classmethod
    def resolve(cls, **overrides: Any) -> Any:
        return super().resolve(**overrides)


class TestRequestCompressionConfig:
    @pytest.mark.parametrize("config_class", [AwsConfig, AsyncAwsConfig])
    def test_base_config_has_no_compression_fields(self, config_class: Any) -> None:
        for name in (
            "disable_request_compression",
            "request_min_compression_size_bytes",
        ):
            assert name not in config_class.__dataclass_fields__
            assert name not in config_class._FIELDS
        for overrides in (AwsConfigOverrides, AsyncAwsConfigOverrides):
            assert "disable_request_compression" not in overrides.__annotations__
            assert "request_min_compression_size_bytes" not in overrides.__annotations__

    async def test_defaults(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            config = await _CompressionServiceConfig.resolve(
                region="us-west-2", fs=NullFileSystem()
            )
        assert config.disable_request_compression is False
        assert config.request_min_compression_size_bytes == 10240

    async def test_shared_profile_settings(self) -> None:
        fs = FakeFileSystem(
            {
                "/fake/config": "[profile compression]\ndisable_request_compression = true\nrequest_min_compression_size_bytes = 256\n"
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            config = await _CompressionServiceConfig.resolve(
                region="us-west-2",
                profile="compression",
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
        assert config.disable_request_compression is True
        assert config.request_min_compression_size_bytes == 256

    async def test_environment_overrides_profile_and_explicit_overrides_environment(
        self,
    ) -> None:
        fs = FakeFileSystem(
            {
                "/fake/config": "[default]\ndisable_request_compression = false\nrequest_min_compression_size_bytes = 100\n"
            }
        )
        with patch.dict(
            os.environ,
            {
                "AWS_DISABLE_REQUEST_COMPRESSION": "true",
                "AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES": "200",
            },
            clear=True,
        ):
            config = await _CompressionServiceConfig.resolve(
                region="us-west-2",
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            assert config.disable_request_compression is True
            assert config.request_min_compression_size_bytes == 200
            explicit = await _CompressionServiceConfig.resolve(
                region="us-west-2",
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
                disable_request_compression=False,
                request_min_compression_size_bytes=0,
            )
        assert explicit.disable_request_compression is False
        assert explicit.request_min_compression_size_bytes == 0

    @pytest.mark.parametrize("minimum", [-1, 10485761, True, 1.5, "large"])
    async def test_invalid_threshold(self, minimum: Any) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(
                ConfigValidationError, match="request_min_compression_size_bytes"
            ):
                await _CompressionServiceConfig.resolve(
                    region="us-west-2",
                    fs=NullFileSystem(),
                    request_min_compression_size_bytes=minimum,
                )

    @pytest.mark.parametrize("value", ["always", "TRUE", "True", "1"])
    async def test_invalid_environment_disable_value_is_rejected(
        self, value: str
    ) -> None:
        with patch.dict(
            os.environ, {"AWS_DISABLE_REQUEST_COMPRESSION": value}, clear=True
        ):
            with pytest.raises(
                ConfigValidationError, match="disable_request_compression"
            ):
                await _CompressionServiceConfig.resolve(
                    region="us-west-2", fs=NullFileSystem()
                )

    def test_custom_compression_encoding_is_not_a_config_option(self) -> None:
        assert "request_compression_encoding" not in AsyncAwsConfig.__dataclass_fields__

    async def test_invalid_environment_threshold_is_rejected(self) -> None:
        with patch.dict(
            os.environ,
            {"AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES": "invalid"},
            clear=True,
        ):
            with pytest.raises(ConfigValidationError, match="Invalid integer"):
                await _CompressionServiceConfig.resolve(
                    region="us-west-2", fs=NullFileSystem()
                )

    def test_sync_config_has_the_same_settings(self) -> None:
        with patch.dict(
            os.environ, {"AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES": "64"}, clear=True
        ):
            config = _SyncCompressionServiceConfig.resolve(
                region="us-west-2",
                config_file_path="/nonexistent/config",
                credentials_file_path="/nonexistent/credentials",
            )
        assert config.disable_request_compression is False
        assert config.request_min_compression_size_bytes == 64

    @pytest.mark.parametrize("value", ["TRUE", "1", "always"])
    async def test_invalid_profile_disable_value_is_rejected(self, value: str) -> None:
        fs = FakeFileSystem(
            {"/fake/config": f"[default]\ndisable_request_compression = {value}\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(
                ConfigValidationError, match="disable_request_compression"
            ):
                await _CompressionServiceConfig.resolve(
                    region="us-west-2", fs=fs, config_file_path="/fake/config"
                )

    @pytest.mark.parametrize("minimum", [0, 10485760])
    async def test_threshold_includes_both_bounds(self, minimum: int) -> None:
        config = await _CompressionServiceConfig.resolve(
            region="us-west-2",
            fs=NullFileSystem(),
            request_min_compression_size_bytes=minimum,
        )
        assert config.request_min_compression_size_bytes == minimum

    def test_sync_profile_environment_and_explicit_precedence(self) -> None:
        fs = _SyncFakeFileSystem(
            {
                "/fake/config": "[default]\ndisable_request_compression = true\nrequest_min_compression_size_bytes = 256\n"
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            config = _SyncCompressionServiceConfig.resolve(
                region="us-west-2", fs=fs, config_file_path="/fake/config"
            )
            assert config.disable_request_compression is True
            assert config.request_min_compression_size_bytes == 256
        with patch.dict(
            os.environ,
            {
                "AWS_DISABLE_REQUEST_COMPRESSION": "false",
                "AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES": "64",
            },
            clear=True,
        ):
            config = _SyncCompressionServiceConfig.resolve(
                region="us-west-2", fs=fs, config_file_path="/fake/config"
            )
            assert config.disable_request_compression is False
            assert config.request_min_compression_size_bytes == 64
            config = _SyncCompressionServiceConfig.resolve(
                region="us-west-2",
                fs=fs,
                disable_request_compression=True,
                request_min_compression_size_bytes=0,
            )
            assert config.disable_request_compression is True
            assert config.request_min_compression_size_bytes == 0

    @pytest.mark.parametrize(
        "overrides",
        [
            {"disable_request_compression": "true"},
            {"request_min_compression_size_bytes": -1},
            {"request_min_compression_size_bytes": 10485761},
        ],
    )
    def test_sync_validation(self, overrides: dict[str, Any]) -> None:
        with pytest.raises(ConfigValidationError):
            _SyncCompressionServiceConfig.resolve(
                region="us-west-2", fs=_SyncFakeFileSystem(), **overrides
            )


class TestResolveRegion:
    @pytest.mark.asyncio
    async def test_resolves_from_aws_region(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            ctx = AsyncSharedConfigContext()
            result = await resolve_region(ctx)
            assert result.value == "us-west-2"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_aws_default_region(self):
        with patch.dict(os.environ, {"AWS_DEFAULT_REGION": "eu-central-1"}, clear=True):
            ctx = AsyncSharedConfigContext()
            result = await resolve_region(ctx)
            assert result.value == "eu-central-1"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_aws_region_takes_precedence_over_default_region(self):
        with patch.dict(
            os.environ,
            {"AWS_REGION": "us-west-2", "AWS_DEFAULT_REGION": "eu-west-1"},
            clear=True,
        ):
            ctx = AsyncSharedConfigContext()
            result = await resolve_region(ctx)
            assert result.value == "us-west-2"

    @pytest.mark.asyncio
    async def test_resolves_from_profile_when_no_env(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\nregion = ap-southeast-1\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_region(ctx)
            assert result.value == "ap-southeast-1"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_env_takes_precedence_over_profile(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nregion = eu-west-1\n"})
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_region(ctx)
            assert result.value == "us-west-2"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_empty_string_env_var_treated_as_absent(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nregion = eu-west-1\n"})
        with patch.dict(os.environ, {"AWS_REGION": ""}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_region(ctx)
            assert result.value == "eu-west-1"
            assert result.source == ConfigSource.PROFILE


class TestAsyncAwsConfigResolve:
    @pytest.mark.asyncio
    async def test_resolves_region_from_env(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.region == "us-west-2"

    @pytest.mark.asyncio
    async def test_resolves_retry_from_env(self):
        with patch.dict(
            os.environ,
            {
                "AWS_RETRY_MODE": "standard",
                "AWS_MAX_ATTEMPTS": "5",
                "AWS_REGION": "us-east-1",
            },
            clear=True,
        ):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.region == "us-east-1"
            assert config.retry_mode == "standard"
            assert config.max_attempts == 5

    @pytest.mark.asyncio
    async def test_explicit_override_takes_precedence(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = await AsyncAwsConfig.resolve(
                region="eu-west-1", fs=NullFileSystem()
            )
            assert config.region == "eu-west-1"

    @pytest.mark.asyncio
    async def test_default_region_raises_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ConfigValidationError, match="Region is required"):
                await AsyncAwsConfig.resolve(fs=NullFileSystem())

    @pytest.mark.asyncio
    async def test_default_retry_strategy(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.region == "us-east-1"
            assert config.retry_mode == "standard"
            assert config.max_attempts is None

    @pytest.mark.asyncio
    async def test_resolves_region_from_non_default_profile(self):
        fs = FakeFileSystem(
            {
                "/fake/config": "[profile default]\nregion = us-east-1\n"
                "[profile work]\nregion = eu-west-1\n"
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            config = await AsyncAwsConfig.resolve(
                profile="work",
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            assert config.region == "eu-west-1"
            assert config.source_of("region") == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_invalid_override_triggers_validator(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(
                ConfigValidationError, match="Must be a valid AWS region"
            ):
                await AsyncAwsConfig.resolve(region="bad-value!", fs=NullFileSystem())

    @pytest.mark.asyncio
    async def test_invalid_profile_raises_error(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            with pytest.raises(
                ProfileNotFoundError,
                match="Profile 'FOOBAR' from profile argument was not found in config file",
            ):
                await AsyncAwsConfig.resolve(
                    profile="FOOBAR",
                    fs=NullFileSystem(),
                )

    @pytest.mark.asyncio
    async def test_invalid_profile_set_via_env_var_raises_error(self):
        with patch.dict(
            os.environ,
            {"AWS_REGION": "us-east-1", "AWS_PROFILE": "FOOBAR"},
            clear=True,
        ):
            with pytest.raises(
                ProfileNotFoundError,
                match="Profile 'FOOBAR' from AWS_PROFILE environment variable was not found in config file",
            ):
                await AsyncAwsConfig.resolve(
                    fs=NullFileSystem(),
                )

    @pytest.mark.asyncio
    async def test_unknown_profile_raises_when_config_file_has_others(self):
        fs = FakeFileSystem({"/fake/config": "[profile work]\nregion = eu-west-1\n"})
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(
                ProfileNotFoundError,
                match="Profile 'other' from profile argument was not found in config file",
            ):
                await AsyncAwsConfig.resolve(
                    profile="other",
                    fs=fs,
                    config_file_path="/fake/config",
                    credentials_file_path="/fake/credentials",
                )

    @pytest.mark.asyncio
    async def test_invalid_aws_profile_env_raises_profile_error(self):
        fs = FakeFileSystem({"/fake/config": "[profile work]\nregion = eu-west-1\n"})
        with patch.dict(os.environ, {"AWS_PROFILE": "wrok"}, clear=True):
            with pytest.raises(
                ProfileNotFoundError,
                match="Profile 'wrok' from AWS_PROFILE environment variable was not found in config file",
            ):
                await AsyncAwsConfig.resolve(
                    fs=fs,
                    config_file_path="/fake/config",
                    credentials_file_path="/fake/credentials",
                )

    @pytest.mark.asyncio
    async def test_profile_from_credentials_file_is_valid(self):
        fs = FakeFileSystem({"/fake/credentials": "[work]\nregion = eu-west-1\n"})
        with patch.dict(os.environ, {"AWS_PROFILE": "work"}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            assert config.region == "eu-west-1"

    @pytest.mark.asyncio
    async def test_implicit_default_profile_not_validated(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.region == "us-east-1"

    @pytest.mark.asyncio
    async def test_explicit_default_profile_is_validated(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            with pytest.raises(ProfileNotFoundError, match="'default'"):
                await AsyncAwsConfig.resolve(
                    profile="default",
                    fs=NullFileSystem(),
                )

    @pytest.mark.asyncio
    async def test_base_class_resolves_endpoint_uri_from_global_env(self):
        with patch.dict(
            os.environ,
            {"AWS_REGION": "us-east-1", "AWS_ENDPOINT_URL": "https://localhost:4567"},
            clear=True,
        ):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.endpoint_uri == "https://localhost:4567"
            assert config.source_of("endpoint_uri") == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolve_defaults_all_non_resolved_fields(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
        assert config.interceptors == []
        assert config.transport is None
        assert config.retry_strategy is None
        assert config.http_request_config is None
        assert config.user_agent_extra is None
        assert config.aws_credentials_identity_resolver is None
        for name in ("interceptors", "transport", "user_agent_extra"):
            assert config.source_of(name) == ConfigSource.DEFAULT


class TestProvenanceTracking:
    @pytest.mark.asyncio
    async def test_source_of_env_resolved_field(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.source_of("region") == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_source_of_profile_resolved_field(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nregion = eu-west-1\n"})
        with patch.dict(os.environ, {}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            assert config.source_of("region") == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_source_of_default_field(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.source_of("retry_mode") == ConfigSource.DEFAULT

    @pytest.mark.asyncio
    async def test_source_of_override_field(self):
        with patch.dict(os.environ, {}, clear=True):
            config = await AsyncAwsConfig.resolve(
                region="us-east-1", fs=NullFileSystem()
            )
            assert config.source_of("region") == ConfigSource.OVERRIDE

    @pytest.mark.asyncio
    async def test_post_resolution_assignment_marks_source_as_override(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.source_of("region") == ConfigSource.ENV
            config.region = "eu-west-1"
            assert config.source_of("region") == ConfigSource.OVERRIDE
            assert config.region == "eu-west-1"


class TestConstructionBlocking:
    def test_direct_instantiation_raises_error(self):
        with pytest.raises(ConfigError, match="cannot be constructed directly"):
            AsyncAwsConfig()

    def test_direct_instantiation_with_arguments_raises_error(self):
        with pytest.raises(ConfigError, match="cannot be constructed directly"):
            AsyncAwsConfig("unexpected", region="us-east-1")

    def test_direct_constructor_does_not_advertise_config_fields(self):
        constructor_parameters = signature(AsyncAwsConfig).parameters
        assert not set(constructor_parameters) & set(
            AsyncAwsConfig._FIELDS  # pyright: ignore[reportPrivateUsage]
        )

    def test_typed_overrides_cover_all_base_config_fields(self):
        assert set(AsyncAwsConfigOverrides.__annotations__) == {
            *AsyncAwsConfig._FIELDS,  # pyright: ignore[reportPrivateUsage]
            "profile",
            "fs",
            "config_file_path",
            "credentials_file_path",
        }

    @pytest.mark.asyncio
    async def test_unknown_override_field_raises_error(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            with pytest.raises(ConfigValidationError, match="Unknown config field"):
                await AsyncAwsConfig.resolve(
                    reigon="us-west-2"  # pyright: ignore[reportCallIssue]
                )

    @pytest.mark.parametrize(
        "field_name,invalid_value,match",
        [
            ("region", "bad-value!", "Must be a valid AWS region"),
            ("region", None, "Region is required"),
            (
                "retry_mode",
                "not-retry",
                "Invalid value for 'retry_mode'",
            ),
        ],
    )
    @pytest.mark.asyncio
    async def test_setattr_validates_during_override(
        self,
        field_name: str,
        invalid_value: str | None,
        match: str,
    ):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            with pytest.raises(ConfigValidationError, match=match):
                setattr(config, field_name, invalid_value)

    @pytest.mark.asyncio
    async def test_typo_in_field_name_raises_attribute_error(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            with pytest.raises(AttributeError, match="has no config field 'regoin'"):
                config.regoin = "us-west-2"


class TestSharedConfigContext:
    def test_default_profile_is_default(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext()
            assert ctx.profile_name == "default"
            assert ctx.profile_source is ConfigSource.DEFAULT

    def test_profile_from_aws_profile_env(self):
        with patch.dict(os.environ, {"AWS_PROFILE": "work"}, clear=True):
            ctx = AsyncSharedConfigContext()
            assert ctx.profile_name == "work"
            assert ctx.profile_source is ConfigSource.ENV

    def test_empty_aws_profile_env_treated_as_absent(self):
        with patch.dict(os.environ, {"AWS_PROFILE": ""}, clear=True):
            ctx = AsyncSharedConfigContext()
            assert ctx.profile_name == "default"
            assert ctx.profile_source is ConfigSource.DEFAULT

    def test_explicit_profile_overrides_env(self):
        with patch.dict(os.environ, {"AWS_PROFILE": "work"}, clear=True):
            ctx = AsyncSharedConfigContext(profile_name="custom")
            assert ctx.profile_name == "custom"
            assert ctx.profile_source is ConfigSource.OVERRIDE

    @pytest.mark.asyncio
    async def test_parsed_profiles_caches_result(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nregion = us-east-1\n"})
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result1 = await ctx.parsed_profiles()
            result2 = await ctx.parsed_profiles()
            assert result1 is result2

    def test_deepcopy_returns_same_instance(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            assert deepcopy(ctx) is ctx


class TestConfigDeepCopy:
    """``copy.deepcopy(config)`` must keep shared components by identity.

    Clients copy the config per call with a shallow copy (``_copy_config``),
    but user code and test mocks may deep-copy it. A deep copy keeps the
    fields plugins write independent per copy, while components that hold
    network clients, locks, or shared caches are shared instead. The
    resolution context is read-only afterwards and is shared too, which keeps
    the copy cost from scaling with the size of the caller's config files.
    """

    @pytest.mark.asyncio
    async def test_resolution_context_is_shared(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nregion = us-east-1\n"})
        with patch.dict(os.environ, {}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
        # Sanity check: there is a context to share, so the assertion below
        # is meaningful.
        assert config.resolution_context() is not None
        assert deepcopy(config).resolution_context() is config.resolution_context()

    @pytest.mark.asyncio
    async def test_mutable_fields_are_isolated(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())

        first = deepcopy(config)
        second = deepcopy(config)

        # A plugin appending an interceptor must not affect the shared config
        # or any other in-flight call.
        first.interceptors.append("first-only")
        second.interceptors.append("second-only")
        assert first.interceptors == ["first-only"]
        assert second.interceptors == ["second-only"]
        assert config.interceptors == []

        # Scalar overrides and their provenance stay per-copy too.
        first.region = "eu-west-2"
        assert first.region == "eu-west-2"
        assert config.region == "us-east-1"
        assert first.source_of("region") is ConfigSource.OVERRIDE
        assert config.source_of("region") is ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_shared_resources_are_shared_by_identity(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())

        # The transport, credentials resolver, and retry strategy hold network
        # clients, locks, and shared retry quotas that must not be duplicated
        transport = AsyncMockHTTPClient()
        resolver = AsyncEnvironmentCredentialsResolver()
        retry_strategy = StandardRetryStrategy()
        config.transport = transport
        config.aws_credentials_identity_resolver = resolver
        config.retry_strategy = retry_strategy

        copy = deepcopy(config)
        assert copy is not config
        assert copy.transport is transport
        assert copy.aws_credentials_identity_resolver is resolver
        assert copy.retry_strategy is retry_strategy

    @pytest.mark.asyncio
    async def test_token_identity_resolver_is_shared_by_identity(self):
        # Services with httpBearerAuth generate this field; a token resolver may
        # hold a lock and a refresh state, so a copy must point at the same one.
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await _BearerServiceConfig.resolve(fs=NullFileSystem())
        resolver = AsyncStaticTokenResolver(TokenIdentity(token="t"))
        config.token_identity_resolver = resolver

        copy = deepcopy(config)

        assert copy is not config
        assert copy.token_identity_resolver is resolver

    @pytest.mark.asyncio
    async def test_deepcopy_with_no_shared_resources(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
        config.http_request_config = HTTPRequestConfiguration(read_timeout=1.0)

        copy = deepcopy(config)
        assert copy is not config
        # None resources are skipped by the identity-sharing shortcut.
        assert copy.transport is None
        assert copy.aws_credentials_identity_resolver is None
        assert copy.retry_strategy is None

        assert copy.region == "us-east-1"
        assert copy.http_request_config == config.http_request_config
        assert copy.http_request_config is not config.http_request_config


class TestResolveRetryMode:
    @pytest.mark.asyncio
    async def test_resolves_from_env(self):
        with patch.dict(os.environ, {"AWS_RETRY_MODE": "standard"}, clear=True):
            ctx = AsyncSharedConfigContext()
            result = await resolve_retry_mode(ctx)
            assert result.value == "standard"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile_when_no_env(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\nretry_mode = standard\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_retry_mode(ctx)
            assert result.value == "standard"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_resolves_adaptive_from_profile(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\nretry_mode = adaptive\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                result = await resolve_retry_mode(ctx)
            assert result.value == "adaptive"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_env_takes_precedence_over_profile(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\nretry_mode = adaptive\n"}
        )
        with patch.dict(os.environ, {"AWS_RETRY_MODE": "standard"}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_retry_mode(ctx)
            assert result.value == "standard"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_returns_unset_when_not_found(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_retry_mode(ctx)
            assert result.value is UNSET
            assert result.source is ConfigSource.DEFAULT

    @pytest.mark.asyncio
    async def test_legacy_warns_and_maps_to_standard(self):
        with patch.dict(os.environ, {"AWS_RETRY_MODE": "legacy"}, clear=True):
            ctx = AsyncSharedConfigContext()
            with pytest.warns(
                UserWarning,
                match="'legacy' retry mode is not supported, using 'standard' instead.",
            ):
                result = await resolve_retry_mode(ctx)
            assert result.value == "standard"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    @pytest.mark.parametrize("raw", ["ADAPTIVE", "Adaptive"])
    async def test_value_is_case_insensitive_from_env(self, raw: str):
        with patch.dict(os.environ, {"AWS_RETRY_MODE": raw}, clear=True):
            result = await resolve_retry_mode(AsyncSharedConfigContext())
        assert result.value == "adaptive"

    @pytest.mark.asyncio
    async def test_value_is_case_insensitive_from_profile(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\nretry_mode = Standard\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_retry_mode(ctx)
        assert result.value == "standard"

    @pytest.mark.asyncio
    async def test_legacy_is_case_insensitive(self):
        with patch.dict(os.environ, {"AWS_RETRY_MODE": "LEGACY"}, clear=True):
            with pytest.warns(UserWarning):
                result = await resolve_retry_mode(AsyncSharedConfigContext())
        assert result.value == "standard"

    @pytest.mark.asyncio
    async def test_resolves_adaptive_from_env(self):
        with patch.dict(os.environ, {"AWS_RETRY_MODE": "adaptive"}, clear=True):
            ctx = AsyncSharedConfigContext()
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                result = await resolve_retry_mode(ctx)
            assert result.value == "adaptive"
            assert result.source == ConfigSource.ENV


class TestResolveMaxAttempts:
    @pytest.mark.asyncio
    async def test_resolves_from_env(self):
        with patch.dict(os.environ, {"AWS_MAX_ATTEMPTS": "5"}, clear=True):
            ctx = AsyncSharedConfigContext()
            result = await resolve_max_attempts(ctx)
            assert result.value == 5
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile_when_no_env(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nmax_attempts = 10\n"})
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_max_attempts(ctx)
            assert result.value == 10
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_env_takes_precedence_over_profile(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nmax_attempts = 10\n"})
        with patch.dict(os.environ, {"AWS_MAX_ATTEMPTS": "3"}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
            )
            result = await resolve_max_attempts(ctx)
            assert result.value == 3
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_returns_unset_when_not_found(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_max_attempts(ctx)
            assert result.value is UNSET

    @pytest.mark.asyncio
    async def test_casts_to_int(self):
        with patch.dict(os.environ, {"AWS_MAX_ATTEMPTS": "7"}, clear=True):
            ctx = AsyncSharedConfigContext()
            result = await resolve_max_attempts(ctx)
            assert result.value == 7
            assert isinstance(result.value, int)

    @pytest.mark.asyncio
    async def test_invalid_value_raises_error(self):
        with patch.dict(os.environ, {"AWS_MAX_ATTEMPTS": "abc"}, clear=True):
            ctx = AsyncSharedConfigContext()
            with pytest.raises(ConfigValidationError, match="Invalid integer value"):
                await resolve_max_attempts(ctx)


class TestEndpointUriResolver:
    @pytest.fixture
    def resolver(self):

        return EndpointUriResolver("bedrock_runtime")

    @pytest.mark.asyncio
    async def test_service_specific_env_var_takes_precedence(
        self, resolver: EndpointUriResolver
    ):
        fs = FakeFileSystem(
            {
                "/fake/config": "[profile default]\nendpoint_url = https://global-profile.com\n"
            }
        )
        with patch.dict(
            os.environ,
            {"AWS_ENDPOINT_URL_BEDROCK_RUNTIME": "https://service-env.com"},
            clear=True,
        ):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://service-env.com"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_global_env_var_when_no_service_specific(
        self, resolver: EndpointUriResolver
    ):
        with patch.dict(
            os.environ, {"AWS_ENDPOINT_URL": "https://global-env.com"}, clear=True
        ):
            ctx = AsyncSharedConfigContext(
                fs=NullFileSystem(),
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://global-env.com"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_service_env_beats_global_env(self, resolver: EndpointUriResolver):
        with patch.dict(
            os.environ,
            {
                "AWS_ENDPOINT_URL_BEDROCK_RUNTIME": "https://service-env.com",
                "AWS_ENDPOINT_URL": "https://global-env.com",
            },
            clear=True,
        ):
            ctx = AsyncSharedConfigContext(
                fs=NullFileSystem(),
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://service-env.com"

    @pytest.mark.asyncio
    async def test_service_specific_config_file(self, resolver: EndpointUriResolver):
        fs = FakeFileSystem(
            {
                "/fake/config": (
                    "[profile default]\n"
                    "services = my-services\n"
                    "\n"
                    "[services my-services]\n"
                    "bedrock_runtime =\n"
                    "  endpoint_url = https://service-config.com\n"
                )
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://service-config.com"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_global_config_file_fallback(self, resolver: EndpointUriResolver):
        fs = FakeFileSystem(
            {
                "/fake/config": "[profile default]\nendpoint_url = https://global-config.com\n"
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://global-config.com"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_service_config_beats_global_config(
        self, resolver: EndpointUriResolver
    ):
        fs = FakeFileSystem(
            {
                "/fake/config": (
                    "[profile default]\n"
                    "endpoint_url = https://global-config.com\n"
                    "services = my-services\n"
                    "\n"
                    "[services my-services]\n"
                    "bedrock_runtime =\n"
                    "  endpoint_url = https://service-config.com\n"
                )
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://service-config.com"

    @pytest.mark.asyncio
    async def test_env_beats_config_file(self, resolver: EndpointUriResolver):
        fs = FakeFileSystem(
            {
                "/fake/config": (
                    "[profile default]\n"
                    "endpoint_url = https://global-config.com\n"
                    "services = my-services\n"
                    "\n"
                    "[services my-services]\n"
                    "bedrock_runtime =\n"
                    "  endpoint_url = https://service-config.com\n"
                )
            }
        )
        with patch.dict(
            os.environ, {"AWS_ENDPOINT_URL": "https://global-env.com"}, clear=True
        ):
            ctx = AsyncSharedConfigContext(
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://global-env.com"

    @pytest.mark.asyncio
    async def test_returns_unset_when_nothing_found(
        self, resolver: EndpointUriResolver
    ):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(
                fs=NullFileSystem(),
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value is UNSET

    @pytest.mark.asyncio
    async def test_spaced_sdk_id_produces_valid_env_var_name(self):
        """Passing a raw SDK ID with spaces (e.g., 'Bedrock Runtime') should
        still resolve from the correctly normalized env var."""
        resolver = EndpointUriResolver("Bedrock Runtime")
        with patch.dict(
            os.environ,
            {"AWS_ENDPOINT_URL_BEDROCK_RUNTIME": "https://from-env.com"},
            clear=True,
        ):
            ctx = AsyncSharedConfigContext(
                fs=NullFileSystem(),
                config_file_path="/fake/config",
                credentials_file_path="/fake/creds",
            )
            result = await run_program_async(resolver.program(ctx))
            assert result.value == "https://from-env.com"
            assert result.source == ConfigSource.ENV


class TestReprDoesNotLeakSecrets:
    @pytest.mark.asyncio
    async def test_repr_does_not_leak_secrets(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=NullFileSystem(),
                aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
                aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                aws_session_token="FwoGZXIvYXdzEBYaDHqa0AP",
            )

            # Sanity check: the credentials really are populated, so the
            # assertions below are meaningful.
            assert config.aws_access_key_id == "AKIAIOSFODNN7EXAMPLE"

            config_repr = repr(config)
            assert "AKIAIOSFODNN7EXAMPLE" not in config_repr
            assert "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY" not in config_repr
            assert "FwoGZXIvYXdzEBYaDHqa0AP" not in config_repr
            assert "region='us-east-1'" in config_repr

    @pytest.mark.asyncio
    async def test_subclass_repr_does_not_leak_secrets(self):
        """Subclasses declared with repr=False inherit the filtered __repr__.

        This mirrors what codegen emits for service-specific async configs.
        """

        @dataclass(kw_only=True, repr=False, init=False)
        class ServiceConfig(AsyncAwsConfig):
            aws_access_key_id: str | None = None
            aws_secret_access_key: str | None = None
            aws_session_token: str | None = None

        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await ServiceConfig.resolve(
                fs=NullFileSystem(),
                aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
                aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            )

            assert config.aws_access_key_id == "AKIAIOSFODNN7EXAMPLE"

            config_repr = repr(config)
            assert config_repr.startswith("ServiceConfig(")
            assert "AKIAIOSFODNN7EXAMPLE" not in config_repr
            assert "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY" not in config_repr

    @pytest.mark.asyncio
    async def test_repr_does_not_leak_bearer_token(self):
        # The generated `token` field is a reusable secret like an access key.
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await _resolve_bearer_config(token="mF_9.B5f-4.1JqM")
            assert config.token == "mF_9.B5f-4.1JqM"
            assert "mF_9.B5f-4.1JqM" not in repr(config)

    @pytest.mark.asyncio
    async def test_bearer_token_cannot_be_overridden_after_resolution(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await _resolve_bearer_config(token="mF_9.B5f-4.1JqM")
            with pytest.raises(AttributeError, match="token_identity_resolver"):
                config.token = "other"

    @pytest.mark.asyncio
    async def test_repr_does_not_leak_api_key(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await _resolve_api_key_config(api_key="abcdef-123456")
            assert config.api_key == "abcdef-123456"
            assert "abcdef-123456" not in repr(config)

    @pytest.mark.asyncio
    async def test_api_key_cannot_be_overridden_after_resolution(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await _resolve_api_key_config(api_key="abcdef-123456")
            with pytest.raises(AttributeError, match="api_key_identity_resolver"):
                config.api_key = "other"


class TestIncodeStaticCredentialResolution:
    """Credentials must be resolved from a single source — never mixed."""

    @pytest.mark.asyncio
    async def test_no_credentials_when_nothing_set(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.aws_access_key_id is None
            assert config.aws_secret_access_key is None
            assert config.aws_session_token is None
            assert config.source_of("aws_access_key_id") == ConfigSource.DEFAULT

    @pytest.mark.asyncio
    async def test_partial_credential_override_raises_error(self):
        """Overriding only one credential raises an error."""
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            with pytest.raises(
                ConfigValidationError, match="Partial credential override"
            ):
                await AsyncAwsConfig.resolve(
                    fs=NullFileSystem(),
                    config_file_path="/fake/config",
                    credentials_file_path="/fake/credentials",
                    aws_access_key_id="OVERRIDE_KEY",
                )

    @pytest.mark.asyncio
    async def test_credentials_cannot_be_overridden_after_resolution(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=NullFileSystem(),
                aws_access_key_id="AKID",
                aws_secret_access_key="SECRET",
            )
            with pytest.raises(
                AttributeError, match="cannot be modified after resolution"
            ):
                config.aws_access_key_id = "NEW_KEY"

    @pytest.mark.asyncio
    async def test_session_token_only_override_raises_error(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            with pytest.raises(
                ConfigValidationError, match="Partial credential override"
            ):
                await AsyncAwsConfig.resolve(
                    fs=NullFileSystem(),
                    aws_session_token="FRESH_TOKEN",
                )

    @pytest.mark.asyncio
    async def test_key_and_secret_auto_wires_static_resolver(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=NullFileSystem(),
                aws_access_key_id="AKID",
                aws_secret_access_key="SECRET",
            )
            assert config.aws_access_key_id == "AKID"
            assert config.aws_secret_access_key == "SECRET"
            assert config.aws_credentials_identity_resolver is not None
            identity = await config.aws_credentials_identity_resolver.get_identity(
                properties={}
            )
            assert identity.access_key_id == "AKID"
            assert identity.secret_access_key == "SECRET"

    @pytest.mark.asyncio
    async def test_explicit_resolver_not_overwritten(self):
        custom_resolver = AsyncStaticCredentialsResolver()
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(
                fs=NullFileSystem(),
                aws_access_key_id="AKID",
                aws_secret_access_key="SECRET",
                aws_credentials_identity_resolver=custom_resolver,
            )
            assert config.aws_credentials_identity_resolver is custom_resolver

    @pytest.mark.asyncio
    async def test_no_credentials_leaves_resolver_none(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-east-1"}, clear=True):
            config = await AsyncAwsConfig.resolve(fs=NullFileSystem())
            assert config.aws_credentials_identity_resolver is None


class TestResolveSdkUaAppId:
    @pytest.mark.asyncio
    async def test_resolves_from_env(self):
        with patch.dict(os.environ, {"AWS_SDK_UA_APP_ID": "my-app"}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_sdk_ua_app_id(ctx)
            assert result.value == "my-app"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\nsdk_ua_app_id = profile-app\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
            result = await resolve_sdk_ua_app_id(ctx)
            assert result.value == "profile-app"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_returns_unset_when_not_configured(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_sdk_ua_app_id(ctx)
            assert result.value is UNSET


@dataclass(kw_only=True, repr=False, init=False)
class _BearerServiceConfig(AsyncAwsConfig):
    """Mirrors the config codegen emits for services with the httpBearerAuth trait."""

    token: str | None = None
    token_identity_resolver: Any = None

    _FIELDS: ClassVar[dict[str, FieldSpec]] = {
        "token": FieldSpec(default=None),
        "token_identity_resolver": FieldSpec(default=None),
        **AsyncAwsConfig._FIELDS,
    }
    _SHARED_FIELDS: ClassVar[tuple[str, ...]] = (
        *AsyncAwsConfig._SHARED_FIELDS,
        "token_identity_resolver",
    )


async def _resolve_bearer_config(**overrides: Any) -> _BearerServiceConfig:
    # Generated configs widen resolve()'s overrides for their own fields; this
    # stand-in only widens the type.
    widened: Any = overrides
    return await _BearerServiceConfig.resolve(fs=NullFileSystem(), **widened)


@dataclass(kw_only=True, repr=False, init=False)
class _ApiKeyServiceConfig(AsyncAwsConfig):
    """Mirrors the config codegen emits for services with the httpApiKeyAuth trait."""

    api_key: str | None = None
    api_key_identity_resolver: Any = None

    _FIELDS: ClassVar[dict[str, FieldSpec]] = {
        "api_key": FieldSpec(default=None),
        "api_key_identity_resolver": FieldSpec(default=None),
        **AsyncAwsConfig._FIELDS,
    }
    _SHARED_FIELDS: ClassVar[tuple[str, ...]] = (
        *AsyncAwsConfig._SHARED_FIELDS,
        "api_key_identity_resolver",
    )


async def _resolve_api_key_config(**overrides: Any) -> _ApiKeyServiceConfig:
    widened: Any = overrides
    return await _ApiKeyServiceConfig.resolve(fs=NullFileSystem(), **widened)


@dataclass(kw_only=True, repr=False, init=False)
class _ChecksumServiceConfig(AsyncAwsConfig):
    """Mirrors the config codegen emits for services with the httpChecksum trait."""

    request_checksum_calculation: str | None = None
    response_checksum_validation: str | None = None

    _FIELDS: ClassVar[dict[str, FieldSpec]] = {
        "request_checksum_calculation": FieldSpec(
            default="when_supported",
            resolver=resolve_request_checksum_calculation_program,
            validator=validate_request_checksum_calculation,
        ),
        "response_checksum_validation": FieldSpec(
            default="when_supported",
            resolver=resolve_response_checksum_validation_program,
            validator=validate_response_checksum_validation,
        ),
        **AsyncAwsConfig._FIELDS,
    }


class TestResolveResponseChecksumValidation:
    @pytest.mark.asyncio
    async def test_resolves_from_env_in_lowercase(self):
        with patch.dict(
            os.environ,
            {"AWS_RESPONSE_CHECKSUM_VALIDATION": "WHEN_REQUIRED"},
            clear=True,
        ):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_response_checksum_validation(ctx)
            assert result.value == "when_required"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile(self):
        fs = FakeFileSystem(
            {
                "/fake/config": (
                    "[profile default]\nresponse_checksum_validation = When_Required\n"
                )
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
            result = await resolve_response_checksum_validation(ctx)
            assert result.value == "when_required"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_returns_unset_when_not_configured(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_response_checksum_validation(ctx)
            assert result.value is UNSET

    @pytest.mark.asyncio
    async def test_config_defaults_to_when_supported(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = await _ChecksumServiceConfig.resolve(fs=NullFileSystem())
            assert config.response_checksum_validation == "when_supported"
            assert config.source_of("response_checksum_validation") == (
                ConfigSource.DEFAULT
            )

    @pytest.mark.asyncio
    async def test_config_resolves_from_env(self):
        with patch.dict(
            os.environ,
            {
                "AWS_REGION": "us-west-2",
                "AWS_RESPONSE_CHECKSUM_VALIDATION": "when_required",
            },
            clear=True,
        ):
            config = await _ChecksumServiceConfig.resolve(fs=NullFileSystem())
            assert config.response_checksum_validation == "when_required"

    @pytest.mark.asyncio
    async def test_config_requires_lowercase_values_set_in_code(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            overrides: Any = {"response_checksum_validation": "when_required"}
            config = await _ChecksumServiceConfig.resolve(
                fs=NullFileSystem(), **overrides
            )
            assert config.response_checksum_validation == "when_required"

            overrides = {"response_checksum_validation": "WHEN_REQUIRED"}
            with pytest.raises(
                ConfigValidationError,
                match="Invalid value for 'response_checksum_validation'",
            ):
                await _ChecksumServiceConfig.resolve(fs=NullFileSystem(), **overrides)

    @pytest.mark.asyncio
    async def test_base_config_does_not_have_the_setting(self):
        assert "response_checksum_validation" not in AsyncAwsConfig._FIELDS  # pyright: ignore[reportPrivateUsage]

    @pytest.mark.asyncio
    async def test_config_rejects_invalid_value(self):
        with patch.dict(
            os.environ,
            {"AWS_REGION": "us-west-2", "AWS_RESPONSE_CHECKSUM_VALIDATION": "always"},
            clear=True,
        ):
            with pytest.raises(
                ConfigValidationError,
                match="Invalid value for 'response_checksum_validation'",
            ):
                await _ChecksumServiceConfig.resolve(fs=NullFileSystem())


class TestResolveRequestChecksumCalculation:
    @pytest.mark.asyncio
    async def test_resolves_from_env_in_lowercase(self):
        with patch.dict(
            os.environ,
            {"AWS_REQUEST_CHECKSUM_CALCULATION": "WHEN_REQUIRED"},
            clear=True,
        ):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_request_checksum_calculation(ctx)
            assert result.value == "when_required"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile(self):
        fs = FakeFileSystem(
            {
                "/fake/config": (
                    "[profile default]\nrequest_checksum_calculation = When_Required\n"
                )
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
            result = await resolve_request_checksum_calculation(ctx)
            assert result.value == "when_required"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_config_defaults_to_when_supported(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = await _ChecksumServiceConfig.resolve(fs=NullFileSystem())
            assert config.request_checksum_calculation == "when_supported"
            overrides: Any = {"request_checksum_calculation": "when_required"}
            config = await _ChecksumServiceConfig.resolve(
                fs=NullFileSystem(), **overrides
            )
            assert config.request_checksum_calculation == "when_required"


class _SyncFakeFileSystem:
    def __init__(self, files: dict[str, str] | None = None):
        self._files = files or {}

    def read_file(self, path: str) -> str | None:
        return self._files.get(path)


@dataclass(kw_only=True, repr=False, init=False)
class _SyncChecksumServiceConfig(AwsConfig):
    """Mirrors the sync config codegen emits for services with the httpChecksum trait."""

    request_checksum_calculation: str | None = None
    response_checksum_validation: str | None = None

    _FIELDS: ClassVar[dict[str, FieldSpec]] = {
        "request_checksum_calculation": FieldSpec(
            default="when_supported",
            resolver=resolve_request_checksum_calculation_program,
            validator=validate_request_checksum_calculation,
        ),
        "response_checksum_validation": FieldSpec(
            default="when_supported",
            resolver=resolve_response_checksum_validation_program,
            validator=validate_response_checksum_validation,
        ),
        **AwsConfig._FIELDS,
    }


class TestSyncChecksumSettings:
    def test_defaults_to_when_supported(self):
        with patch.dict(os.environ, {"AWS_REGION": "us-west-2"}, clear=True):
            config = _SyncChecksumServiceConfig.resolve(fs=_SyncFakeFileSystem())
            assert config.request_checksum_calculation == "when_supported"
            assert config.response_checksum_validation == "when_supported"

    def test_resolves_from_env_and_profile_in_lowercase(self):
        fs = _SyncFakeFileSystem(
            {
                "/fake/config": (
                    "[profile default]\nresponse_checksum_validation = When_Required\n"
                )
            }
        )
        with patch.dict(
            os.environ,
            {
                "AWS_REGION": "us-west-2",
                "AWS_REQUEST_CHECKSUM_CALCULATION": "WHEN_REQUIRED",
            },
            clear=True,
        ):
            config = _SyncChecksumServiceConfig.resolve(
                fs=fs, config_file_path="/fake/config"
            )
            assert config.request_checksum_calculation == "when_required"
            assert config.response_checksum_validation == "when_required"


class TestResolveEndpointUri:
    @pytest.mark.asyncio
    async def test_resolves_from_env(self):
        with patch.dict(
            os.environ, {"AWS_ENDPOINT_URL": "https://custom.endpoint"}, clear=True
        ):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_endpoint_uri(ctx)
            assert result.value == "https://custom.endpoint"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile(self):
        fs = FakeFileSystem(
            {
                "/fake/config": "[profile default]\nendpoint_url = https://profile.endpoint\n"
            }
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
            result = await resolve_endpoint_uri(ctx)
            assert result.value == "https://profile.endpoint"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_returns_unset_when_not_configured(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_endpoint_uri(ctx)
            assert result.value is UNSET


class TestResolveBool:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("raw,expected", [("true", True), ("FALSE", False)])
    async def test_resolves_from_env(self, raw: str, expected: bool):
        with patch.dict(os.environ, {"AWS_FLAG": raw}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_bool(ctx, env_vars=("AWS_FLAG",))
            assert result.value is expected
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile(self):
        fs = FakeFileSystem({"/fake/config": "[profile default]\nflag = True\n"})
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
            result = await resolve_bool(ctx, profile_keys=("flag",))
            assert result.value is True
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_invalid_value_raises_error(self):
        with patch.dict(os.environ, {"AWS_FLAG": "yes"}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            with pytest.raises(ConfigValidationError, match="'yes' for AWS_FLAG"):
                await resolve_bool(ctx, env_vars=("AWS_FLAG",))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "resolver,env_var,profile_key",
    [
        (resolve_use_fips_endpoint, "AWS_USE_FIPS_ENDPOINT", "use_fips_endpoint"),
        (
            resolve_use_dualstack_endpoint,
            "AWS_USE_DUALSTACK_ENDPOINT",
            "use_dualstack_endpoint",
        ),
        (
            resolve_disable_host_prefix_injection,
            "AWS_DISABLE_HOST_PREFIX_INJECTION",
            "disable_host_prefix_injection",
        ),
    ],
)
async def test_endpoint_flags_read_their_settings(
    resolver: Callable[..., Awaitable[Any]], env_var: str, profile_key: str
):
    fs = FakeFileSystem({"/fake/config": f"[profile default]\n{profile_key} = true\n"})
    with patch.dict(os.environ, {env_var: "false"}, clear=True):
        ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
        assert (await resolver(ctx)).value is False
    with patch.dict(os.environ, {}, clear=True):
        ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
        assert (await resolver(ctx)).value is True


class TestResolveAccountIdEndpointMode:
    @pytest.mark.asyncio
    async def test_resolves_from_env(self):
        with patch.dict(
            os.environ, {"AWS_ACCOUNT_ID_ENDPOINT_MODE": "Disabled"}, clear=True
        ):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_account_id_endpoint_mode(ctx)
            assert result.value == "disabled"
            assert result.source == ConfigSource.ENV

    @pytest.mark.asyncio
    async def test_resolves_from_profile(self):
        fs = FakeFileSystem(
            {"/fake/config": "[profile default]\naccount_id_endpoint_mode = required\n"}
        )
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=fs, config_file_path="/fake/config")
            result = await resolve_account_id_endpoint_mode(ctx)
            assert result.value == "required"
            assert result.source == ConfigSource.PROFILE

    @pytest.mark.asyncio
    async def test_returns_unset_when_not_configured(self):
        with patch.dict(os.environ, {}, clear=True):
            ctx = AsyncSharedConfigContext(fs=NullFileSystem())
            result = await resolve_account_id_endpoint_mode(ctx)
            assert result.value is UNSET


class TestSetattrConverter:
    """A post-resolution field assignment must honor the FieldSpec.converter,
    so `config.field = <class>` coerces the same way an override to resolve()
    would, instead of storing the raw value and failing later in the pipeline.
    """

    def _make_config_class(self):
        from dataclasses import dataclass
        from typing import ClassVar

        from smithy_aws_core.config.types import FieldSpec

        @dataclass(kw_only=True, init=False)
        class _ConverterConfig(AsyncAwsConfig):
            _FIELDS: ClassVar[dict[str, FieldSpec]] = {
                "region": FieldSpec(default=None),
                # int() coerces a class/str into an instance the same way the
                # protocol converter turns a protocol class into an instance.
                "coerced": FieldSpec(default=None, converter=lambda v: int(v)),
            }

        return _ConverterConfig

    def _make_instance(self):
        cls = self._make_config_class()
        return cls._create_instance()  # pyright: ignore[reportPrivateUsage]

    def test_setattr_applies_converter_post_resolution(self):
        instance = self._make_instance()

        instance.coerced = "42"  # type: ignore[attr-defined]

        assert instance.coerced == 42  # type: ignore[attr-defined]

    def test_setattr_passes_through_when_already_converted(self):
        instance = self._make_instance()

        instance.coerced = 7  # type: ignore[attr-defined]

        assert instance.coerced == 7  # type: ignore[attr-defined]

    def test_setattr_leaves_converterless_field_untouched(self):
        instance = self._make_instance()

        instance.region = "us-west-2"

        assert instance.region == "us-west-2"

    def test_setattr_does_not_convert_unset_sentinel(self):
        instance = self._make_instance()

        # An explicit assignment of the UNSET sentinel must bypass the
        # converter (converters assume a real value).
        instance.coerced = UNSET  # type: ignore[attr-defined]

        assert instance.coerced is UNSET  # type: ignore[attr-defined]


@dataclass(kw_only=True, repr=False, init=False)
class _SigV4aServiceConfig(AsyncAwsConfig):
    sigv4a_signing_region_set: list[str] | None = None
    _FIELDS: ClassVar[dict[str, FieldSpec]] = {
        **AsyncAwsConfig._FIELDS,
        "sigv4a_signing_region_set": FieldSpec(
            default=None,
            resolver=resolve_sigv4a_signing_region_set_program,
            validator=validate_sigv4a_signing_region_set,
        ),
    }

    @classmethod
    async def resolve(cls, **overrides: Any) -> Any:
        return await super().resolve(**overrides)


class TestSigV4aSigningRegionSet:
    @pytest.mark.parametrize(
        "environment, profile, code, expected",
        [
            (None, None, None, None),
            ("*", None, None, ["*"]),
            (None, "*", None, ["*"]),
            (None, None, ["*"], ["*"]),
            ("*", "us-west-2", None, ["*"]),
            ("*", None, ["us-west-2"], ["us-west-2"]),
            (None, "*", ["us-west-2"], ["us-west-2"]),
            ("us-west-2, us-east-1", None, None, ["us-west-2", "us-east-1"]),
            (None, "us-west-2,us-east-1", None, ["us-west-2", "us-east-1"]),
            (None, None, ["us-west-2", "us-east-1"], ["us-west-2", "us-east-1"]),
        ],
    )
    async def test_code_then_environment_then_profile(
        self,
        environment: str | None,
        profile: str | None,
        code: list[str] | None,
        expected: list[str] | None,
    ) -> None:
        config_file = "[default]\n"
        if profile is not None:
            config_file += f"sigv4a_signing_region_set = {profile}\n"
        fs = FakeFileSystem({"/fake/config": config_file})
        env = (
            {}
            if environment is None
            else {"AWS_SIGV4A_SIGNING_REGION_SET": environment}
        )
        overrides: dict[str, Any] = {}
        if code is not None:
            overrides["sigv4a_signing_region_set"] = code
        with patch.dict(os.environ, env, clear=True):
            config = await _SigV4aServiceConfig.resolve(
                region="us-west-2",
                fs=fs,
                config_file_path="/fake/config",
                credentials_file_path="/fake/credentials",
                **overrides,
            )
        assert config.sigv4a_signing_region_set == expected

    @pytest.mark.parametrize("value", [[], [""], ["us-west-2", ""], "us-west-2", [1]])
    async def test_invalid_code_value_is_rejected(self, value: Any) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(
                ConfigValidationError, match="sigv4a_signing_region_set"
            ):
                await _SigV4aServiceConfig.resolve(
                    region="us-west-2",
                    fs=NullFileSystem(),
                    sigv4a_signing_region_set=value,
                )

    @pytest.mark.parametrize(
        "value, expected",
        [
            (",", None),
            (" ", None),
            ("us-west-2,", ["us-west-2"]),
            (" , us-west-2,,us-east-1 ", ["us-west-2", "us-east-1"]),
        ],
    )
    async def test_empty_environment_entries_are_dropped(
        self, value: str, expected: list[str] | None
    ) -> None:
        with patch.dict(
            os.environ, {"AWS_SIGV4A_SIGNING_REGION_SET": value}, clear=True
        ):
            config = await _SigV4aServiceConfig.resolve(
                region="us-west-2", fs=NullFileSystem()
            )
        assert config.sigv4a_signing_region_set == expected
