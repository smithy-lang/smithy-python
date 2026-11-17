# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of sync and async client and config modules."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from textwrap import fill
from typing import TYPE_CHECKING, Final

from . import (
    _auth,
    _docs,
    _endpoint_tests,
    _endpoints,
    _package,
    _pagination,
    _smoke_tests,
    _waiters,
)
from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import model as _model
from . import models as _models
from . import protocols as _protocols
from .integrations import ClientMode, ClientNames, CodegenIntegration, ConfigPlan
from .symbols import TypeReference

if TYPE_CHECKING:
    from .clients import ClientPlan, OperationPlan
    from .generation import ClientSettings, GenerationContext
    from .writer import PythonWriter


def check_supported(
    plan: ClientPlan, integrations: Sequence[CodegenIntegration] = ()
) -> None:
    """Reject models that need features generated clients do not support yet.

    :param integrations: The integrations that match the service.
    :raises CodegenError: Naming the first unsupported operation and feature.
    """
    service = plan.selection.service
    assert service is not None  # noqa: S101 - ClientPlan requires a service
    supported = {_NO_AUTH} | {
        scheme.scheme_id for scheme in _auth_schemes(service, integrations)
    }
    for operation, exports in zip(plan.operations, plan.models.operations, strict=True):
        shape = operation.operation
        # The runtime signs with the first scheme the config supports, so an
        # operation needs one, or noAuth, to send a request.
        if not supported.intersection(exports.auth_scheme_ids):
            schemes = ", ".join(map(str, exports.auth_scheme_ids))
            raise _exceptions.CodegenError(
                f"Operation {shape.id} requires auth ({schemes}), which client "
                "generation does not support yet"
            )


def plan_endpoints(
    plan: ClientPlan, integrations: Sequence[CodegenIntegration] = ()
) -> _endpoints.EndpointPlan:
    """Lower the service's endpoint rules for its client.

    :param integrations: The integrations that match the service.
    :raises CodegenError: If the rules are unsupported, or a client context
        parameter's config field collides with another config field.
    """
    service = plan.selection.service
    assert service is not None  # noqa: S101 - ClientPlan requires a service
    reserved = set(_CONFIG_FIELDS)
    reserved.update(
        field.name
        for scheme in _auth_schemes(service, integrations)
        for field in scheme.fields
    )
    for integration in integrations:
        reserved.update(integration.config_fields(service))

    def customize(
        field: _endpoints.ClientContextField,
    ) -> _endpoints.ClientContextField:
        for integration in integrations:
            field = integration.client_context_field(service, field)
        return field

    return _endpoints.plan_endpoints(
        service,
        reserved=reserved,
        extensions=[
            extension
            for integration in integrations
            for extension in integration.rules_extensions(service)
        ],
        customize=customize,
    )


def write_client(
    context: GenerationContext[ClientSettings],
    plan: ClientPlan,
    protocol: _protocols.ProtocolContribution,
    endpoints: _endpoints.EndpointPlan,
    paginators: tuple[_pagination.PaginatorPlan | None, ...],
    waiters: tuple[tuple[_waiters.WaiterPlan, ...], ...],
    integrations: Sequence[CodegenIntegration] = (),
) -> None:
    """Register client, config, endpoints, and package modules for both modes.

    :param integrations: The integrations that match the service.
    """
    import_name = context.settings.import_name
    directory = import_name.replace(".", "/")
    service = plan.selection.service
    assert service is not None  # noqa: S101 - ClientPlan requires a service
    endpoints_module = f"{import_name}._private.endpoints"
    _endpoints.write_endpoints(
        context.files.python_module(
            f"src/{directory}/_private/endpoints.py", endpoints_module
        ),
        endpoints,
    )
    names = ClientNames(
        client=plan.symbols.service_name,
        config="Config",
        async_client=plan.symbols.aio_service_name,
        async_config="AsyncConfig",
    )
    for integration in integrations:
        names = integration.client_names(service, names)
    sync, aio = (
        _with_client_base(mode, integrations) for mode in _modes(names, protocol)
    )
    for mode in (sync, aio):
        module = f"{import_name}.{mode.directory.replace('/', '.')}"
        _write_config(
            context.files.python_module(
                f"src/{directory}/{mode.directory}config.py", f"{module}config"
            ),
            ConfigPlan(
                plan=plan,
                service=service,
                mode=mode,
                endpoints=endpoints,
                bdd=TypeReference("BDD", endpoints_module),
                auth_schemes=_auth_schemes(service, integrations),
                protocol_settings="_PROTOCOL_SETTINGS",
                host_prefix=any(
                    operation.operation.has_trait(_ENDPOINT)
                    for operation in plan.operations
                ),
                request_compression=any(
                    operation.operation.has_trait(_REQUEST_COMPRESSION)
                    for operation in plan.operations
                ),
            ),
            integrations,
        )
        _write_client(
            context.files.python_module(
                f"src/{directory}/{mode.directory}client.py",
                f"{module}client",
                future_annotations=True,
            ),
            plan,
            mode,
            f"{module}config",
            service,
            paginators,
            waiters,
            integrations,
        )
    for integration in integrations:
        integration.write_files(context, plan, (sync, aio))
    aio_config = TypeReference(aio.config, f"{import_name}.aio.config")
    _endpoint_tests.write_endpoint_tests(
        context,
        plan,
        endpoints,
        TypeReference(aio.client, f"{import_name}.aio.client"),
        aio_config,
        _new_config(aio, aio_config, integrations),
        {
            name: value
            for integration in integrations
            for name, value in integration.endpoint_test_config(service).items()
        },
        lambda builtin, value: next(
            (
                entry
                for integration in integrations
                if (entry := integration.endpoint_test_builtin(service, builtin, value))
                is not None
            ),
            None,
        ),
    )
    _smoke_tests.write_smoke_tests(
        context,
        plan,
        TypeReference(aio.client, f"{import_name}.aio.client"),
        lambda case: next(
            (
                config
                for integration in integrations
                if (config := integration.smoke_test_config(service, case)) is not None
            ),
            None,
        ),
    )
    aio_init = context.files.python_module(
        f"src/{directory}/aio/__init__.py", f"{import_name}.aio"
    )
    _write_exports(aio_init, {aio.client: ".client", aio.config: ".config"})
    title = f"{context.settings.package} Client Package"
    description = (
        context.settings.package_description or f"Python client for {service.title}"
    )
    readme = _package.default_readme(title, description)
    for integration in integrations:
        readme = integration.readme(plan, readme)
    init = _package.write_package(
        context, title=title, description=description, readme=readme
    )
    _write_exports(
        init,
        {
            sync.client: ".client",
            sync.config: ".config",
            aio.client: ".aio.client",
            aio.config: ".aio.config",
        },
    )


