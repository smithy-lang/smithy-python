# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""AWS client names, base classes, and config classes."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import TYPE_CHECKING, Final

from .. import dependencies as _dependencies
from .. import exceptions as _exceptions
from .. import model as _model
from .. import models as _models
from .._client_emitter import (
    AUTH_SCHEME_RESOLVER_DOCS,
    AUTH_SCHEMES_DOCS,
    ENDPOINT_RESOLVER_DOCS,
    INTERCEPTORS_DOCS,
    auth_scheme_resolver,
    protocol_docs,
)
from .._client_features import HOST_PREFIX_FIELD, REQUEST_COMPRESSION_FIELDS
from ..integrations import ClientMode, ClientNames, CodegenIntegration, ConfigPlan
from ..symbols import TypeReference
from ._checksums import checksum_fields
from ._dependencies import SMITHY_AWS_CORE
from ._endpoint_auth import ENDPOINT_AUTH_SDK_IDS
from ._endpoints import BuiltinField, builtin_fields, static_credentials

if TYPE_CHECKING:
    from ..clients import ClientPlan
    from ..integrations import Part
    from ..writer import PythonWriter

__all__ = ["AwsConfigIntegration"]


class AwsConfigIntegration(CodegenIntegration):
    """Clients and configs of services with the ``aws.api#service`` trait.

    The configs subclass ``AwsConfig`` and ``AsyncAwsConfig``, so they resolve
    from environment variables and shared config files, and a client creates its
    default config with ``resolve()``. Clients and configs are named for the
    service's SDK ID. The clients extend ``AwsClient`` and ``AsyncAwsClient``,
    which apply the features every AWS client adds to its requests.
    """

    def matches(self, service: _model.ServiceShape) -> bool:
        return service.has_trait(_SERVICE)

    def client_names(
        self, service: _model.ServiceShape, names: ClientNames
    ) -> ClientNames:
        name = _sdk_id(service).replace(" ", "")
        name = name[:1].upper() + name[1:]
        return ClientNames(
            client=f"{name}Client",
            config=f"{name}Config",
            async_client=f"Async{name}Client",
            async_config=f"Async{name}Config",
        )

    def config_fields(self, service: _model.ServiceShape) -> Collection[str]:
        return (
            _BASE_FIELDS
            | {name for name, *_ in REQUEST_COMPRESSION_FIELDS}
            | {field.name for _, field in builtin_fields(service)}
            | {name for name, *_ in _SIGV4A_FIELDS if service.has_trait(_SIGV4A)}
        )

    def write_config(self, writer: PythonWriter, config: ConfigPlan) -> bool:
        _write_config(writer, config)
        return True

    def smoke_test_config(
        self, service: _model.ServiceShape, case: Mapping[str, _model.Node]
    ) -> tuple[Mapping[str, _model.Node], tuple[str, ...]] | None:
        del service
        if case.get("vendorParamsShape") not in _VENDOR_PARAMS_SHAPES:
            return None
        vendor_params = case.get("vendorParams")
        params: Mapping[str, _model.Node] = (
            vendor_params if isinstance(vendor_params, Mapping) else {}
        )
        fields: dict[str, _model.Node] = {"region": params.get("region", "us-west-2")}
        skips: list[str] = []
        for name, value in params.items():
            if name == "region":
                continue
            if name == "uri":
                fields["endpoint_uri"] = value
            elif _VENDOR_PARAM_DEFAULTS.get(name) != value:
                skips.append(f"No config field sets the vendor param {name}")
        return fields, tuple(skips)

    def endpoint_test_config(
        self, service: _model.ServiceShape
    ) -> Mapping[str, tuple[Part, ...]]:
        # AwsConfig requires a region. Explicit values keep endpoint_uri, the
        # credentials, and the built-in fields from being read from the
        # environment.
        config: dict[str, tuple[Part, ...]] = {
            "region": (_quote("us-east-1"),),
            "endpoint_uri": ("None",),
            "aws_credentials_identity_resolver": static_credentials(),
        }
        for _definition, field in builtin_fields(service):
            config[field.name] = (
                "None" if field.default is None else _quote(field.default),
            )
        return config

    def new_config(
        self, mode: ClientMode, config: TypeReference
    ) -> tuple[Part, ...] | None:
        return ("await ", config, ".resolve") if mode.is_async else (config, ".resolve")

    def client_base(self, mode: ClientMode) -> TypeReference | None:
        return (
            _aws("AsyncAwsClient", "aio.client")
            if mode.is_async
            else _aws("AwsClient", "client")
        )

    def write_client_methods(
        self,
        writer: PythonWriter,
        plan: ClientPlan,
        mode: ClientMode,
        config: TypeReference,
    ) -> None:
        # The base client's AWS request plugin reports these.
        del mode, config
        service = plan.selection.service
        assert service is not None  # noqa: S101 - ClientPlan requires a service
        writer.line()
        writer.line("_sdk_id = ", _quote(_sdk_id(service).replace(" ", "_")))
        writer.line(
            "_sdk_version = ", TypeReference("__version__", plan.settings.import_name)
        )


