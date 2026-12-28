# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import os
import warnings
from collections.abc import Sequence
from typing import Any

from smithy_core.program import Program, run_program

from .context import SharedConfigContext
from .exceptions import ConfigValidationError
from .merged_config import MergedConfig
from .types import UNSET, ConfigSource, Resolved

__all__ = [
    "EndpointUriResolver",
    "ignores_configured_endpoint_urls",
    "resolve_account_id_endpoint_mode",
    "resolve_account_id_endpoint_mode_program",
    "resolve_auth_scheme_preference",
    "resolve_bool",
    "resolve_bool_program",
    "resolve_defaults_mode",
    "resolve_disable_host_prefix_injection",
    "resolve_disable_host_prefix_injection_program",
    "resolve_disable_request_compression",
    "resolve_disable_request_compression_program",
    "resolve_endpoint_uri",
    "resolve_ignore_configured_endpoint_urls",
    "resolve_max_attempts",
    "resolve_region",
    "resolve_request_checksum_calculation",
    "resolve_request_checksum_calculation_program",
    "resolve_request_min_compression_size_bytes",
    "resolve_request_min_compression_size_bytes_program",
    "resolve_response_checksum_validation",
    "resolve_response_checksum_validation_program",
    "resolve_retry_mode",
    "resolve_sdk_ua_app_id",
    "resolve_sigv4a_signing_region_set",
    "resolve_sigv4a_signing_region_set_program",
    "resolve_use_dualstack_endpoint",
    "resolve_use_dualstack_endpoint_program",
    "resolve_use_fips_endpoint",
    "resolve_use_fips_endpoint_program",
]


def resolve_region(ctx: SharedConfigContext) -> Resolved[str | None]:
    """Resolve the AWS region from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved region value with source.
    """
    return run_program(_region(ctx))


def resolve_auth_scheme_preference(
    ctx: SharedConfigContext,
) -> Resolved[list[str] | None]:
    """Resolve the auth scheme preference from the environment or config file."""
    return run_program(_auth_scheme_preference(ctx))


def resolve_ignore_configured_endpoint_urls(
    ctx: SharedConfigContext,
) -> Resolved[bool | None]:
    """Resolve whether to ignore endpoint URLs set in the environment and config files."""
    return run_program(_ignore_configured_endpoint_urls(ctx))


def resolve_defaults_mode(ctx: SharedConfigContext) -> Resolved[str | None]:
    """Resolve the defaults mode, lowercased, from the environment or config file."""
    return run_program(_defaults_mode(ctx))


def resolve_retry_mode(ctx: SharedConfigContext) -> Resolved[str | None]:
    """Resolve the AWS retry mode from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved retry mode value with source.
    """
    return run_program(_retry_mode(ctx))


def resolve_max_attempts(ctx: SharedConfigContext) -> Resolved[int | None]:
    """Resolve the maximum number of retry attempts from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved max attempts value with source.
    """
    return run_program(_max_attempts(ctx))


def resolve_disable_request_compression(
    ctx: SharedConfigContext,
) -> Resolved[bool]:
    """Resolve the request compression switch from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved switch value with source.
    """
    return run_program(resolve_disable_request_compression_program(ctx))


def resolve_request_min_compression_size_bytes(
    ctx: SharedConfigContext,
) -> Resolved[int | None]:
    """Resolve the request compression threshold from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved threshold value with source.
    """
    return run_program(resolve_request_min_compression_size_bytes_program(ctx))


def resolve_endpoint_uri(ctx: SharedConfigContext) -> Resolved[str | None]:
    """Resolve the endpoint URI from global environment or config file.

    For service-specific resolution, use EndpointUriResolver().

    :param ctx: The shared resolution context.
    :returns: Resolved endpoint URI value with source.
    """
    return run_program(_endpoint_uri(ctx))


def resolve_sdk_ua_app_id(ctx: SharedConfigContext) -> Resolved[str | None]:
    """Resolve the SDK user-agent app ID from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved app ID value with source.
    """
    return run_program(_sdk_ua_app_id(ctx))