def _core(name: str, module: str) -> TypeReference:
    return TypeReference(
        name, f"smithy_core.{module}", dependencies=(_dependencies.SMITHY_CORE,)
    )


def _http(name: str, module: str) -> TypeReference:
    return TypeReference(
        name, f"smithy_http.{module}", dependencies=(_dependencies.SMITHY_HTTP,)
    )


def _typing(name: str) -> TypeReference:
    return TypeReference(name, "typing")


_ANY: Final = _typing("Any")
_ANY4: Final = (_ANY, _ANY, _ANY, _ANY)
_CAST: Final = _typing("cast")
_OVERLOAD: Final = _typing("overload")
_UNPACK: Final = _typing("Unpack")
_TYPED_DICT: Final = _typing("TypedDict")
_INPUT_STREAM: Final = _core("AsyncInputEventStream", "aio.eventstream")
_OUTPUT_STREAM: Final = _core("AsyncOutputEventStream", "aio.eventstream")
_SYNC_OUTPUT_STREAM: Final = _core("OutputEventStream", "eventstream")
_DUPLEX_STREAM: Final = _core("AsyncDuplexEventStream", "aio.eventstream")
_TYPE_CHECKING: Final = _typing("TYPE_CHECKING")
_TYPE_ALIAS: Final = _typing("TypeAlias")
_CALLABLE: Final = TypeReference("Callable", "collections.abc")
_DATACLASS: Final = TypeReference("dataclass", "dataclasses")
_IMPORT_MODULE: Final = TypeReference("import_module", "importlib")
_PROTOCOL_SETTINGS: Final = _core("ProtocolSettings", "interfaces")
_PROTOCOL_CONSTRUCTOR: Final = _core("ProtocolConstructor", "interfaces")
_URI: Final = _core("URI", "interfaces")
_AUTH_SCHEME_RESOLVER: Final = _core("AuthSchemeResolver", "interfaces.auth")
_DEFAULT_AUTH_RESOLVER: Final = _core("DefaultAuthResolver", "auth")
_RETRY_STRATEGY: Final = _core("RetryStrategy", "interfaces.retries")
_RETRY_STRATEGY_OPTIONS: Final = _core("RetryStrategyOptions", "retries")
_SHAPE_ID: Final = _core("ShapeID", "shapes")


def _generic(reference: TypeReference, *arguments: TypeReference) -> TypeReference:
    return TypeReference(
        reference.name,
        reference.module,
        arguments=arguments,
        dependencies=reference.dependencies,
    )


def _auth_schemes(
    service: _model.ServiceShape, integrations: Sequence[CodegenIntegration]
) -> tuple[_auth.AuthContribution, ...]:
    contributions = dict(_auth.DEFAULT_AUTH_SCHEMES)
    for integration in integrations:
        contributions.update(integration.auth_schemes(service))
    return _auth.supported_schemes(service, contributions)


def _new_config(
    mode: ClientMode,
    config: TypeReference,
    integrations: Sequence[CodegenIntegration],
) -> tuple[str | TypeReference, ...]:
    parts: tuple[str | TypeReference, ...] = (config,)
    for integration in integrations:
        if (changed := integration.new_config(mode, config)) is not None:
            parts = changed
    return parts


def _with_client_base(
    mode: ClientMode, integrations: Sequence[CodegenIntegration]
) -> ClientMode:
    for integration in integrations:
        if (base := integration.client_base(mode)) is not None:
            return replace(mode, client_base=base)
    return mode