def _aws(name: str, module: str) -> TypeReference:
    return TypeReference(
        name, f"smithy_aws_core.{module}", dependencies=(SMITHY_AWS_CORE,)
    )


def _core(name: str, module: str) -> TypeReference:
    return TypeReference(
        name, f"smithy_core.{module}", dependencies=(_dependencies.SMITHY_CORE,)
    )


def _generic(reference: TypeReference, *arguments: TypeReference) -> TypeReference:
    return TypeReference(
        reference.name,
        reference.module,
        arguments=arguments,
        dependencies=reference.dependencies,
    )


def _quote(value: str) -> str:
    return _models._quote(value)  # pyright: ignore[reportPrivateUsage]


def _sdk_id(service: _model.ServiceShape) -> str:
    trait = service.get_trait(_SERVICE)
    sdk_id = trait.get("sdkId") if isinstance(trait, Mapping) else None
    if not isinstance(sdk_id, str) or not sdk_id.strip():
        raise _exceptions.CodegenError(
            f"Service {service.id} has an aws.api#service trait without an sdkId"
        )
    return sdk_id


def _write_config(writer: PythonWriter, config: ConfigPlan) -> None:
    service, mode, endpoints = config.service, config.mode, config.endpoints
    sync = not mode.is_async
    base = (
        _aws("AwsConfig", "config.aws_config")
        if sync
        else _aws("AsyncAwsConfig", "aio.config.aws_config")
    )
    overrides_base = (
        _aws("AwsConfigOverrides", "config.aws_config")
        if sync
        else _aws("AsyncAwsConfigOverrides", "aio.config.aws_config")
    )
    settings = config.protocol_settings
    client_protocol = _generic(_core("ClientProtocol", "interfaces"), _ANY, _ANY)
    protocol_input = (
        client_protocol,
        " | ",
        _generic(_core("ProtocolConstructor", "interfaces"), client_protocol),
    )
    endpoint_resolver = _join(mode.endpoint_resolver)
    auth_schemes = ("dict[", _SHAPE_ID, ", ", mode.auth_scheme, "]")
    has_auth = bool(config.auth_schemes)
    auth_fields = [field for scheme in config.auth_schemes for field in scheme.fields]
    # The fields of the integrations, in the Java generator's order:
    # (name, annotation, documentation, FieldSpec).
    properties: dict[str, tuple[tuple[Part, ...], str, tuple[Part, ...]]] = {}
    for name, *rest in (
        *(
            (
                field.attribute,
                (field.type, " | None"),
                field.documentation,
                ("default=None",)
                if field.resolver is None
                else ("default=None, resolver=", *field.resolver),
            )
            for field in endpoints.client_context_fields
        ),
        *(
            _builtin_field(definition, field)
            for definition, field in builtin_fields(service)
        ),
        *(_sigv4_fields(sync) if service.has_trait(_SIGV4) else ()),
        *(_SIGV4A_FIELDS if service.has_trait(_SIGV4A) else ()),
        *(
            (field.name, (field.type, " | None"), field.documentation, field.spec)
            for field in checksum_fields(config.plan)
        ),
        *(
            (
                name,
                (TypeReference(kind, "builtins"), " | None"),
                docs,
                (
                    f"default={default}, resolver=",
                    _aws(f"resolve_{name}_program", "config.resolvers"),
                    ", validator=",
                    _aws(f"validate_{name}", "config.validators"),
                ),
            )
            for name, kind, default, docs in REQUEST_COMPRESSION_FIELDS
            if config.request_compression
        ),
        *(
            (
                (
                    HOST_PREFIX_FIELD[0],
                    ("bool | None",),
                    HOST_PREFIX_FIELD[1],
                    ("default=None, resolver=", _HOST_PREFIX_RESOLVER),
                ),
            )
            if config.host_prefix
            else ()
        ),
        *(
            (
                field.name,
                field.annotation if sync else field.async_annotation,
                field.documentation,
                _field_default(field.default if sync else field.async_default),
            )
            for field in auth_fields
        ),
    ):
        properties.setdefault(name, tuple(rest))  # pyright: ignore[reportArgumentType]
    overrides = f"{mode.config}Overrides"
    writer.line("class ", overrides, "(", overrides_base, ", total=False):")
    with writer.indent():
        writer.line("endpoint_resolver: ", *endpoint_resolver, " | None")
        writer.line("protocol: ", *protocol_input, " | None")
        if has_auth:
            writer.line("auth_schemes: ", *auth_schemes, " | None")
            writer.line("auth_scheme_resolver: ", _AUTH_SCHEME_RESOLVER, " | None")
        for name, (annotation, _docs, _spec) in properties.items():
            # The client's own parameters shadow a field of the same name.
            if name not in _BASE_FIELDS and name not in ("config", "plugins"):
                writer.line(name, ": ", *annotation)
    writer.line()
    writer.line()
    # repr=False keeps the base __repr__, which leaves out credentials.
    writer.line("@", _DATACLASS, "(kw_only=True, repr=False, init=False)")
    writer.line("class ", mode.config, "(", base, "):")
    with writer.indent():
        sdk_id = _sdk_id(service)
        _docstring(
            writer,
            f"{sdk_id} configuration."
            if sync
            else f"{sdk_id} configuration (async-resolved).",
        )
        writer.line()
        writer.line("endpoint_resolver: ", *endpoint_resolver, " | None = None")
        _docstring(writer, ENDPOINT_RESOLVER_DOCS)
        writer.line()
        writer.line("protocol: ", client_protocol, " | None = None")
        _docstring(writer, protocol_docs(mode))
        writer.line()
        writer.line(
            "interceptors: list[_ServiceInterceptor] = ",
            _FIELD,
            "(default_factory=lambda: [])",
        )
        _docstring(writer, INTERCEPTORS_DOCS)
        writer.line()
        if has_auth:
            writer.line("auth_schemes: ", *auth_schemes, " | None = None")
            _docstring(writer, AUTH_SCHEMES_DOCS)
            writer.line()
            writer.line(
                "auth_scheme_resolver: ", _AUTH_SCHEME_RESOLVER, " | None = None"
            )
            _docstring(writer, AUTH_SCHEME_RESOLVER_DOCS)
            writer.line()
        for name, (annotation, docs, _spec) in properties.items():
            writer.line(name, ": ", *annotation, " = None")
            _docstring(writer, docs)
            writer.line()
        writer.line("_FIELDS: ", _CLASS_VAR, "[dict[str, ", _FIELD_SPEC, "]] = {")
        with writer.indent():
            # The base fields override the integrations' fields of the same name,
            # and the fields after them override the base fields.
            for name, (_annotation, _docs, spec) in properties.items():
                writer.line(_quote(name), ": ", _FIELD_SPEC, "(", *spec, "),")
            writer.line("**", base, "._FIELDS,")
            writer.line(
                '"endpoint_uri": ',
                _FIELD_SPEC,
                "(default=None, resolver=",
                _ENDPOINT_URI_RESOLVER,
                "(",
                _quote(sdk_id.replace(" ", "_").lower()),
                ").program, skip_resolver=",
                _IGNORES_CONFIGURED_ENDPOINT_URLS,
                "),",
            )
            writer.line(
                '"endpoint_resolver": ',
                _FIELD_SPEC,
                "(default_factory=lambda: ",
                *endpoints.default_resolver(config.bdd),
                "),",
            )
            writer.line(
                '"protocol": ',
                _FIELD_SPEC,
                "(default_factory=lambda: ",
                mode.protocol,
                f"({settings}), converter=lambda p: p({settings}) "
                "if isinstance(p, type) else p),",
            )
            if has_auth:
                writer.line(
                    '"auth_schemes": ',
                    _FIELD_SPEC,
                    "(default_factory=lambda: ",
                    *_default_auth_schemes(config),
                    "),",
                )
                writer.line(
                    '"auth_scheme_resolver": ',
                    _FIELD_SPEC,
                    "(default_factory=",
                    *_default_auth_scheme_resolver(config),
                    "),",
                )
            writer.line(
                '"transport": ',
                _FIELD_SPEC,
                "(default_from=lambda config: ",
                mode.transport,
                "(client_config=",
                _HTTP_CLIENT_CONFIG,
                "(config))),",
            )
        writer.line("}")
        # Identity resolvers added by auth schemes hold caches and locks, so a
        # deep copy of the config must share them like the base resolvers.
        shared = sorted(
            name
            for name in properties
            if name.endswith("_identity_resolver") and name not in _BASE_FIELDS
        )
        if shared:
            writer.line()
            writer.line("_SHARED_FIELDS: ", _CLASS_VAR, "[tuple[str, ...]] = (")
            with writer.indent():
                writer.line("*", base, "._SHARED_FIELDS,")
                for name in shared:
                    writer.line(_quote(name), ",")
            writer.line(")")
        if has_auth:
            writer.line()
            writer.line(
                "def set_auth_scheme(self, scheme: ", mode.auth_scheme, ") -> None:"
            )
            with writer.indent():
                _docstring(
                    writer,
                    "Set an auth scheme implementation using its scheme ID.\n\n"
                    ":param scheme: The auth scheme to add or replace.",
                )
                writer.line("auth_schemes = dict(self.auth_schemes or {})")
                writer.line("auth_schemes[scheme.scheme_id] = scheme")
                writer.line("self.auth_schemes = auth_schemes")
        writer.line()
        writer.line("@classmethod")
        define = "def " if sync else "async def "
        writer.line(
            define, "resolve(  # pyright: ignore[reportIncompatibleMethodOverride]"
        )
        with writer.indent():
            writer.line("cls,")
            writer.line("**overrides: ", _UNPACK, "[", overrides, "],")
        writer.line(") -> ", _SELF, ":")
        with writer.indent():
            _docstring(
                writer,
                "Resolve config from environment, config files, defaults, and "
                "explicit overrides.",
            )
            writer.line(
                "return ", "" if sync else "await ", "cls._resolve(overrides=overrides)"
            )