def resolve_bool(
    ctx: SharedConfigContext,
    *,
    env_vars: Sequence[str] = (),
    profile_keys: Sequence[str] = (),
) -> Resolved[bool | None]:
    """Resolve a boolean value from the environment, then the shared config file.

    :param ctx: The shared resolution context.
    :param env_vars: Environment variable names to check, in order.
    :param profile_keys: Config file profile keys to check, in order.
    :returns: Resolved bool value with source, or Resolved(value=UNSET) if not found.
    """
    return run_program(
        resolve_bool_program(ctx, env_vars=env_vars, profile_keys=profile_keys)
    )


def resolve_use_fips_endpoint(ctx: SharedConfigContext) -> Resolved[bool | None]:
    """Resolve whether to use FIPS endpoints from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved use FIPS endpoint value with source.
    """
    return run_program(resolve_use_fips_endpoint_program(ctx))


def resolve_use_dualstack_endpoint(ctx: SharedConfigContext) -> Resolved[bool | None]:
    """Resolve whether to use dual-stack endpoints from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved use dual-stack endpoint value with source.
    """
    return run_program(resolve_use_dualstack_endpoint_program(ctx))


def resolve_disable_host_prefix_injection(
    ctx: SharedConfigContext,
) -> Resolved[bool | None]:
    """Resolve whether to skip host prefixes from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved disable host prefix injection value with source.
    """
    return run_program(resolve_disable_host_prefix_injection_program(ctx))


def resolve_account_id_endpoint_mode(ctx: SharedConfigContext) -> Resolved[str | None]:
    """Resolve the account ID endpoint mode from environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved account ID endpoint mode value with source.
    """
    return run_program(resolve_account_id_endpoint_mode_program(ctx))


def resolve_sigv4a_signing_region_set(
    ctx: SharedConfigContext,
) -> Resolved[list[str] | None]:
    """Resolve the SigV4a signing region set from the environment or config file.

    :param ctx: The shared resolution context.
    :returns: Resolved region set with source.
    """
    return run_program(resolve_sigv4a_signing_region_set_program(ctx))


def resolve_request_checksum_calculation(
    ctx: SharedConfigContext,
) -> Resolved[str | None]:
    """Resolve when request checksums are calculated from environment or config file.

    Values are case-insensitive and are returned in lowercase.

    :param ctx: The shared resolution context.
    :returns: Resolved value with source.
    """
    return run_program(resolve_request_checksum_calculation_program(ctx))


def resolve_response_checksum_validation(
    ctx: SharedConfigContext,
) -> Resolved[str | None]:
    """Resolve when response checksums are validated from environment or config file.

    Values are case-insensitive and are returned in lowercase.

    :param ctx: The shared resolution context.
    :returns: Resolved value with source.
    """
    return run_program(resolve_response_checksum_validation_program(ctx))


def resolve_bool_program(
    ctx: Any,
    *,
    env_vars: Sequence[str] = (),
    profile_keys: Sequence[str] = (),
) -> Program[Resolved[bool | None]]:
    """Resolve a boolean value as a program, so sync and async configs share it.

    Accepts ``true`` and ``false`` in any case. Generated clients use it to resolve
    their service-specific boolean fields.

    :param ctx: The shared resolution context, sync or async.
    :param env_vars: Environment variable names to check, in order.
    :param profile_keys: Config file profile keys to check, in order.
    """
    found = yield from _lookup(ctx, env_vars, profile_keys)
    if found is None:
        return Resolved(value=UNSET, source=ConfigSource.DEFAULT)  # type: ignore[arg-type]
    value, name, source = found
    match value.lower():
        case "true":
            return Resolved(value=True, source=source)
        case "false":
            return Resolved(value=False, source=source)
        case _:
            raise ConfigValidationError(
                f"Invalid boolean value {value!r} for {name}. Expected true or false."
            )