def _modes(
    names: ClientNames, protocol: _protocols.ProtocolContribution
) -> tuple[ClientMode, ClientMode]:
    endpoint_resolver = _core("EndpointResolver", "interfaces")
    return (
        ClientMode(
            directory="",
            config=names.config,
            client=names.client,
            client_base=_http("HttpClient", "client"),
            protocol=protocol.protocol,
            transport=protocol.transport,
            transport_type=_generic(_core("ClientTransport", "interfaces"), _ANY, _ANY),
            auth_scheme=_generic(_core("AuthScheme", "interfaces.auth"), *_ANY4),
            endpoint_resolver=(endpoint_resolver,),
            is_async=False,
        ),
        ClientMode(
            directory="aio/",
            config=names.async_config,
            client=names.async_client,
            client_base=_http("AsyncHttpClient", "aio.client"),
            protocol=protocol.async_protocol,
            transport=protocol.async_transport,
            transport_type=_generic(
                _core("AsyncClientTransport", "aio.interfaces"), _ANY, _ANY
            ),
            auth_scheme=_generic(
                _core("AsyncAuthScheme", "aio.interfaces.auth"), *_ANY4
            ),
            endpoint_resolver=(
                endpoint_resolver,
                _core("AsyncEndpointResolver", "aio.interfaces"),
            ),
            is_async=True,
        ),
    )


_NO_AUTH: Final = _model.ShapeId("smithy.api", "noAuth")
_XML_NAMESPACE: Final = _model.ShapeId("smithy.api", "xmlNamespace")
_ENDPOINT: Final = _model.ShapeId("smithy.api", "endpoint")
HOST_PREFIX_FIELD: Final = (
    "disable_host_prefix_injection",
    "Whether to skip prepending operations' modeled host prefixes to the "
    "endpoint host.",
)
"""The name and documentation of the config field that turns off host prefixes."""
_REQUEST_COMPRESSION: Final = _model.ShapeId("smithy.api", "requestCompression")
# The name, type, default and documentation of each request compression field. AWS
# configs inherit them from AwsConfig, which also resolves them from the
# environment and profile.
REQUEST_COMPRESSION_FIELDS: Final = (
    (
        "disable_request_compression",
        "bool",
        "False",
        "Whether to skip compressing requests of operations that support it.",
    ),
    (
        "request_min_compression_size_bytes",
        "int",
        "10240",
        "The smallest request body, in bytes, that is compressed.",
    ),
)
_CONFIG_FIELDS: Final = frozenset(
    {
        "auth_scheme_resolver",
        "auth_schemes",
        HOST_PREFIX_FIELD[0],
        *(name for name, *_ in REQUEST_COMPRESSION_FIELDS),
        "endpoint_resolver",
        "endpoint_uri",
        "interceptors",
        "protocol",
        "retry_strategy",
        "transport",
    }
)
"""The config fields every client has, which a client context field must not take."""


def _write_exports(writer: PythonWriter, exports: dict[str, str]) -> None:
    # Importing the package builds no client: each export loads on first use.
    writer.line()
    writer.line("if ", _TYPE_CHECKING, ":")
    with writer.indent():
        for name, module in exports.items():
            writer.line("from ", module, " import ", name)
    writer.line()
    writer.line("__all__ = [", ", ".join(map(_models._quote, exports)), "]")  # pyright: ignore[reportPrivateUsage]
    writer.line()
    writer.line("_EXPORTS = {")
    with writer.indent():
        for name, module in exports.items():
            writer.line(_models._quote(name), ": ", _models._quote(module), ",")  # pyright: ignore[reportPrivateUsage]
    writer.line("}")
    writer.line()
    writer.line()
    writer.line("def __getattr__(name: str) -> ", _ANY, ":")
    with writer.indent():
        writer.line("if name in _EXPORTS:")
        with writer.indent():
            writer.line(
                "return getattr(", _IMPORT_MODULE, "(_EXPORTS[name], __name__), name)"
            )
        writer.line(
            'raise AttributeError(f"module {__name__!r} has no attribute {name!r}")'
        )


def _write_config(
    writer: PythonWriter,
    config: ConfigPlan,
    integrations: Sequence[CodegenIntegration],
) -> None:
    plan, service, mode = config.plan, config.service, config.mode
    schemas = f"{plan.settings.import_name}._private.schemas"
    writer.line(config.protocol_settings, " = ", _PROTOCOL_SETTINGS, "(")
    with writer.indent():
        writer.line("namespace=", _models._quote(service.id.namespace), ",")  # pyright: ignore[reportPrivateUsage]
        writer.line("service_target=", _models._quote(service.id.name), ",")  # pyright: ignore[reportPrivateUsage]
        if service.version is not None:
            writer.line("version=", _models._quote(service.version), ",")  # pyright: ignore[reportPrivateUsage]
        # restXml applies the namespace to payloads that don't declare their own.
        xml_namespace = service.get_trait(_XML_NAMESPACE)
        if isinstance(xml_namespace, Mapping) and isinstance(
            uri := xml_namespace.get("uri"), str
        ):
            writer.line("xml_namespace=", _models._quote(uri), ",")  # pyright: ignore[reportPrivateUsage]
        writer.line(
            "service_schema=",
            TypeReference(plan.symbols.schema_name(service.id), schemas),
            ",",
        )
    writer.line(")")
    writer.line()
    writer.line()
    if not any(
        integration.write_config(writer, config) for integration in integrations
    ):
        _write_core_config(writer, config)
    writer.line()
    writer.line()
    writer.line(
        "Plugin: ", _TYPE_ALIAS, " = ", _CALLABLE, "[[", mode.config, "], None]"
    )
    writer.line(
        _models._quote(  # pyright: ignore[reportPrivateUsage]
            "A callable that customizes the client configuration."
        )
    )