def _sigv4_fields(
    sync: bool,
) -> tuple[tuple[str, tuple[Part, ...], str, tuple[Part, ...]], ...]:
    """The SigV4 fields, which redeclare the base config's."""
    resolver = (
        _core("IdentityResolver", "interfaces.identity")
        if sync
        else _core("AsyncIdentityResolver", "aio.interfaces.identity")
    )
    return (
        (
            "aws_credentials_identity_resolver",
            (
                resolver,
                "[",
                _aws("AWSCredentialsIdentity", "identity.components"),
                ", ",
                _aws("AWSIdentityProperties", "identity.components"),
                "] | None",
            ),
            "Resolves AWS Credentials. Required for operations that use Sigv4 Auth.",
            ("default=None",),
        ),
        (
            "region",
            ("str | None",),
            "The AWS region to connect to. The configured region is used to "
            "determine the service endpoint.",
            ("default=None",),
        ),
        (
            "aws_access_key_id",
            ("str | None",),
            "The identifier for a secret access key.",
            ("default=None",),
        ),
        (
            "aws_secret_access_key",
            ("str | None",),
            "A secret access key that can be used to sign requests.",
            ("default=None",),
        ),
        (
            "aws_session_token",
            ("str | None",),
            "The session token used with temporary AWS credentials.",
            ("default=None",),
        ),
    )


