# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import os
import sys
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field, fields
from inspect import isgenerator
from typing import TYPE_CHECKING, Any, ClassVar, Self, TypedDict, Unpack, cast

from smithy_core.program import Program, run_program
from smithy_core.retries import RetryStrategyOptions, RetryStrategyType

if TYPE_CHECKING:
    from smithy_core.interfaces import ClientTransport, URI
    from smithy_core.interfaces.identity import IdentityResolver
    from smithy_core.interfaces.retries import RetryStrategy
    from smithy_http.interfaces import HTTPClientConfiguration, HTTPRequestConfiguration

    from smithy_aws_core.identity.components import (
        AWSCredentialsIdentity,
        AWSIdentityProperties,
    )

    type _Transport = ClientTransport[Any, Any]
    type _CredentialsResolver = IdentityResolver[
        AWSCredentialsIdentity, AWSIdentityProperties
    ]

from ._defaults_mode import DEFAULTS
from .context import SharedConfigContext
from .exceptions import ConfigError, ConfigValidationError
from .filesystem import FileSystem
from .resolvers import (
    _auth_scheme_names,  # pyright: ignore[reportPrivateUsage]
    _auth_scheme_preference,  # pyright: ignore[reportPrivateUsage]
    _defaults_mode,  # pyright: ignore[reportPrivateUsage]
    _endpoint_uri,  # pyright: ignore[reportPrivateUsage]
    _ignore_configured_endpoint_urls,  # pyright: ignore[reportPrivateUsage]
    _max_attempts,  # pyright: ignore[reportPrivateUsage]
    _region,  # pyright: ignore[reportPrivateUsage]
    _resolve_str,  # pyright: ignore[reportPrivateUsage]
    _retry_mode,  # pyright: ignore[reportPrivateUsage]
    _sdk_ua_app_id,  # pyright: ignore[reportPrivateUsage]
    ignores_configured_endpoint_urls,
)
from .types import UNSET, ConfigSource, FieldSpec, Resolved
from .validators import (
    validate_auth_scheme_preference,
    validate_connect_timeout,
    validate_defaults_mode,
    validate_ignore_configured_endpoint_urls,
    validate_max_attempts,
    validate_profile,
    validate_region,
    validate_retry_mode,
    validate_sdk_ua_app_id,
)

__all__ = [
    "AwsConfig",
    "AwsConfigOverrides",
    "http_client_config",
]

_CREDENTIAL_FIELDS = ("aws_access_key_id", "aws_secret_access_key", "aws_session_token")
"""The SigV4 credential fields, which must be overridden together."""

_SECRET_FIELDS = (*_CREDENTIAL_FIELDS, "token", "api_key")
"""Fields holding secrets: hidden from ``repr`` and frozen after resolution.

``token`` and ``api_key`` are generated onto the configs of services with
``httpBearerAuth`` and ``httpApiKeyAuth``.
"""

_SECRET_RESOLVERS = {
    "token": "token_identity_resolver",
    "api_key": "api_key_identity_resolver",
}
"""The identity resolver field that supplies each non-SigV4 secret dynamically."""