def _write_core_config(writer: PythonWriter, config: ConfigPlan) -> None:
    service, mode, endpoints, bdd = (
        config.service,
        config.mode,
        config.endpoints,
        config.bdd,
    )
    client_protocol = _generic(_core("ClientProtocol", "interfaces"), _ANY, _ANY)
    interceptor = _generic(_core("Interceptor", "interceptors"), *_ANY4)
    endpoint_resolver = _join(mode.endpoint_resolver)
    auth_schemes = ("dict[", _SHAPE_ID, ", ", mode.auth_scheme, "]")
    schemes = config.auth_schemes
    auth_fields = [field for scheme in schemes for field in scheme.fields]
    retry = (_RETRY_STRATEGY, " | ", _RETRY_STRATEGY_OPTIONS)
    fields: tuple[tuple[str, tuple[str | TypeReference, ...], str], ...] = (
        *(
            (
                field.name,
                field.async_annotation if mode.is_async else field.annotation,
                field.documentation,
            )
            for field in auth_fields
        ),
        (
            "auth_scheme_resolver",
            (_AUTH_SCHEME_RESOLVER,),
            "Determines the auth scheme for each operation.",
        ),
        ("auth_schemes", auth_schemes, "Auth schemes by auth scheme ID."),
        (
            "endpoint_resolver",
            endpoint_resolver,
            "Resolves the endpoint of each operation.",
        ),
        (
            "endpoint_uri",
            ("str | ", _URI, " | None"),
            "The endpoint URI, read by the endpoint rules as `SDK::Endpoint`.",
        ),
        (
            "interceptors",
            ("list[", interceptor, "]"),
            "Hooks called during the execution of a request.",
        ),
        (
            "protocol",
            (client_protocol,),
            "Serializes requests and deserializes responses.",
        ),
        (
            "retry_strategy",
            (*retry, " | None"),
            "The retry strategy, or options to create one.",
        ),
        (
            "transport",
            (mode.transport_type,),
            "Sends requests, such as an HTTP client.",
        ),
        *(
            (field.attribute, (field.type, " | None"), field.documentation)
            for field in endpoints.client_context_fields
        ),
        *(
            ((HOST_PREFIX_FIELD[0], ("bool | None",), HOST_PREFIX_FIELD[1]),)
            if config.host_prefix
            else ()
        ),
        *(
            (name, (kind,), docs)
            for name, kind, _, docs in REQUEST_COMPRESSION_FIELDS
            if config.request_compression
        ),
    )
    params: tuple[tuple[str, tuple[str | TypeReference, ...]], ...] = (
        *(
            (
                field.name,
                field.async_annotation if mode.is_async else field.annotation,
            )
            for field in auth_fields
        ),
        ("auth_scheme_resolver", (_AUTH_SCHEME_RESOLVER, " | None")),
        ("auth_schemes", (*auth_schemes, " | None")),
        ("endpoint_resolver", (*endpoint_resolver, " | None")),
        ("endpoint_uri", ("str | ", _URI, " | None")),
        ("interceptors", ("list[", interceptor, "] | None")),
        (
            "protocol",
            (
                client_protocol,
                " | ",
                _generic(_PROTOCOL_CONSTRUCTOR, client_protocol),
                " | None",
            ),
        ),
        ("retry_strategy", (*retry, " | None")),
        ("transport", (mode.transport_type, " | None")),
        *(
            (field.attribute, (field.type, " | None"))
            for field in endpoints.client_context_fields
        ),
        *(((HOST_PREFIX_FIELD[0], ("bool | None",)),) if config.host_prefix else ()),
        *(
            (name, (kind, " | None"))
            for name, kind, _, _ in REQUEST_COMPRESSION_FIELDS
            if config.request_compression
        ),
    )
    overrides = f"{mode.config}Overrides"
    writer.line("class ", overrides, "(", _TYPED_DICT, ", total=False):")
    with writer.indent():
        writer.line(_models._quote(f"Field values accepted by {mode.config}."))  # pyright: ignore[reportPrivateUsage]
        writer.line()
        for name, annotation in params:
            # The client's own parameters shadow a field of the same name.
            if name not in ("config", "plugins"):
                writer.line(name, ": ", *annotation)
    writer.line()
    writer.line()
    writer.line("@", _DATACLASS, "(init=False)")
    writer.line("class ", mode.config, ":")
    with writer.indent():
        writer.line(_models._quote(f"Configuration for {mode.client}."))  # pyright: ignore[reportPrivateUsage]
        for name, annotation, docs in fields:
            writer.line()
            writer.line(name, ": ", *annotation)
            writer.line(_models._quote(docs))  # pyright: ignore[reportPrivateUsage]
        writer.line()
        writer.line("def __init__(")
        with writer.indent():
            writer.line("self,")
            writer.line("*,")
            for name, annotation in params:
                writer.line(name, ": ", *annotation, " = None,")
        writer.line(") -> None:")
        with writer.indent():
            for field in auth_fields:
                default = field.async_default if mode.is_async else field.default
                writer.line(
                    "self.",
                    field.name,
                    " = ",
                    field.name,
                    *((" or ", *default) if default else ()),
                )
            # The default resolver orders each operation's effective auth schemes,
            # so an operation with noAuth first, such as one with @auth([]), is
            # sent unsigned.
            writer.line(
                "self.auth_scheme_resolver = auth_scheme_resolver or ",
                _DEFAULT_AUTH_RESOLVER,
                "()",
            )
            if not schemes:
                writer.line("self.auth_schemes = auth_schemes or {}")
            else:
                writer.line("self.auth_schemes = auth_schemes or {")
                with writer.indent():
                    for scheme in schemes:
                        build = scheme.async_scheme if mode.is_async else scheme.scheme
                        writer.line(
                            _SHAPE_ID,
                            "(",
                            _models._quote(str(scheme.scheme_id)),  # pyright: ignore[reportPrivateUsage]
                            "): ",
                            *build(service.get_trait(scheme.scheme_id)),
                            ",",
                        )
                writer.line("}")
            writer.line(
                "self.endpoint_resolver = endpoint_resolver or ",
                *endpoints.default_resolver(bdd),
            )
            writer.line("self.endpoint_uri = endpoint_uri")
            writer.line("self.interceptors = interceptors or []")
            writer.line("if isinstance(protocol, type):")
            with writer.indent():
                writer.line("protocol = protocol(_PROTOCOL_SETTINGS)")
            writer.line(
                "self.protocol = ",
                _CAST,
                "(",
                client_protocol,
                ", protocol) or ",
                mode.protocol,
                "(_PROTOCOL_SETTINGS)",
            )
            writer.line("self.retry_strategy = retry_strategy")
            writer.line("self.transport = transport or ", mode.transport, "()")
            for field in endpoints.client_context_fields:
                writer.line("self.", field.attribute, " = ", field.attribute)
            if config.host_prefix:
                writer.line("self.", HOST_PREFIX_FIELD[0], " = ", HOST_PREFIX_FIELD[0])
            if config.request_compression:
                for name, _, default, _ in REQUEST_COMPRESSION_FIELDS:
                    writer.line(
                        "self.",
                        name,
                        " = ",
                        default,
                        " if ",
                        name,
                        " is None else ",
                        name,
                    )
        if schemes:
            writer.line()
            writer.line(
                "def set_auth_scheme(self, scheme: ", mode.auth_scheme, ") -> None:"
            )
            with writer.indent():
                writer.line(
                    _models._quote(  # pyright: ignore[reportPrivateUsage]
                        "Set an auth scheme under its scheme ID."
                    )
                )
                writer.line("self.auth_schemes[scheme.scheme_id] = scheme")