def resolve_use_fips_endpoint_program(ctx: Any) -> Program[Resolved[bool | None]]:
    """Resolve whether to use FIPS endpoints as a program.

    :param ctx: The shared resolution context, sync or async.
    """
    return (
        yield from resolve_bool_program(
            ctx,
            env_vars=("AWS_USE_FIPS_ENDPOINT",),
            profile_keys=("use_fips_endpoint",),
        )
    )


def resolve_use_dualstack_endpoint_program(
    ctx: Any,
) -> Program[Resolved[bool | None]]:
    """Resolve whether to use dual-stack endpoints as a program.

    :param ctx: The shared resolution context, sync or async.
    """
    return (
        yield from resolve_bool_program(
            ctx,
            env_vars=("AWS_USE_DUALSTACK_ENDPOINT",),
            profile_keys=("use_dualstack_endpoint",),
        )
    )


def resolve_disable_host_prefix_injection_program(
    ctx: Any,
) -> Program[Resolved[bool | None]]:
    """Resolve whether to skip host prefixes as a program.

    :param ctx: The shared resolution context, sync or async.
    """
    return (
        yield from resolve_bool_program(
            ctx,
            env_vars=("AWS_DISABLE_HOST_PREFIX_INJECTION",),
            profile_keys=("disable_host_prefix_injection",),
        )
    )


def resolve_account_id_endpoint_mode_program(
    ctx: Any,
) -> Program[Resolved[str | None]]:
    """Resolve the account ID endpoint mode as a program, lowercasing the value.

    :param ctx: The shared resolution context, sync or async.
    """
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_ACCOUNT_ID_ENDPOINT_MODE",),
        profile_keys=("account_id_endpoint_mode",),
    )
    if result.value is UNSET:
        return result
    return Resolved(value=result.value.lower(), source=result.source)


def resolve_sigv4a_signing_region_set_program(
    ctx: Any,
) -> Program[Resolved[list[str] | None]]:
    """Resolve the SigV4a signing region set as a program.

    The value is a comma-separated list of regions. The space around each is
    removed and empty entries are dropped. A value with no regions leaves the
    region set unset.

    :param ctx: The shared resolution context, sync or async.
    """
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_SIGV4A_SIGNING_REGION_SET",),
        profile_keys=("sigv4a_signing_region_set",),
    )
    if result.value is UNSET:
        return result  # type: ignore[return-value]
    stripped = (region.strip() for region in result.value.split(","))
    regions = [region for region in stripped if region]
    return Resolved(value=regions or None, source=result.source)


def resolve_request_checksum_calculation_program(
    ctx: Any,
) -> Program[Resolved[str | None]]:
    """Resolve when request checksums are calculated as a program, lowercasing it.

    :param ctx: The shared resolution context, sync or async.
    """
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_REQUEST_CHECKSUM_CALCULATION",),
        profile_keys=("request_checksum_calculation",),
    )
    if result.value is UNSET:
        return result
    return Resolved(value=result.value.lower(), source=result.source)


def resolve_response_checksum_validation_program(
    ctx: Any,
) -> Program[Resolved[str | None]]:
    """Resolve when response checksums are validated as a program, lowercasing it.

    :param ctx: The shared resolution context, sync or async.
    """
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_RESPONSE_CHECKSUM_VALIDATION",),
        profile_keys=("response_checksum_validation",),
    )
    if result.value is UNSET:
        return result
    return Resolved(value=result.value.lower(), source=result.source)