_BASE_FIELDS: dict[str, FieldSpec] = {
    "region": FieldSpec(
        default=None,
        resolver=_region,
        validator=validate_region,
    ),
    # Before the fields whose defaults it sets, and after region, which auto reads.
    "defaults_mode": FieldSpec(
        default="standard",
        resolver=_defaults_mode,
        validator=validate_defaults_mode,
        converter=lambda value: value.lower() if isinstance(value, str) else value,
    ),
    "retry_mode": FieldSpec(
        default_from=lambda config: _mode_default(
            config, "retry_mode", RetryStrategyOptions.retry_mode
        ),
        resolver=_retry_mode,
        validator=validate_retry_mode,
    ),
    "max_attempts": FieldSpec(
        default=RetryStrategyOptions.max_attempts,
        resolver=_max_attempts,
        validator=validate_max_attempts,
    ),
    # Before endpoint_uri, whose resolver it skips.
    "ignore_configured_endpoint_urls": FieldSpec(
        default=False,
        resolver=_ignore_configured_endpoint_urls,
        validator=validate_ignore_configured_endpoint_urls,
    ),
    "endpoint_uri": FieldSpec(
        default=None,
        resolver=_endpoint_uri,
        skip_resolver=ignores_configured_endpoint_urls,
    ),
    "auth_scheme_preference": FieldSpec(
        default=None,
        resolver=_auth_scheme_preference,
        validator=validate_auth_scheme_preference,
        converter=lambda value: _normalize_auth_scheme_preference(value),
    ),
    "aws_access_key_id": FieldSpec(
        default=None,
    ),
    "aws_secret_access_key": FieldSpec(
        default=None,
    ),
    "aws_session_token": FieldSpec(
        default=None,
    ),
    "aws_credentials_identity_resolver": FieldSpec(
        default=None,
    ),
    "sdk_ua_app_id": FieldSpec(
        default=None,
        resolver=_sdk_ua_app_id,
        validator=validate_sdk_ua_app_id,
    ),
    "user_agent_extra": FieldSpec(
        default=None,
    ),
    "interceptors": FieldSpec(
        default_factory=list,
    ),
    "connect_timeout": FieldSpec(
        default_from=lambda config: _mode_default(config, "connect_timeout", None),
        validator=validate_connect_timeout,
    ),
    "http_request_config": FieldSpec(
        default=None,
    ),
    "transport": FieldSpec(
        default=None,
    ),
    "retry_strategy": FieldSpec(
        default=None,
    ),
}