def _items(references: tuple[TypeReference, ...]) -> tuple[str | TypeReference, ...]:
    # The items of a tuple literal, with the trailing comma a single item needs.
    parts: list[str | TypeReference] = []
    for reference in references:
        if parts:
            parts.append(", ")
        parts.append(reference)
    if len(references) == 1:
        parts.append(",")
    return tuple(parts)


def _list_items(
    references: tuple[TypeReference, ...],
) -> tuple[str | TypeReference, ...]:
    # The items of a list literal, which needs no trailing comma.
    parts: list[str | TypeReference] = []
    for reference in references:
        if parts:
            parts.append(", ")
        parts.append(reference)
    return tuple(parts)


def _join(references: tuple[TypeReference, ...]) -> tuple[str | TypeReference, ...]:
    parts: list[str | TypeReference] = []
    for reference in references:
        if parts:
            parts.append(" | ")
        parts.append(reference)
    return tuple(parts)


def _write_client(
    writer: PythonWriter,
    plan: ClientPlan,
    mode: ClientMode,
    config_module: str,
    service: _model.ServiceShape,
    paginators: tuple[_pagination.PaginatorPlan | None, ...],
    waiters: tuple[tuple[_waiters.WaiterPlan, ...], ...],
    integrations: Sequence[CodegenIntegration],
) -> None:
    config = TypeReference(mode.config, config_module)
    plugin = TypeReference("Plugin", config_module)
    models = TypeReference("models", plan.settings.import_name)
    writer.line("class ", mode.client, "(", _generic(mode.client_base, config), "):")
    with writer.indent():
        _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
            writer,
            _models._documentation(  # pyright: ignore[reportPrivateUsage]
                service, _docs.documentation_is_html(service)
            )
            or f"Client for {service.id.name}.",
        )
        writer.line()
        plugins = [
            reference
            for integration in integrations
            for reference in integration.client_plugins(
                plan, mode, plan.settings.import_name
            )
        ]
        if plugins:
            writer.line("_client_plugins = (", *_items(tuple(plugins)), ")")
            writer.line()
        overrides = TypeReference(f"{mode.config}Overrides", config_module)
        writer.line("def __init__(")
        with writer.indent():
            writer.line("self,")
            writer.line("config: ", config, " | None = None,")
            writer.line("plugins: list[", plugin, "] | None = None,")
            writer.line("**inputs: ", _UNPACK, "[", overrides, "],")
        writer.line(") -> None:")
        with writer.indent():
            writer.line("super().__init__(config, plugins, **inputs)")
        for operation, export, paginator, operation_waiters in zip(
            plan.operations, plan.models.operations, paginators, waiters, strict=True
        ):
            streams = _event_streams(plan, operation)
            if streams[0] is not None and not mode.is_async:
                # As in the Java generator, sync clients only receive event streams,
                # so they leave out operations that send them.
                continue
            operation_plugins = tuple(
                reference
                for integration in integrations
                for reference in integration.operation_plugins(plan, mode, operation)
            )
            _write_operation(
                writer,
                plan,
                mode,
                operation,
                export.name,
                models,
                plugin,
                streams,
                operation_plugins,
            )
            if paginator is not None:
                _write_paginator(
                    writer,
                    plan,
                    mode,
                    operation,
                    export.name,
                    models,
                    plugin,
                    paginator,
                )
            for waiter in operation_waiters:
                _write_waiter(
                    writer, plan, mode, operation, export.name, models, plugin, waiter
                )
        writer.line()
        create = _new_config(mode, config, integrations)
        define = "async def " if create[0] == "await " else "def "
        writer.line(
            define, "_new_config(self, inputs: dict[str, ", _ANY, "]) -> ", config, ":"
        )
        with writer.indent():
            writer.line("return ", *create, "(**inputs)")
        for integration in integrations:
            integration.write_client_methods(writer, plan, mode, config)