class EndpointUriResolver:
    """Service-aware endpoint URI resolver.

    Resolution order (first match wins):
    1. Service-specific env var (AWS_ENDPOINT_URL_<SERVICE_ID>)
    2. Global env var (AWS_ENDPOINT_URL)
    3. Service-specific config file (services section -> service_id -> endpoint_url)
    4. Global config file (profile -> endpoint_url)
    """

    def __init__(self, service_id: str):
        """Initialize with a service identifier.

        :param service_id: The service identifier (e.g., "bedrock_runtime").
            Used to construct the service-specific env var and config lookup key.
        """
        self._service_env_var = (
            f"AWS_ENDPOINT_URL_{service_id.replace(' ', '_').replace('-', '_').upper()}"
        )

        self._service_key = service_id.replace(" ", "_").replace("-", "_").lower()

    def __call__(self, ctx: SharedConfigContext) -> Resolved[str | None]:
        """Resolve the endpoint URI from all sources.

        :param ctx: The shared resolution context.
        :returns: Resolved endpoint URI value with source.
        """
        return run_program(self.program(ctx))

    def program(self, ctx: Any) -> Program[Resolved[str | None]]:
        """Resolve the endpoint URI as a program, so sync and async configs share it.

        :param ctx: The shared resolution context.
        """
        value = os.environ.get(self._service_env_var)
        if value:
            return Resolved(value=value, source=ConfigSource.ENV)

        value = os.environ.get("AWS_ENDPOINT_URL")
        if value:
            return Resolved(value=value, source=ConfigSource.ENV)

        config_file: MergedConfig = yield ctx.parsed_profiles
        value = config_file.get_service_config(
            ctx.profile_name, self._service_key, "endpoint_url"
        )
        if value:
            return Resolved(value=value, source=ConfigSource.PROFILE)

        value = config_file.get(ctx.profile_name, "endpoint_url")
        if value:
            return Resolved(value=value, source=ConfigSource.PROFILE)

        return Resolved(value=UNSET, source=ConfigSource.DEFAULT)  # type: ignore[arg-type]


def resolve_disable_request_compression_program(ctx: Any) -> Program[Resolved[bool]]:
    """Resolve the compression switch independently of sync or async execution.

    :param ctx: The shared resolution context.
    :returns: A program yielding the resolved switch value with its source.
    """
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_DISABLE_REQUEST_COMPRESSION",),
        profile_keys=("disable_request_compression",),
    )
    if result.value is UNSET:
        return Resolved(value=UNSET, source=result.source)  # type: ignore[arg-type]
    # The SEP requires case-sensitive "true" or "false".
    value = str(result.value)
    if value not in ("true", "false"):
        raise ConfigValidationError("disable_request_compression must be true or false")
    return Resolved(value=value == "true", source=result.source)


def resolve_request_min_compression_size_bytes_program(
    ctx: Any,
) -> Program[Resolved[int | None]]:
    """Resolve the compression threshold independently of sync or async execution.

    :param ctx: The shared resolution context.
    :returns: A program yielding the resolved threshold value with its source.
    """
    return (
        yield from _resolve_int(
            ctx,
            env_vars=("AWS_REQUEST_MIN_COMPRESSION_SIZE_BYTES",),
            profile_keys=("request_min_compression_size_bytes",),
        )
    )


def ignores_configured_endpoint_urls(config: Any) -> bool:
    """Whether a config ignores endpoint URLs set in the environment and config files."""
    return config.ignore_configured_endpoint_urls is True


def _resolve_str(
    ctx: Any,
    *,
    env_vars: Sequence[str] = (),
    profile_keys: Sequence[str] = (),
) -> Program[Resolved[str]]:
    """Resolve a string value by checking providers in priority order.

    Priority: env vars (first match) > config file (profile keys, first match) > unresolved.

    :param ctx: The shared resolution context.
    :param env_vars: Environment variable names to check, in order.
    :param profile_keys: Config file profile keys to check, in order.
    :returns: Resolved value with source, or Resolved(value=UNSET) if not found.
    """
    found = yield from _lookup(ctx, env_vars, profile_keys)
    if found is None:
        return Resolved(value=UNSET, source=ConfigSource.DEFAULT)  # type: ignore[arg-type]
    value, _, source = found
    return Resolved(value=value, source=source)


def _lookup(
    ctx: Any,
    env_vars: Sequence[str],
    profile_keys: Sequence[str],
) -> Program[tuple[str, str, ConfigSource] | None]:
    """Find the first set value: env vars first, then config file profile keys.

    :returns: The value, the env var or profile key it was read from, and its source,
        or None if none is set.
    """
    for var_name in env_vars:
        value: str | None = os.environ.get(var_name)
        if value:
            return value, var_name, ConfigSource.ENV

    if profile_keys:
        config_file: MergedConfig = yield ctx.parsed_profiles
        for key in profile_keys:
            value = config_file.get(ctx.profile_name, key)
            if value:
                return value, key, ConfigSource.PROFILE

    return None