class _AwsConfigBase:
    """Config resolution logic shared by the sync and async AWS configs."""

    _FIELDS: ClassVar[dict[str, FieldSpec]]
    _RESOLVE_PREFIX: ClassVar[str] = ""
    _SHARED_FIELDS: ClassVar[tuple[str, ...]] = (
        "aws_credentials_identity_resolver",
        "transport",
        "retry_strategy",
    )
    """Fields a deep copy shares by identity instead of copying.

    These hold network clients, locks and shared caches. Generated configs
    extend the tuple with the identity resolvers their auth schemes add.
    """

    _ctx: Any
    _sources: dict[str, ConfigSource]
    _mode_defaults: Mapping[str, Any] | None
    region: Any
    defaults_mode: Any
    aws_credentials_identity_resolver: Any
    transport: Any
    retry_strategy: Any

    def __repr__(self) -> str:
        """Render the config without exposing credential material.

        Defined on the base class so that every subclass inherits the
        filtering, rather than relying on each subclass to mark its own
        credential fields ``repr=False``. Subclasses must be declared with
        ``@dataclass(repr=False)`` so they inherit this instead of generating
        their own ``__repr__``.
        """
        rendered = ", ".join(
            f"{f.name}={getattr(self, f.name)!r}"
            for f in fields(cast(Any, self))
            if f.repr and f.name not in _SECRET_FIELDS
        )
        return f"{type(self).__name__}({rendered})"

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Block direct construction without advertising config fields as parameters."""
        raise ConfigError(
            f"{type(self).__name__} cannot be constructed directly. "
            f"Use `{self._RESOLVE_PREFIX}{type(self).__name__}.resolve(...)` instead."
        )

    def __setattr__(self, name: str, value: Any) -> None:
        """Guard and track config fields set after resolution.

        Rejects unknown field names, blocks credential mutation, validates the
        new value, and records the field as an override so ``source_of()``
        stays accurate when plugins customize a config per request.
        """
        # Reject unknown fields
        if not name.startswith("_") and name not in self.__class__._FIELDS:
            raise AttributeError(
                f"'{type(self).__name__}' has no config field '{name}'"
            )

        # Apply the field's converter so a post-resolution assignment coerces
        # the same way an override passed to resolve() does.
        spec = self.__class__._FIELDS.get(name)
        if spec is not None and spec.converter is not None and value is not UNSET:
            value = spec.converter(value)

        # Block override for secrets after resolution
        if (
            name in _SECRET_FIELDS
            and hasattr(self, "_sources")
            and name in self._sources
        ):
            resolver = _SECRET_RESOLVERS.get(name, "aws_credentials_identity_resolver")
            raise AttributeError(
                f"'{name}' cannot be modified after resolution. Pass it to "
                f"`{self._RESOLVE_PREFIX}{type(self).__name__}.resolve(...)`, or set "
                f"'{resolver}' to supply it dynamically."
            )

        # Mark as override only if the field is in _FIELDS and was already resolved
        if spec is not None and hasattr(self, "_sources") and name in self._sources:
            if spec.validator is not None:
                spec.validator(value)
            self._sources[name] = ConfigSource.OVERRIDE
        super().__setattr__(name, value)

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        """Deep-copy the config while sharing resources that must not be duplicated."""
        for name in self._SHARED_FIELDS:
            if (shared := getattr(self, name, None)) is not None:
                memo[id(shared)] = shared
        new = self._create_instance()
        memo[id(self)] = new
        for f in fields(cast(Any, self)):
            object.__setattr__(new, f.name, deepcopy(getattr(self, f.name), memo))
        return new

    def source_of(self, field_name: str) -> ConfigSource | None:
        """Get the source that provided a field's value.

        :param field_name: The config field name.
        :returns: The ConfigSource, or None if not tracked.
        """
        return self._sources.get(field_name)

    @classmethod
    def _new_context(cls, **kwargs: Any) -> Any:
        raise NotImplementedError

    def _static_credentials_resolver(self, identity: "AWSCredentialsIdentity") -> Any:
        raise NotImplementedError

    @classmethod
    def _resolve_program(
        cls,
        *,
        profile: str | None,
        fs: Any,
        config_file_path: str | None,
        credentials_file_path: str | None,
        overrides: Mapping[str, object],
    ) -> Program[Self]:
        ctx = cls._new_context(
            profile_name=profile,
            fs=fs,
            config_file_path=config_file_path,
            credentials_file_path=credentials_file_path,
        )

        # Fail fast on a bad profile when one was provided (not the default)
        profile_source = ctx.profile_source
        if profile_source is not ConfigSource.DEFAULT:
            config_file = yield ctx.parsed_profiles
            validate_profile(ctx.profile_name, config_file.profiles, profile_source)

        # Create the instance without calling the blocked constructor
        instance = cls._create_instance()
        instance._ctx = ctx

        # Resolve each field
        yield from instance._resolve_fields(dict(overrides))

        return instance

    @classmethod
    def _create_instance(cls) -> Self:
        """Create an instance that bypasses construction blocking."""
        instance = object.__new__(cls)
        object.__setattr__(instance, "_sources", {})
        object.__setattr__(instance, "_ctx", None)
        object.__setattr__(instance, "_mode_defaults", None)
        for field_name in cls._FIELDS:
            object.__setattr__(instance, field_name, UNSET)
        return instance

    def _resolve_fields(self, overrides: dict[str, Any]) -> Program[None]:
        """Run the resolution pipeline for all fields."""
        unknown = set(overrides) - set(self._FIELDS)
        if unknown:
            raise ConfigValidationError(
                f"Unknown config field(s): {sorted(unknown)}. "
                f"Valid fields are: {sorted(self._FIELDS)}"
            )

        # Validate credential overrides and auto-wire the identity resolver
        # before the field loop, so the loop sees the resolver as an override.
        self._resolve_credentials(overrides)

        for field_name, spec in self._FIELDS.items():
            # check for overrides first
            if field_name in overrides:
                value = overrides[field_name]
                if spec.converter is not None:
                    value = spec.converter(value)
                setattr(self, field_name, value)
                self._sources[field_name] = ConfigSource.OVERRIDE
            # check in resolver
            elif spec.resolver is not None and not (
                spec.skip_resolver is not None and spec.skip_resolver(self)
            ):
                result: Resolved[Any] = yield from _run_resolver(
                    spec.resolver, self._ctx
                )
                if result.value is not UNSET:
                    setattr(self, field_name, result.value)
                    self._sources[field_name] = result.source
                else:
                    # If resolver returned UNSET, fall back to default
                    yield from self._apply_default(field_name, spec)

            else:
                # No resolver, use default directly
                yield from self._apply_default(field_name, spec)

            # Run validator for all sources
            if spec.validator is not None:
                spec.validator(getattr(self, field_name))

    def _apply_default(self, field_name: str, spec: FieldSpec) -> Program[None]:
        """Apply the default value for a field."""
        if spec.default_from is not None:
            value = spec.default_from(self)
            if isgenerator(value):
                value = yield from cast(Program[Any], value)
        elif spec.default_factory is not None:
            value = spec.default_factory()
        else:
            value = spec.default
        setattr(self, field_name, value)
        self._sources[field_name] = ConfigSource.DEFAULT

    def _defaults_mode_values(self) -> Program[Mapping[str, Any]]:
        """The defaults of the config's defaults mode, detecting ``auto`` once."""
        if self._mode_defaults is None:
            mode = self.defaults_mode
            if mode == "auto":
                mode = yield from _detect_defaults_mode(self.region, self._ctx)
            self._mode_defaults = DEFAULTS.get(mode, {})
        return self._mode_defaults

    def _resolve_credentials(self, overrides: dict[str, Any]) -> None:
        """Validate in-code credentials and auto-wire StaticCredentialsResolver.

        Rules:
        - If both aws_access_key_id and aws_secret_access_key are overridden,
          auto-set aws_credentials_identity_resolver to a
          StaticCredentialsResolver (unless the caller already provided one).
          Only the overridden values are used, so a session token present in a
          profile is not picked up here.
        - If credentials are overridden but the key/secret pair is incomplete,
          raise ConfigValidationError.
        - If no credential is overridden,  credentials are resolved from the
         remaining sources.
        """

        required = {"aws_access_key_id", "aws_secret_access_key"}

        cred_overrides = {f for f in _CREDENTIAL_FIELDS if f in overrides}

        if not cred_overrides:
            return

        if not required <= cred_overrides:
            raise ConfigValidationError(
                f"Partial credential override: {sorted(cred_overrides)}. "
                "Both 'aws_access_key_id' and 'aws_secret_access_key' must be "
                "provided together when overriding credentials."
            )

        # Auto-wire StaticCredentialsResolver if user didn't provide one
        if overrides.get("aws_credentials_identity_resolver") is None:
            # Lazy import to avoid circular dependency
            from smithy_aws_core.identity.components import AWSCredentialsIdentity

            identity = AWSCredentialsIdentity(
                access_key_id=overrides["aws_access_key_id"],
                secret_access_key=overrides["aws_secret_access_key"],
                session_token=overrides.get("aws_session_token"),
            )
            overrides["aws_credentials_identity_resolver"] = (
                self._static_credentials_resolver(identity)
            )


