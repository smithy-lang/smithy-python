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
from .._client_emitter import HOST_PREFIX_FIELD
from ..integrations import ClientMode, ClientNames, CodegenIntegration, ConfigPlan
from ..symbols import TypeReference
from ._checksums import checksum_fields
from ._dependencies import SMITHY_AWS_CORE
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
            | {"disable_request_compression", "request_min_compression_size_bytes"}
            | {field.name for _, field in builtin_fields(service)}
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
    file_system = (
        _aws("FileSystem", "config.filesystem")
        if sync
        else _aws("AsyncFileSystem", "aio.config.filesystem")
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
    auth_fields = [field for scheme in config.auth_schemes for field in scheme.fields]
    compression = any(
        operation.operation.has_trait(
            _model.ShapeId("smithy.api", "requestCompression")
        )
        for operation in config.plan.operations
    )
    # Fields the base config lacks: (name, annotation, documentation, FieldSpec).
    fields: list[tuple[str, tuple[Part, ...], str, tuple[Part, ...]]] = [
        (
            "endpoint_resolver",
            (*endpoint_resolver, " | None"),
            "Resolves the endpoint of each operation.",
            ("default_factory=lambda: ", *endpoints.default_resolver(config.bdd)),
        ),
        (
            "protocol",
            (client_protocol, " | None"),
            "Serializes requests and deserializes responses.",
            (
                "default_factory=lambda: ",
                mode.protocol,
                f"({settings}), converter=lambda p: p({settings}) "
                "if isinstance(p, type) else p",
            ),
        ),
        (
            "auth_schemes",
            (*auth_schemes, " | None"),
            "Auth schemes by auth scheme ID.",
            ("default_factory=lambda: ", *_default_auth_schemes(config)),
        ),
        (
            "auth_scheme_resolver",
            (_AUTH_SCHEME_RESOLVER, " | None"),
            "Determines the auth scheme for each operation.",
            # The default resolver orders each operation's effective auth schemes,
            # so an operation with noAuth first is sent unsigned.
            ("default_factory=", _DEFAULT_AUTH_RESOLVER),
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
            _builtin_field(definition, field)
            for definition, field in builtin_fields(service)
        ),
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
            for name, kind, default, docs in (
                (
                    "disable_request_compression",
                    "bool",
                    "False",
                    "Disable automatic compression on operations that advertise support.",
                ),
                (
                    "request_min_compression_size_bytes",
                    "int",
                    "10240",
                    "Minimum buffered request size for automatic compression; zero compresses all eligible requests.",
                ),
            )
            if compression
        ),
    ]
    overrides = f"{mode.config}Overrides"
    writer.line("class ", overrides, "(", overrides_base, ", total=False):")
    with writer.indent():
        writer.line(_quote(f"Explicit field values {mode.config}.resolve accepts."))
        writer.line()
        for name, annotation, _docs, _spec in fields:
            # The client's own parameters shadow a field of the same name.
            if name in ("config", "plugins"):
                continue
            if name == "protocol":
                writer.line(name, ": ", *protocol_input, " | None")
            else:
                writer.line(name, ": ", *annotation)
    writer.line()
    writer.line()
    # repr=False keeps the base __repr__, which leaves out credentials.
    writer.line("@", _DATACLASS, "(kw_only=True, repr=False, init=False)")
    writer.line("class ", mode.config, "(", base, "):")
    with writer.indent():
        writer.line(_quote(f"Configuration for {mode.client}."))
        writer.line()
        interceptor = _generic(_core("Interceptor", "interceptors"), *_ANY4)
        writer.line(
            "interceptors: list[",
            interceptor,
            "] = ",
            _FIELD,
            "(default_factory=list[",
            interceptor,
            "])",
        )
        writer.line(_quote("Hooks called during the execution of a request."))
        for name, annotation, docs, _spec in fields:
            writer.line()
            writer.line(name, ": ", *annotation, " = None")
            writer.line(_quote(docs))
        writer.line()
        writer.line("_FIELDS: ", _CLASS_VAR, "[dict[str, ", _FIELD_SPEC, "]] = {")
        with writer.indent():
            writer.line("**", base, "._FIELDS,")
            writer.line(
                '"endpoint_uri": ',
                _FIELD_SPEC,
                "(default=None, resolver=",
                _ENDPOINT_URI_RESOLVER,
                "(",
                _quote(_sdk_id(service).replace(" ", "_").lower()),
                ").program, skip_resolver=",
                _IGNORES_CONFIGURED_ENDPOINT_URLS,
                "),",
            )
            for name, _annotation, _docs, spec in fields:
                writer.line(_quote(name), ": ", _FIELD_SPEC, "(", *spec, "),")
            writer.line(
                '"transport": ',
                _FIELD_SPEC,
                "(default_factory=lambda: ",
                mode.transport,
                "()),",
            )
        writer.line("}")
        # Identity resolvers added by auth schemes hold caches and locks, so a
        # deep copy of the config must share them like the base resolvers.
        shared = sorted(
            field.name
            for field in auth_fields
            if field.name.endswith("_identity_resolver")
            and field.name not in _BASE_FIELDS
        )
        if shared:
            writer.line()
            writer.line("_SHARED_FIELDS: ", _CLASS_VAR, "[tuple[str, ...]] = (")
            with writer.indent():
                writer.line("*", base, "._SHARED_FIELDS,")
                for name in shared:
                    writer.line(_quote(name), ",")
            writer.line(")")
        if config.auth_schemes:
            writer.line()
            writer.line(
                "def set_auth_scheme(self, scheme: ", mode.auth_scheme, ") -> None:"
            )
            with writer.indent():
                writer.line(_quote("Set an auth scheme under its scheme ID."))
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
            writer.line("*,")
            writer.line("profile: str | None = None,")
            writer.line("fs: ", file_system, " | None = None,")
            writer.line("config_file_path: str | None = None,")
            writer.line("credentials_file_path: str | None = None,")
            writer.line("**overrides: ", _UNPACK, "[", overrides, "],")
        writer.line(") -> ", _SELF, ":")
        with writer.indent():
            writer.line(
                _quote(
                    "Resolve the config from overrides, the environment, and "
                    "config files."
                )
            )
            writer.line("return ", "" if sync else "await ", "cls._resolve(")
            with writer.indent():
                writer.line("profile=profile,")
                writer.line("fs=fs,")
                writer.line("config_file_path=config_file_path,")
                writer.line("credentials_file_path=credentials_file_path,")
                writer.line("overrides=overrides,")
            writer.line(")")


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
_ENDPOINT_URI_RESOLVER: Final = _aws("EndpointUriResolver", "config.resolvers")
_IGNORES_CONFIGURED_ENDPOINT_URLS: Final = _aws(
    "ignores_configured_endpoint_urls", "config.resolvers"
)
_HOST_PREFIX_RESOLVER: Final = _aws(
    "resolve_disable_host_prefix_injection_program", "config.resolvers"
)
_SHAPE_ID: Final = _core("ShapeID", "shapes")
_AUTH_SCHEME_RESOLVER: Final = _core("AuthSchemeResolver", "interfaces.auth")
_DEFAULT_AUTH_RESOLVER: Final = _core("DefaultAuthResolver", "auth")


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