_SIGV4A_FIELDS: Final[
    tuple[tuple[str, tuple[Part, ...], str, tuple[Part, ...]], ...]
] = (
    (
        "sigv4a_signing_region_set",
        ("list[str] | None",),
        "The regions a SigV4a signature is valid in. Defaults to the region set of "
        "the endpoint, else the configured region. Set it in code, with the "
        "AWS_SIGV4A_SIGNING_REGION_SET environment variable, or with "
        "sigv4a_signing_region_set in the config file, as a comma-separated list.",
        (
            "default=None, resolver=",
            _aws("resolve_sigv4a_signing_region_set_program", "config.resolvers"),
            ", validator=",
            _aws("validate_sigv4a_signing_region_set", "config.validators"),
        ),
    ),
)


def _docstring(writer: PythonWriter, value: str) -> None:
    _models._write_docstring(writer, value)  # pyright: ignore[reportPrivateUsage]


def _builtin_field(
    definition: Mapping[str, _model.Node], field: BuiltinField
) -> tuple[str, tuple[Part, ...], str, tuple[Part, ...]]:
    """A built-in's config field, typed and documented by its rules parameter."""
    kind = definition.get("type")
    python_type = (
        "bool" if isinstance(kind, str) and kind.lower() == "boolean" else "str"
    )
    documentation = definition.get("documentation")
    docs = (
        documentation
        if isinstance(documentation, str)
        else f"The {definition.get('builtIn')} endpoint parameter."
    )
    if field.default is not None:
        docs += f" Defaults to {field.default}."
    spec: list[Part] = [
        "default=",
        "None" if field.default is None else _quote(field.default),
        ", resolver=",
        field.resolver,
    ]
    if field.validator is not None:
        spec.extend((", validator=", field.validator))
    return (field.name, (python_type, " | None"), docs, tuple(spec))