class _AwsConfigOverridesBase[TTransport, TCredentialsResolver](TypedDict, total=False):
    """Common keyword overrides accepted by AWS config resolution."""

    region: str | None
    defaults_mode: str | None
    retry_mode: RetryStrategyType | None
    max_attempts: int | None
    ignore_configured_endpoint_urls: bool
    endpoint_uri: "str | URI | None"
    auth_scheme_preference: list[str] | None
    aws_access_key_id: str | None
    aws_secret_access_key: str | None
    aws_session_token: str | None
    aws_credentials_identity_resolver: TCredentialsResolver | None
    sdk_ua_app_id: str | None
    user_agent_extra: str | None
    interceptors: list[Any]
    connect_timeout: float | None
    http_request_config: "HTTPRequestConfiguration | None"
    transport: TTransport | None
    retry_strategy: "RetryStrategy | RetryStrategyOptions | None"


class AwsConfigOverrides(
    _AwsConfigOverridesBase[
        "_Transport",
        "_CredentialsResolver",
    ],
    total=False,
):
    """Common keyword overrides accepted by synchronous AWS config resolution."""


@dataclass(kw_only=True, init=False, repr=False)
class _AwsConfigFields[TTransport, TCredentialsResolver, TContext](_AwsConfigBase):
    """The fields shared by the sync and async AWS configs."""

    region: str | None = None
    """The AWS region to connect to.
    """

    defaults_mode: str = "standard"
    """The set of defaults to apply to fields that aren't set.

    One of ``standard``, ``in-region``, ``cross-region``, ``mobile``, ``auto`` or
    ``legacy``. ``auto`` picks one of the others from the environment the client
    runs in, which can query the EC2 instance metadata service. ``legacy`` keeps
    each field's own default. The defaults of a mode can change between SDK
    versions.
    """

    retry_mode: RetryStrategyType | None = None
    """The retry mode to use. Accepted overrides are ``standard`` and ``adaptive``.

    ``legacy`` is rejected when set here; when it comes from the environment or a
    config file it warns and falls back to ``standard``.
    """

    max_attempts: int | None = None
    """The maximum number of attempts to make per request, including the initial
    attempt. Must be an integer of at least 1."""

    ignore_configured_endpoint_urls: bool = False
    """Whether to ignore endpoint URLs set in the environment and config files.

    An ``endpoint_uri`` set in code still applies.
    """

    endpoint_uri: "str | URI | None" = None
    """A static URI to route requests to."""

    auth_scheme_preference: list[str] | None = None
    """Auth scheme names, such as ``sigv4`` or ``sigv4a``, to try first, in order.

    Schemes the operation doesn't support are ignored.
    """

    aws_access_key_id: str | None = field(default=None, repr=False)
    """The identifier for a secret access key.

    Set this together with ``aws_secret_access_key`` to supply credentials in
    code. Cannot be modified after resolution; see
    ``aws_credentials_identity_resolver`` to supply credentials dynamically.
    """

    aws_secret_access_key: str | None = field(default=None, repr=False)
    """A secret access key that can be used to sign requests.

    Must be set together with ``aws_access_key_id``.
    """

    aws_session_token: str | None = field(default=None, repr=False)
    """The session token used with temporary AWS credentials.

    Set this together with ``aws_access_key_id`` and ``aws_secret_access_key``
    when supplying temporary credentials in code.
    """

    aws_credentials_identity_resolver: TCredentialsResolver | None = None
    """Resolves AWS Credentials.

    Set automatically to a ``StaticCredentialsResolver`` when
    ``aws_access_key_id`` and ``aws_secret_access_key`` are supplied in code.
    """

    sdk_ua_app_id: str | None = None
    """A unique and opaque application ID that is appended to the User-Agent
    header."""

    user_agent_extra: str | None = None
    """Additional suffix to be added to the User-Agent header."""

    interceptors: list[Any] = field(default_factory=list)  # type: ignore
    """The list of interceptors, which are hooks that are called during the
    execution of a request."""

    connect_timeout: float | None = None
    """How long, in seconds, the default transport waits for a connection.

    Defaults to the value of ``defaults_mode``, or to the transport's own default.
    """

    http_request_config: "HTTPRequestConfiguration | None" = None
    """Configuration for individual HTTP requests."""

    transport: TTransport | None = None
    """The transport to use to send requests"""

    retry_strategy: Any | None = None
    """The retry strategy or options for configuring retry behavior.
    """

    _ctx: TContext | None = field(default=None, repr=False, compare=False)
    _sources: dict[str, ConfigSource] = field(  # type: ignore[assignment]
        default_factory=dict,
        repr=False,
        compare=False,
    )

    _FIELDS: ClassVar[dict[str, FieldSpec]] = _BASE_FIELDS

    def resolution_context(self) -> TContext | None:
        """Get the resolution context used to create this config.

        :returns: The resolution context, or None if not available.
        """
        return self._ctx