def _write_operation(
    writer: PythonWriter,
    plan: ClientPlan,
    mode: ClientMode,
    operation: OperationPlan,
    constant: str,
    models: TypeReference,
    plugin: TypeReference,
    streams: tuple[str | None, str | None] = (None, None),
    default_plugins: tuple[TypeReference, ...] = (),
) -> None:
    name = operation.method_name
    input_name = operation.input_name
    input_event, output_event = streams
    dict_name = (
        plan.models.async_input_dict_names.get(operation.operation.input)
        if mode.is_async
        else None
    ) or plan.models.input_dict_names[operation.operation.input]
    output: tuple[str | TypeReference, ...] = (models, ".", operation.output_name)
    returns = f"An instance of `{operation.output_name}`."
    if input_event is not None and output_event is not None:
        output = (
            _DUPLEX_STREAM,
            *("[", models, ".", input_event, ", ", models, ".", output_event),
            *(", ", *output, "]"),
        )
        returns = "An `AsyncDuplexEventStream` that sends and receives events."
    elif input_event is not None:
        output = (_INPUT_STREAM, "[", models, ".", input_event, ", ", *output, "]")
        returns = "An `AsyncInputEventStream` that sends events."
    elif output_event is not None:
        stream = _OUTPUT_STREAM if mode.is_async else _SYNC_OUTPUT_STREAM
        output = (stream, "[", models, ".", output_event, ", ", *output, "]")
        returns = f"An `{stream.name}` that receives events."
    plugins: tuple[str | TypeReference, ...] = (
        "plugins: list[",
        plugin,
        "] | None = None",
    )
    define = "async def " if mode.is_async else "def "
    docs = _models._documentation(  # pyright: ignore[reportPrivateUsage]
        operation.operation,
        _docs.documentation_is_html(plan.selection.service),
    )
    writer.line()
    writer.line("@", _OVERLOAD)
    writer.line(define, name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line(
            "request: ", models, ".", input_name, " | ", models, ".", dict_name, ","
        )
        writer.line("/,")
        writer.line("*,")
        writer.line(*plugins, ",")
    writer.line(") -> ", *output, ": ...")
    writer.line()
    writer.line("@", _OVERLOAD)
    writer.line(define, name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line("/,")
        writer.line("*,")
        writer.line(*plugins, ",")
        writer.line("**kwargs: ", _UNPACK, "[", models, ".", dict_name, "],")
    writer.line(") -> ", *output, ":")
    with writer.indent():
        _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
            writer,
            (docs or f"Invokes the {operation.operation.id.name} operation.")
            + _format_docs(
                args=(
                    (
                        "plugins",
                        "Callables that change the configuration for this call only.",
                    ),
                ),
                returns=returns,
            ),
        )
    writer.line()
    writer.line(define, name, "(")
    with writer.indent():
        writer.line("self, /, *args: object, ", *plugins, ", **kwargs: object")
    writer.line(") -> ", *output, ":")
    with writer.indent():
        if streams == (None, None):
            writer.line("return ", "await " if mode.is_async else "", "self._invoke(")
        else:
            writer.line(
                "pipeline, call = ",
                "await " if mode.is_async else "",
                "self._prepare_call(",
            )
        with writer.indent():
            writer.line(
                "self._select_input(", models, ".", constant, ", args, kwargs),"
            )
            writer.line(models, ".", constant, ",")
            writer.line("[", *_list_items(default_plugins), "],")
            writer.line("plugins,")
        writer.line(")")
        if streams == (None, None):
            return

        def deserializer(event: str) -> tuple[str | TypeReference, ...]:
            return (models, "._", event, "Deserializer().deserialize")

        if input_event is not None and output_event is not None:
            writer.line("return await pipeline.duplex_stream(")
            with writer.indent():
                writer.line("call,")
                writer.line(models, ".", input_event, ",")
                writer.line(models, ".", output_event, ",")
                writer.line(
                    *deserializer(output_event),
                    ",  # pyright: ignore[reportPrivateUsage]",
                )
            writer.line(")")
        elif input_event is not None:
            writer.line(
                "return await pipeline.input_stream(call, ",
                models,
                ".",
                input_event,
                ")",
            )
        else:
            assert output_event is not None  # noqa: S101 - one side streams
            writer.line(
                "return ",
                "await " if mode.is_async else "",
                "pipeline.output_stream(",
            )
            with writer.indent():
                writer.line("call,")
                writer.line(models, ".", output_event, ",")
                writer.line(
                    *deserializer(output_event),
                    ",  # pyright: ignore[reportPrivateUsage]",
                )
            writer.line(")")


def _event_streams(
    plan: ClientPlan, operation: OperationPlan
) -> tuple[str | None, str | None]:
    """The declaration names of an operation's input and output event streams."""
    names: list[str | None] = []
    for io in (operation.operation.input, operation.operation.output):
        name = None
        for member in plan.model.get_shape(io).members.values():
            target = plan.model.get_target(member)
            if target.type is _model.ShapeType.UNION and target.has_trait("streaming"):
                name = plan.symbols.declaration_name(target.id)
        names.append(name)
    return names[0], names[1]


def _write_paginator(
    writer: PythonWriter,
    plan: ClientPlan,
    mode: ClientMode,
    operation: OperationPlan,
    constant: str,
    models: TypeReference,
    plugin: TypeReference,
    paginator: _pagination.PaginatorPlan,
) -> None:
    # A plain def in both modes: the async paginator is iterated, not awaited.
    name = paginator.method_name
    dict_name = (
        plan.models.async_input_dict_names.get(operation.operation.input)
        if mode.is_async
        else None
    ) or plan.models.input_dict_names[operation.operation.input]
    page: tuple[str | TypeReference, ...] = (models, ".", operation.output_name)
    if paginator.item_type is None:
        runtime = _core(
            "AsyncPaginator" if mode.is_async else "Paginator",
            "aio.pagination" if mode.is_async else "pagination",
        )
        result: tuple[str | TypeReference, ...] = (runtime, "[", *page, "]")
    else:
        runtime = _core(
            "AsyncItemPaginator" if mode.is_async else "ItemPaginator",
            "aio.pagination" if mode.is_async else "pagination",
        )
        item = _lazy_type(paginator.item_type, models)
        result = (runtime, "[", *page, ", ", *item, "]")
    plugins: tuple[str | TypeReference, ...] = (
        "plugins: list[",
        plugin,
        "] | None = None",
    )
    # An SDK option, never sent to the service.
    stop = "stop_on_same_token: bool = True"
    docs = (
        f"Iterates the pages of the {operation.operation.id.name} operation.\n\n"
        "Each page is the output of one call, sent as iteration reaches it. "
        "The request's token starts the first page. Pagination ends at a page "
        "with no token or an empty one. By default, it also ends, normally, at a "
        "page whose token equals the one its request sent, including the starting "
        "token."
    )
    if paginator.items is not None:
        docs += " `items()` iterates the items of each page instead."
    docs += _format_docs(
        args=(
            (
                "plugins",
                "Callables that change the configuration for each call of this "
                "traversal only.",
            ),
            (
                "stop_on_same_token",
                "Whether to end pagination at a page whose token equals, by value, "
                "the one its request sent. Set to False to keep requesting pages "
                "when tokens repeat, such as when polling for new results. A page "
                "with no token, or an empty one, still ends pagination. This "
                "option is not sent to the service.",
            ),
        ),
        returns=f"An iterator of `{operation.output_name}` pages.",
    )
    writer.line()
    writer.line("@", _OVERLOAD)
    writer.line("def ", name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line(
            "request: ",
            models,
            ".",
            operation.input_name,
            " | ",
            models,
            ".",
            dict_name,
            ",",
        )
        writer.line("/,")
        writer.line("*,")
        writer.line(*plugins, ",")
        writer.line(stop, ",")
    writer.line(") -> ", *result, ": ...")
    writer.line()
    writer.line("@", _OVERLOAD)
    writer.line("def ", name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line("/,")
        writer.line("*,")
        writer.line(*plugins, ",")
        writer.line(stop, ",")
        writer.line("**kwargs: ", _UNPACK, "[", models, ".", dict_name, "],")
    writer.line(") -> ", *result, ":")
    with writer.indent():
        _models._write_docstring(writer, docs)  # pyright: ignore[reportPrivateUsage]
    writer.line()
    writer.line("def ", name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line("/,")
        writer.line("*args: object,")
        writer.line(*plugins, ",")
        writer.line(stop, ",")
        writer.line("**kwargs: object,")
    writer.line(") -> ", *result, ":")
    with writer.indent():
        writer.line("return ", runtime, "(")
        with writer.indent():
            writer.line("self._build_input(")
            with writer.indent():
                writer.line(
                    "self._select_input(", models, ".", constant, ", args, kwargs),"
                )
                writer.line(models, ".", constant, ",")
            writer.line("),")
            writer.line("self.", operation.method_name, ",")
            writer.line("plugins,")
            writer.line(
                "input_token=",
                _models._quote(paginator.input_token),  # pyright: ignore[reportPrivateUsage]
                ",  # noqa: S106 - a member name, not a secret",
            )
            writer.line("output_token=", _path(paginator.output_token), ",")
            if paginator.items is not None:
                writer.line("items=", _path(paginator.items), ",")
            writer.line("stop_on_same_token=stop_on_same_token,")
        writer.line(")")


def _write_waiter(
    writer: PythonWriter,
    plan: ClientPlan,
    mode: ClientMode,
    operation: OperationPlan,
    constant: str,
    models: TypeReference,
    plugin: TypeReference,
    waiter: _waiters.WaiterPlan,
) -> None:
    name = waiter.method_name
    dict_name = (
        plan.models.async_input_dict_names.get(operation.operation.input)
        if mode.is_async
        else None
    ) or plan.models.input_dict_names[operation.operation.input]
    define = "async def " if mode.is_async else "def "
    runtime = (
        _core("wait_async", "aio.waiters")
        if mode.is_async
        else _core("wait", "waiters")
    )
    result: tuple[str | TypeReference, ...] = (
        models,
        ".",
        operation.output_name,
        " | None",
    )
    options: tuple[tuple[str | TypeReference, ...], ...] = (
        ("plugins: list[", plugin, "] | None = None"),
        ("max_wait_time: float",),
        ("min_delay: float | None = None",),
        ("max_delay: float | None = None",),
    )
    docs = (
        f"Polls `{operation.method_name}` until the {waiter.name} waiter succeeds "
        "or fails."
    )
    if waiter.deprecated:
        docs += " This waiter is deprecated."
    if waiter.documentation:
        docs = f"{waiter.documentation}\n\n{docs}"
    docs += _format_docs(
        args=(
            ("plugins", "Callables that change the configuration for each attempt."),
            ("max_wait_time", "Maximum seconds to wait, including requests."),
            (
                "min_delay",
                f"Minimum seconds between attempts. Defaults to {waiter.min_delay}.",
            ),
            (
                "max_delay",
                f"Maximum seconds between attempts. Defaults to {waiter.max_delay}.",
            ),
        ),
        returns=(
            f"The matching `{operation.output_name}`, or None if the waiter "
            "succeeded on an error."
        ),
        raises=(
            ("ValueError", "If a time is invalid."),
            (
                "WaiterFailureError",
                "If the resource reached a failed state or an attempt raised an "
                "error the waiter doesn't expect, such as a connection error. See "
                "`last_error`.",
            ),
            (
                "WaiterTimeoutError",
                "If the waiter didn't finish within `max_wait_time`.",
            ),
        ),
    )
    writer.line()
    writer.line("@", _OVERLOAD)
    writer.line(define, name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line(
            "request: ",
            models,
            ".",
            operation.input_name,
            " | ",
            models,
            ".",
            dict_name,
            ",",
        )
        writer.line("/,")
        writer.line("*,")
        for option in options:
            writer.line(*option, ",")
    writer.line(") -> ", *result, ": ...")
    writer.line()
    writer.line("@", _OVERLOAD)
    writer.line(define, name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line("/,")
        writer.line("*,")
        for option in options:
            writer.line(*option, ",")
        writer.line("**kwargs: ", _UNPACK, "[", models, ".", dict_name, "],")
    writer.line(") -> ", *result, ":")
    with writer.indent():
        _models._write_docstring(writer, docs)  # pyright: ignore[reportPrivateUsage]
    writer.line()
    writer.line(define, name, "(")
    with writer.indent():
        writer.line("self,")
        writer.line("/,")
        writer.line("*args: object,")
        for option in options:
            writer.line(*option, ",")
        writer.line("**kwargs: object,")
    writer.line(") -> ", *result, ":")
    with writer.indent():
        writer.line("return ", "await " if mode.is_async else "", runtime, "(")
        with writer.indent():
            writer.line("self._build_input(")
            with writer.indent():
                writer.line(
                    "self._select_input(", models, ".", constant, ", args, kwargs),"
                )
                writer.line(models, ".", constant, ",")
            writer.line("),")
            writer.line(models, ".", constant, ",")
            writer.line("self.", operation.method_name, ",")
            writer.line(_models._quote(waiter.name), ",")  # pyright: ignore[reportPrivateUsage]
            writer.line("plugins,")
            writer.line("max_wait_time=max_wait_time,")
            writer.line("min_delay=min_delay,")
            writer.line("max_delay=max_delay,")
        writer.line(")")


def _format_docs(
    *,
    args: Sequence[tuple[str, str]],
    returns: str,
    raises: Sequence[tuple[str, str]] = (),
) -> str:
    """Google style sections for a method's docstring, as the Java generator writes.

    Each entry is wrapped here with its indent, since ``_write_docstring`` drops
    the indent of the lines it wraps.
    """
    lines = ["", "", "Args:"]
    for name, description in args:
        lines.append(f"    {name}:")
        lines.append(_indented(description, " " * 8, " " * 8))
    lines += ["", "Returns:", _indented(returns, " " * 4, " " * 4)]
    if raises:
        lines += ["", "Raises:"]
        lines += [
            _indented(f"{name}: {description}", " " * 4, " " * 8)
            for name, description in raises
        ]
    return "\n".join(lines)


def _indented(text: str, first: str, rest: str) -> str:
    return fill(
        text,
        width=_models._DOCSTRING_WIDTH,  # pyright: ignore[reportPrivateUsage]
        initial_indent=first,
        subsequent_indent=rest,
        break_long_words=False,
        break_on_hyphens=False,
    )


def _path(names: tuple[str, ...]) -> str:
    quoted = [_models._quote(name) for name in names]  # pyright: ignore[reportPrivateUsage]
    return f"({quoted[0]},)" if len(quoted) == 1 else f"({', '.join(quoted)})"


def _lazy_type(
    reference: TypeReference, models: TypeReference
) -> tuple[str | TypeReference, ...]:
    """Write a type with model types as attributes of the lazily loaded models."""
    models_module = f"{models.module}.{models.name}"
    parts: list[str | TypeReference] = []
    pending: list[str | TypeReference] = [reference]
    while pending:
        part = pending.pop()
        if isinstance(part, str):
            parts.append(part)
            continue
        if part.module is None:
            parts.append("None")
            continue
        if part.module == models_module:
            parts.extend((models, ".", part.name))
        else:
            parts.append(
                TypeReference(part.name, part.module, dependencies=part.dependencies)
            )
        if part.nullable:
            pending.append(" | None")
        if part.arguments:
            pending.append("]")
            for index in range(len(part.arguments) - 1, -1, -1):
                pending.append(part.arguments[index])
                if index:
                    pending.append(", ")
            pending.append("[")
    return tuple(parts)