def _default_auth_scheme_resolver(config: ConfigPlan) -> tuple[Part, ...]:
    resolver = auth_scheme_resolver(config)
    if _sdk_id(config.service) not in ENDPOINT_AUTH_SDK_IDS:
        return (resolver,)
    # These services' endpoint rules choose the auth scheme, and a resolver the
    # user sets in place of this one turns that off.
    return ("lambda: ", _ENDPOINT_AUTH_RESOLVER, "(", resolver, "())")


def _default_auth_schemes(config: ConfigPlan) -> tuple[Part, ...]:
    parts: list[Part] = ["{"]
    for scheme in config.auth_schemes:
        build = scheme.async_scheme if config.mode.is_async else scheme.scheme
        if len(parts) > 1:
            parts.append(", ")
        parts.extend(
            (
                _SHAPE_ID,
                "(",
                _quote(str(scheme.scheme_id)),
                "): ",
                *build(config.service.get_trait(scheme.scheme_id)),
            )
        )
    parts.append("}")
    return tuple(parts)


def _field_default(default: tuple[Part, ...]) -> tuple[Part, ...]:
    return ("default_factory=lambda: ", *default) if default else ("default=None",)


def _join(references: tuple[TypeReference, ...]) -> tuple[Part, ...]:
    parts: list[Part] = []
    for reference in references:
        if parts:
            parts.append(" | ")
        parts.append(reference)
    return tuple(parts)


_SERVICE: Final = _model.ShapeId("aws.api", "service")
_SIGV4: Final = _model.ShapeId("aws.auth", "sigv4")
_SIGV4A: Final = _model.ShapeId("aws.auth", "sigv4a")
_ENDPOINT_AUTH_RESOLVER: Final = TypeReference(
    "EndpointAuthResolver",
    "smithy_core.auth",
    dependencies=(_dependencies.SMITHY_CORE,),
)
# The fields AwsConfig and AsyncAwsConfig declare, and those every generated AWS
# config adds.
_BASE_FIELDS: Final = frozenset(
    {
        "auth_scheme_preference",
        "aws_access_key_id",
        "aws_credentials_identity_resolver",
        "aws_secret_access_key",
        "aws_session_token",
        "endpoint_uri",
        "http_request_config",
        "ignore_configured_endpoint_urls",
        "interceptors",
        "max_attempts",
        "region",
        "retry_mode",
        "retry_strategy",
        "sdk_ua_app_id",
        "transport",
        "user_agent_extra",
    }
)
_ANY: Final = TypeReference("Any", "typing")
_ANY4: Final = (_ANY, _ANY, _ANY, _ANY)
_CLASS_VAR: Final = TypeReference("ClassVar", "typing")
_SELF: Final = TypeReference("Self", "typing")
_UNPACK: Final = TypeReference("Unpack", "typing")
_DATACLASS: Final = TypeReference("dataclass", "dataclasses")
_FIELD: Final = TypeReference("field", "dataclasses")
_FIELD_SPEC: Final = _aws("FieldSpec", "config.types")
_HTTP_CLIENT_CONFIG: Final = _aws("http_client_config", "config.aws_config")
_ENDPOINT_URI_RESOLVER: Final = _aws("EndpointUriResolver", "config.resolvers")
_IGNORES_CONFIGURED_ENDPOINT_URLS: Final = _aws(
    "ignores_configured_endpoint_urls", "config.resolvers"
)
_HOST_PREFIX_RESOLVER: Final = _aws(
    "resolve_disable_host_prefix_injection_program", "config.resolvers"
)
_SHAPE_ID: Final = _core("ShapeID", "shapes")
_AUTH_SCHEME_RESOLVER: Final = _core("AuthSchemeResolver", "interfaces.auth")


_VENDOR_PARAMS_SHAPES: Final = frozenset(
    {"aws.test#AwsVendorParams", "aws.test#S3VendorParams"}
)
# The vendor params shapes' defaults. A case that sets another value can't run until
# the client has a config field for it.
_VENDOR_PARAM_DEFAULTS: Final[Mapping[str, _model.Node]] = {
    "useFips": False,
    "useDualstack": False,
    "useAccountIdRouting": True,
    "useAccelerate": False,
    "useGlobalEndpoint": False,
    "forcePathStyle": False,
    "useArnRegion": True,
    "useMultiRegionAccessPoints": True,
}