def _resolve_int(
    ctx: Any,
    *,
    env_vars: Sequence[str] = (),
    profile_keys: Sequence[str] = (),
) -> Program[Resolved[int | None]]:
    """Resolve an integer value by checking providers in priority order.

    :returns: Resolved int value with source, or Resolved(value=UNSET) if not found.
    """
    result = yield from _resolve_str(ctx, env_vars=env_vars, profile_keys=profile_keys)
    if result.value is UNSET:
        return Resolved(value=UNSET, source=ConfigSource.DEFAULT)  # type: ignore[arg-type]
    try:
        return Resolved(value=int(result.value), source=result.source)
    except (ValueError, TypeError) as e:
        raise ConfigValidationError(
            f"Invalid integer value {result.value!r} for config key. "
            "Expected a valid integer."
        ) from e


def _region(ctx: Any) -> Program[Resolved[str | None]]:
    return (
        yield from _resolve_str(
            ctx,
            env_vars=("AWS_REGION", "AWS_DEFAULT_REGION"),
            profile_keys=("region",),
        )
    )


def _retry_mode(ctx: Any) -> Program[Resolved[str | None]]:
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_RETRY_MODE",),
        profile_keys=("retry_mode",),
    )
    if result.value is UNSET:
        return result
    result = Resolved(value=result.value.lower(), source=result.source)

    if result.value == "legacy":
        warnings.warn(
            "'legacy' retry mode is not supported, using 'standard' instead.",
            UserWarning,
            stacklevel=2,
        )
        return Resolved(value="standard", source=result.source)
    return result


def _defaults_mode(ctx: Any) -> Program[Resolved[str | None]]:
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_DEFAULTS_MODE",),
        profile_keys=("defaults_mode",),
    )
    if result.value is UNSET:
        return result
    return Resolved(value=result.value.lower(), source=result.source)


def _max_attempts(ctx: Any) -> Program[Resolved[int | None]]:
    return (
        yield from _resolve_int(
            ctx,
            env_vars=("AWS_MAX_ATTEMPTS",),
            profile_keys=("max_attempts",),
        )
    )


def _ignore_configured_endpoint_urls(ctx: Any) -> Program[Resolved[bool | None]]:
    return (
        yield from resolve_bool_program(
            ctx,
            env_vars=("AWS_IGNORE_CONFIGURED_ENDPOINT_URLS",),
            profile_keys=("ignore_configured_endpoint_urls",),
        )
    )


def _auth_scheme_names(names: list[str]) -> list[str]:
    # Spaces and tabs between names are ignored, including inside a name.
    stripped = (name.replace(" ", "").replace("\t", "") for name in names)
    return [name for name in stripped if name]


def _auth_scheme_preference(ctx: Any) -> Program[Resolved[list[str] | None]]:
    result = yield from _resolve_str(
        ctx,
        env_vars=("AWS_AUTH_SCHEME_PREFERENCE",),
        profile_keys=("auth_scheme_preference",),
    )
    if result.value is UNSET:
        return result  # type: ignore[return-value]
    names = _auth_scheme_names(result.value.split(","))
    return Resolved(value=names, source=result.source)


def _endpoint_uri(ctx: Any) -> Program[Resolved[str | None]]:
    return (
        yield from _resolve_str(
            ctx,
            env_vars=("AWS_ENDPOINT_URL",),
            profile_keys=("endpoint_url",),
        )
    )


def _sdk_ua_app_id(ctx: Any) -> Program[Resolved[str | None]]:
    return (
        yield from _resolve_str(
            ctx,
            env_vars=("AWS_SDK_UA_APP_ID",),
            profile_keys=("sdk_ua_app_id",),
        )
    )