@dataclass(kw_only=True, init=False, repr=False)
class AwsConfig(
    _AwsConfigFields[
        "_Transport",
        "_CredentialsResolver",
        SharedConfigContext,
    ]
):
    """Base configuration class for all synchronous AWS service clients.

    Fields are resolved from multiple sources (env vars, config files, defaults)
    through the resolve() classmethod.

    Do not instantiate directly — use:
        config = AwsConfig.resolve()
    """

    @classmethod
    def resolve(
        cls,
        *,
        profile: str | None = None,
        fs: FileSystem | None = None,
        config_file_path: str | None = None,
        credentials_file_path: str | None = None,
        **overrides: Unpack[AwsConfigOverrides],
    ) -> Self:
        """Resolve a config object from environment, config files, and defaults.

        This is the only supported way to create a config instance.

        :param profile: Override the active profile name.
        :param fs: Override the filesystem abstraction.
        :param config_file_path: Override path for config file.
        :param credentials_file_path: Override path for credentials file.
        :param overrides: Explicit field values that skip resolution.
        :returns: A fully-resolved config instance.
        :raises ProfileNotFoundError: If a profile is requested via ``profile`` or
            the ``AWS_PROFILE`` environment variable but is not defined in the
            config files.
        """
        return cls._resolve(
            profile=profile,
            fs=fs,
            config_file_path=config_file_path,
            credentials_file_path=credentials_file_path,
            overrides=overrides,
        )

    @classmethod
    def _resolve(
        cls,
        *,
        profile: str | None,
        fs: FileSystem | None,
        config_file_path: str | None,
        credentials_file_path: str | None,
        overrides: Mapping[str, object],
    ) -> Self:
        """Internal resolution entry point for generated typed config factories."""
        return run_program(
            cls._resolve_program(
                profile=profile,
                fs=fs,
                config_file_path=config_file_path,
                credentials_file_path=credentials_file_path,
                overrides=overrides,
            )
        )

    @classmethod
    def _new_context(cls, **kwargs: Any) -> SharedConfigContext:
        return SharedConfigContext(**kwargs)

    def _static_credentials_resolver(self, identity: "AWSCredentialsIdentity") -> Any:
        from smithy_aws_core.identity.static import StaticCredentialsResolver

        return StaticCredentialsResolver(identity=identity)


def http_client_config(config: Any) -> "HTTPClientConfiguration":
    """Build the client configuration of an HTTP transport from a config's fields.

    :param config: A resolved AWS config.
    """
    from smithy_http.interfaces import HTTPClientConfiguration

    return HTTPClientConfiguration(connect_timeout=config.connect_timeout)


def _run_resolver(resolver: Any, ctx: Any) -> Program[Resolved[Any]]:
    result = resolver(ctx)
    if isgenerator(result):
        return (yield from cast(Program[Resolved[Any]], result))
    # CAUTION: keeps plain sync and async resolver functions working.
    return (yield lambda: result)


def _normalize_auth_scheme_preference(value: object) -> object:
    """Normalize an auth scheme preference set in code.

    A value that isn't a list of strings is returned as it is, for the validator
    to reject.
    """
    if not isinstance(value, list):
        return value
    items = cast(list[object], value)
    if not all(isinstance(item, str) for item in items):
        return items
    return _auth_scheme_names(cast(list[str], items))


def _mode_default(config: _AwsConfigBase, name: str, legacy: Any) -> Program[Any]:
    values = yield from config._defaults_mode_values()  # pyright: ignore[reportPrivateUsage]
    return values.get(name, legacy)


_MOBILE_PLATFORMS = ("ios", "android")


def _detect_defaults_mode(region: str | None, ctx: Any) -> Program[str]:
    """Pick the defaults mode that ``auto`` stands for."""
    if sys.platform in _MOBILE_PLATFORMS:
        return "mobile"
    current: str | None = None
    if os.environ.get("AWS_EXECUTION_ENV"):
        current = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    if current is None and (
        os.environ.get("AWS_EC2_METADATA_DISABLED", "").lower() != "true"
    ):
        endpoint = yield from _imds_endpoint(ctx)
        if endpoint is not None:
            current = yield lambda: ctx.imds_region(endpoint)
    if current is None:
        return "standard"
    return "in-region" if current == region else "cross-region"


_IMDS_ENDPOINTS = {"ipv4": "http://169.254.169.254", "ipv6": "http://[fd00:ec2::254]"}


def _imds_endpoint(ctx: Any) -> Program[str | None]:
    """The IMDS endpoint to look the region up at, or None if the mode is invalid."""
    endpoint = yield from _resolve_str(
        ctx,
        env_vars=("AWS_EC2_METADATA_SERVICE_ENDPOINT",),
        profile_keys=("ec2_metadata_service_endpoint",),
    )
    if endpoint.value is not UNSET:
        return endpoint.value.rstrip("/")
    mode = yield from _resolve_str(
        ctx,
        env_vars=("AWS_EC2_METADATA_SERVICE_ENDPOINT_MODE",),
        profile_keys=("ec2_metadata_service_endpoint_mode",),
    )
    if mode.value is UNSET:
        return _IMDS_ENDPOINTS["ipv4"]
    return _IMDS_ENDPOINTS.get(mode.value.casefold())
