# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of sync and async client and config modules."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from textwrap import fill
from typing import TYPE_CHECKING, Final

from . import (
    _auth,
    _conformance_tests,
    _docs,
    _endpoint_tests,
    _endpoints,
    _package,
    _pagination,
    _protocol_tests,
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
    *,
    protocol_fields: frozenset[str] = frozenset(),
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
        service,
    )
    if any(_event_streams(plan, op) != (None, None) for op in plan.operations):
        # The event stream codec comes with smithy-aws-core's eventstream extra.
        context.dependencies.add(
            replace(_dependencies.SMITHY_AWS_CORE, extras=("eventstream",))
        )
    schemes = _auth_schemes(service, integrations)
    if schemes:
        _write_auth(
            context.files.python_module(
                f"src/{directory}/auth.py", f"{import_name}.auth"
            ),
            plan,
            service,
            schemes,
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
                auth_schemes=schemes,
                protocol_settings="_PROTOCOL_SETTINGS",
                protocol_fields=protocol_fields | protocol.settings,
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
    _conformance_tests.write_conformance_tests(context, plan, sync.client, aio.client)
    _protocol_tests.write_protocol_tests(
        context,
        plan,
        protocol,
        TypeReference(aio.client, f"{import_name}.aio.client"),
        _new_config(aio, aio_config, integrations),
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
    title = _package.readme_title(service, context.settings.package)
    description = (
        context.settings.package_description or f"Python client for {service.title}"
    )
    readme = _package.default_readme(
        title,
        description,
        _models._documentation(  # pyright: ignore[reportPrivateUsage]
            service, _docs.documentation_is_html(service)
        ),
    )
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


def auth_scheme_resolver(config: ConfigPlan) -> TypeReference:
    """The config's default auth scheme resolver."""
    if config.auth_schemes:
        return TypeReference(
            _AUTH_RESOLVER_NAME, f"{config.plan.settings.import_name}.auth"
        )
    return _DEFAULT_AUTH_RESOLVER


def protocol_docs(mode: ClientMode) -> str:
    """The documentation of the config's ``protocol`` field."""
    return (
        "Pass a protocol class reference from smithy_aws_core.aio.protocols to select "
        "the protocol, e.g. protocol=AsyncAwsJson10ClientProtocol. For custom "
        "protocols a protocol instance may also be passed."
        if mode.is_async
        else "Pass a protocol class reference from smithy_aws_core.protocols to select "
        "the protocol, e.g. protocol=AwsJson10ClientProtocol. For custom "
        "protocols a protocol instance may also be passed."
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
_PLUGINS_DOCS: Final = (
    "A list of callables that modify the configuration dynamically. Changes made "
    "by these plugins only apply for the duration of the operation execution and "
    "will not affect any other operation invocations."
)
# The Java generator's paginator and waiter docs, which it writes without rewrapping.
_PAGINATOR_DOCS: Final = """\
Iterates the pages of the {operation} operation.

Takes the same request as `{method}`, and checks it now, but sends nothing until \
iteration starts. Each page is the output of one call. The request's token, if any, \
starts the first page. Pagination ends at a page with no token or an empty one. By \
default, it also ends, normally, at a page whose token equals the one its request \
sent, including the starting token.{items}

Args:
    plugins:
        A list of callables that modify the configuration dynamically.
        They apply to each call of this iteration only, and will not
        affect any other operation invocations.
    stop_on_same_token:
        Whether to end pagination at a page whose token equals, by
        value, the one its request sent. Set to False to keep requesting
        pages when tokens repeat, such as when polling for new results.
        A page with no token, or an empty one, still ends pagination.
        This option is not sent to the service.

Returns:
    An iterator of `{output}` pages."""
_WAITER_DOCS: Final = """\
Polls `{method}` until the {waiter} waiter succeeds or fails.{deprecated}

Args:
    plugins:
        A list of callables that modify the configuration for each
        attempt.
    max_wait_time:
        Maximum seconds to wait, including requests.
    min_delay:
        Minimum seconds between attempts. Defaults to {min_delay}.
    max_delay:
        Maximum seconds between attempts. Defaults to {max_delay}.

Returns:
    The matching `{output}`, or None if the waiter succeeded on an error.

Raises:
    ValueError: If a time is invalid.
    WaiterFailureError: If the resource reached a failed state or an
        attempt raised an error the waiter doesn't expect, such as a
        connection error. See `last_error`.
    WaiterTimeoutError: If the waiter didn't finish within `max_wait_time`."""
_CALLABLE: Final = _typing("Callable")
_TYPE_ALIAS: Final = _typing("TypeAlias")
_UNION: Final = _typing("Union")
_DATACLASS: Final = TypeReference("dataclass", "dataclasses")
_IMPORT_MODULE: Final = TypeReference("import_module", "importlib")
_PROTOCOL_SETTINGS: Final = _core("ProtocolSettings", "interfaces")
_PROTOCOL_CONSTRUCTOR: Final = _core("ProtocolConstructor", "interfaces")
_URI: Final = _core("URI", "interfaces")
_HTTP_REQUEST_CONFIGURATION: Final = _http("HTTPRequestConfiguration", "interfaces")
_AUTH_SCHEME_RESOLVER: Final = _core("AuthSchemeResolver", "interfaces.auth")
_DEFAULT_AUTH_RESOLVER: Final = _core("DefaultAuthResolver", "auth")
_RETRY_STRATEGY: Final = _core("RetryStrategy", "interfaces.retries")
_RETRY_STRATEGY_OPTIONS: Final = _core("RetryStrategyOptions", "retries")
_SHAPE_ID: Final = _core("ShapeID", "shapes")

type _Parts = tuple[str | TypeReference, ...]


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
_AUTH: Final = _model.ShapeId("smithy.api", "auth")
_AUTH_RESOLVER_NAME: Final = "HTTPAuthSchemeResolver"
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
        "Disable compression on operations that advertise support.",
    ),
    (
        "request_min_compression_size_bytes",
        "int",
        "10240",
        "Minimum buffered request size for automatic compression; zero compresses all.",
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
        "http_request_config",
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
    _write_interceptor_type(writer, config)
    arguments: list[str | TypeReference] = [
        "namespace=",
        _models._quote(service.id.namespace),  # pyright: ignore[reportPrivateUsage]
        ", service_target=",
        _models._quote(service.id.name),  # pyright: ignore[reportPrivateUsage]
    ]
    if "version" in config.protocol_fields and service.version is not None:
        arguments += (", version=", _models._quote(service.version))  # pyright: ignore[reportPrivateUsage]
    # restXml applies the namespace to payloads that don't declare their own.
    xml_namespace = service.get_trait(_XML_NAMESPACE)
    if (
        "xml_namespace" in config.protocol_fields
        and isinstance(xml_namespace, Mapping)
        and isinstance(uri := xml_namespace.get("uri"), str)
    ):
        arguments += (", xml_namespace=", _models._quote(uri))  # pyright: ignore[reportPrivateUsage]
    arguments += (
        ", service_schema=",
        TypeReference(plan.symbols.schema_name(service.id), schemas),
    )
    writer.line(
        config.protocol_settings, " = ", _PROTOCOL_SETTINGS, "(", *arguments, ")"
    )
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
    _models._write_docstring(writer, PLUGIN_DOCS)  # pyright: ignore[reportPrivateUsage]


def _write_interceptor_type(writer: PythonWriter, config: ConfigPlan) -> None:
    # The union names every operation's input and output, so it only exists for type
    # checkers: importing the config builds no models.
    operations = config.plan.operations
    models = "..models" if config.mode.is_async else ".models"
    names = sorted(
        {name for op in operations for name in (op.input_name, op.output_name)}
    )
    writer.line("if ", _TYPE_CHECKING, ":")
    with writer.indent():
        writer.line("from smithy_core.interceptors import Interceptor")
        if names:
            writer.line("from ", models, " import (")
            with writer.indent():
                for name in names:
                    writer.line(name, ",")
            writer.line(")")
        writer.line()
        writer.line("_ServiceInterceptor = ", _UNION, "[")
        with writer.indent():
            for operation in operations:
                writer.line(
                    "Interceptor[",
                    operation.input_name,
                    ", ",
                    operation.output_name,
                    ", ",
                    _ANY,
                    ", ",
                    _ANY,
                    "],",
                )
            if not operations:
                writer.line(
                    "Interceptor[", _ANY, ", ", _ANY, ", ", _ANY, ", ", _ANY, "],"
                )
        writer.line("]")
    writer.line("else:")
    with writer.indent():
        writer.line("_ServiceInterceptor = ", _ANY)
    writer.line()


PLUGIN_DOCS: Final = (
    "A callable that customizes a client configuration. Service-level plugins are "
    "applied once to the base configuration inherited by every operation. "
    "Operation-level plugins apply only to a single operation invocation."
)
INTERCEPTORS_DOCS: Final = (
    "The list of interceptors, which are hooks that are called during the execution "
    "of a request."
)
ENDPOINT_RESOLVER_DOCS: Final = (
    "The endpoint resolver used to resolve the final endpoint per-operation based on "
    "the configuration."
)
AUTH_SCHEMES_DOCS: Final = "A map of auth scheme ids to auth schemes."
AUTH_SCHEME_RESOLVER_DOCS: Final = (
    "An auth scheme resolver that determines the auth scheme for each operation."
)
_RETRY_STRATEGY_DOCS: Final = (
    "The retry strategy or options for configuring retry behavior. Can be either a "
    "configured RetryStrategy or RetryStrategyOptions to create one."
)
_TRANSPORT_DOCS: Final = (
    "The transport to use to send requests (e.g. an HTTP client). Operations with "
    "bidirectional event streams require a AsyncDuplexClientTransport, such as "
    "AWSCRTHTTPClient. Transports are assumed not to support duplex streaming "
    "unless they explicitly set SUPPORTS_DUPLEX_STREAMING to True."
)
_SET_AUTH_SCHEME_DOCS: Final = """\
Sets the implementation of an auth scheme.

Using this method ensures the correct key is used.

Args:
    scheme:
        The auth scheme to add."""


def _write_core_config(writer: PythonWriter, config: ConfigPlan) -> None:
    service, mode, endpoints, bdd = (
        config.service,
        config.mode,
        config.endpoints,
        config.bdd,
    )
    client_protocol = _generic(_core("ClientProtocol", "interfaces"), _ANY, _ANY)
    endpoint_resolver = _join(mode.endpoint_resolver)
    auth_schemes = ("dict[", _SHAPE_ID, ", ", mode.auth_scheme, "]")
    schemes = config.auth_schemes
    retry = (_RETRY_STRATEGY, " | ", _RETRY_STRATEGY_OPTIONS)

    def plain(name: str) -> Callable[[], None]:
        return lambda: writer.line("self.", name, " = ", name)

    def write_auth_schemes() -> None:
        if not schemes:
            writer.line("self.auth_schemes = auth_schemes or {}")
            return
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

    def write_protocol() -> None:
        writer.line("if isinstance(protocol, type):")
        with writer.indent():
            writer.line("protocol = protocol(_PROTOCOL_SETTINGS)")
        writer.line(
            "self.protocol = ",
            _CAST,
            '("ClientProtocol[Any, Any]", protocol) or ',
            mode.protocol,
            "(_PROTOCOL_SETTINGS)",
        )

    def defaulted(name: str, default: _Parts) -> Callable[[], None]:
        return lambda: writer.line("self.", name, " = ", name, " or ", *default)

    def compression(name: str, default: str) -> Callable[[], None]:
        return lambda: writer.line(
            "self.", name, " = ", name, " if ", name, " is not None else ", default
        )

    # (name, field annotation, parameter annotation, documentation, initializer)
    properties: list[tuple[str, _Parts, _Parts, str, Callable[[], None]]] = [
        *(
            (
                field.name,
                field.async_annotation if mode.is_async else field.annotation,
                field.async_annotation if mode.is_async else field.annotation,
                field.documentation,
                defaulted(
                    field.name,
                    field.async_default if mode.is_async else field.default,
                )
                if (field.async_default if mode.is_async else field.default)
                else plain(field.name),
            )
            for scheme in schemes
            for field in scheme.fields
        ),
        (
            "auth_scheme_resolver",
            (_AUTH_SCHEME_RESOLVER,),
            (_AUTH_SCHEME_RESOLVER, " | None"),
            AUTH_SCHEME_RESOLVER_DOCS,
            defaulted("auth_scheme_resolver", (auth_scheme_resolver(config), "()")),
        ),
        (
            "auth_schemes",
            auth_schemes,
            (*auth_schemes, " | None"),
            AUTH_SCHEMES_DOCS,
            write_auth_schemes,
        ),
        (
            "endpoint_resolver",
            endpoint_resolver,
            (*endpoint_resolver, " | None"),
            ENDPOINT_RESOLVER_DOCS,
            defaulted("endpoint_resolver", endpoints.default_resolver(bdd)),
        ),
        (
            "endpoint_uri",
            ("str | ", _URI, " | None"),
            ("str | ", _URI, " | None"),
            "A static URI to route requests to.",
            plain("endpoint_uri"),
        ),
        (
            "http_request_config",
            (_HTTP_REQUEST_CONFIGURATION, " | None"),
            (_HTTP_REQUEST_CONFIGURATION, " | None"),
            "Configuration for individual HTTP requests.",
            plain("http_request_config"),
        ),
        (
            "interceptors",
            ("list[_ServiceInterceptor]",),
            ("list[_ServiceInterceptor] | None",),
            INTERCEPTORS_DOCS,
            lambda: writer.line("self.interceptors = interceptors or []"),
        ),
        (
            "protocol",
            (client_protocol,),
            (
                client_protocol,
                " | ",
                _generic(_PROTOCOL_CONSTRUCTOR, client_protocol),
                " | None",
            ),
            protocol_docs(mode),
            write_protocol,
        ),
        (
            "retry_strategy",
            (*retry, " | None"),
            (*retry, " | None"),
            _RETRY_STRATEGY_DOCS,
            plain("retry_strategy"),
        ),
        (
            "transport",
            (mode.transport_type,),
            (mode.transport_type, " | None"),
            _TRANSPORT_DOCS,
            defaulted("transport", (mode.transport, "()")),
        ),
        *(
            (
                field.attribute,
                (field.type, " | None"),
                (field.type, " | None"),
                field.documentation,
                plain(field.attribute),
            )
            for field in endpoints.client_context_fields
        ),
        *(
            (
                (
                    HOST_PREFIX_FIELD[0],
                    ("bool | None",),
                    ("bool | None",),
                    HOST_PREFIX_FIELD[1],
                    plain(HOST_PREFIX_FIELD[0]),
                ),
            )
            if config.host_prefix
            else ()
        ),
        *(
            (name, (kind,), (kind, " | None"), docs, compression(name, default))
            for name, kind, default, docs in REQUEST_COMPRESSION_FIELDS
            if config.request_compression
        ),
    ]
    properties.sort(key=lambda prop: prop[0])
    writer.line("class ", mode.config, "Overrides(", _TYPED_DICT, ", total=False):")
    with writer.indent():
        _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
            writer, f"Field values accepted by the {mode.config} constructor."
        )
        writer.line()
        for name, _, parameter, _, _ in properties:
            # The client's own parameters shadow a field of the same name.
            if name not in ("config", "plugins"):
                writer.line(name, ": ", *parameter)
    writer.line()
    writer.line()
    writer.line("@", _DATACLASS, "(init=False)")
    writer.line("class ", mode.config, ":")
    with writer.indent():
        _models._write_docstring(writer, f"Configuration for {service.id.name}.")  # pyright: ignore[reportPrivateUsage]
        for name, annotation, _, docs, _ in properties:
            writer.line()
            writer.line(name, ": ", *annotation)
            _models._write_docstring(writer, docs)  # pyright: ignore[reportPrivateUsage]
        writer.line()
        writer.line("def __init__(")
        with writer.indent():
            writer.line("self,")
            writer.line("*,")
            for name, _, parameter, _, _ in properties:
                writer.line(name, ": ", *parameter, " = None,")
        writer.line("):")
        with writer.indent():
            for *_, initialize in properties:
                initialize()
        if schemes:
            writer.line()
            writer.line(
                "def set_auth_scheme(self, scheme: ", mode.auth_scheme, ") -> None:"
            )
            with writer.indent():
                _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
                    writer, _SET_AUTH_SCHEME_DOCS, rewrap=False
                )
                writer.line("self.auth_schemes[scheme.scheme_id] = scheme")


def _write_auth(
    writer: PythonWriter,
    plan: ClientPlan,
    service: _model.ServiceShape,
    schemes: tuple[_auth.AuthContribution, ...],
) -> None:
    by_id = {scheme.scheme_id: scheme for scheme in schemes}
    auth_params = _generic(_core("AuthParams", "auth"), _ANY, _ANY)
    option = _core("AuthOption", "interfaces.auth")
    writer.alias("smithy_core.auth", "AuthOption", "_smithy_core_auth_AuthOption")
    writer.alias(
        "smithy_core.interfaces.auth",
        "AuthOption",
        "_smithy_core_interfaces_auth_AuthOption",
    )

    def write_options(scheme_ids: Sequence[_model.ShapeId]) -> None:
        for scheme_id in scheme_ids:
            if (scheme := by_id.get(scheme_id)) is not None:
                writer.line(
                    "if (option := ",
                    scheme.option_generator,
                    "(auth_parameters)) is not None:",
                )
                with writer.indent():
                    writer.line("auth_options.append(option)")
                writer.line()
        writer.line("return auth_options")

    writer.line("class ", _AUTH_RESOLVER_NAME, ":")
    with writer.indent():
        writer.line("def resolve_auth_scheme(")
        with writer.indent():
            writer.line("self, auth_parameters: ", auth_params)
        writer.line(") -> list[", option, "]:")
        with writer.indent():
            writer.line("auth_options: list[", option, "] = []")
            writer.line()
            for operation, exports in zip(
                plan.operations, plan.models.operations, strict=True
            ):
                if not operation.operation.has_trait(_AUTH):
                    continue
                writer.line(
                    "if str(auth_parameters.operation.schema.id) == ",
                    _models._quote(str(operation.operation.id)),  # pyright: ignore[reportPrivateUsage]
                    ":",
                )
                with writer.indent():
                    write_options(exports.auth_scheme_ids)
                writer.line()
            write_options(_service_auth_schemes(service, schemes))
    for scheme in schemes:
        writer.line()
        writer.line()
        writer.line("def ", scheme.option_generator, "(")
        with writer.indent():
            writer.line("auth_params: ", auth_params, ",")
        writer.line(") -> ", option, " | None:")
        with writer.indent():
            writer.line("return ", _core("AuthOption", "auth"), "(")
            with writer.indent():
                writer.line(
                    "scheme_id=",
                    _SHAPE_ID,
                    "(",
                    _models._quote(str(scheme.scheme_id)),  # pyright: ignore[reportPrivateUsage]
                    "),",
                )
                writer.line("identity_properties={},  # type: ignore")
                writer.line(
                    "signer_properties=",
                    scheme.signer_properties(service.get_trait(scheme.scheme_id)),
                    ",  # type: ignore",
                )
            writer.line(")")


def _service_auth_schemes(
    service: _model.ServiceShape, schemes: tuple[_auth.AuthContribution, ...]
) -> tuple[_model.ShapeId, ...]:
    """Smithy's effective auth schemes of the service, which its auth trait orders."""
    supported = [scheme.scheme_id for scheme in schemes]
    priority = service.get_trait(_AUTH)
    if not isinstance(priority, tuple):
        return tuple(supported)
    return tuple(
        scheme_id
        for value in priority
        if isinstance(value, str)
        and (scheme_id := _model.ShapeId.from_string(value)) in supported
    )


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
    # The Java generator's names: a method defined in the class body shadows a
    # module name for the rest of the class, and an operation may be named Overload.
    writer.alias(plan.settings.import_name, "models", "_models")
    writer.alias("typing", "overload", "_overload")
    writer.alias("typing", "Unpack", "_Unpack")
    writer.line("logger = ", writer.import_module("logging"), ".getLogger(__name__)")
    writer.line()
    writer.line()
    writer.line("class ", mode.client, "(", _generic(mode.client_base, config), "):")
    with writer.indent():
        _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
            writer,
            _models._documentation(  # pyright: ignore[reportPrivateUsage]
                service, _docs.documentation_is_html(service)
            )
            or f"Client for {service.id.name}",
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
        define = "async def " if mode.is_async else "def "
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
    models_module = f"{plan.settings.import_name}.models"

    def model(name: str) -> TypeReference:
        return TypeReference(name, models_module)

    # As in the Java generator, a plain operation's output is only an annotation,
    # so importing the client doesn't build it.
    output: tuple[str | TypeReference, ...] = (
        TypeReference(operation.output_name, models_module, type_checking=True),
    )
    returns = f"An instance of `{operation.output_name}`."
    if input_event is not None and output_event is not None:
        output = (
            _DUPLEX_STREAM,
            *("[", model(input_event), ", ", model(output_event)),
            *(", ", model(operation.output_name), "]"),
        )
        returns = "An `AsyncDuplexEventStream` for bidirectional streaming."
    elif input_event is not None:
        output = (
            _INPUT_STREAM,
            *("[", model(input_event), ", ", model(operation.output_name), "]"),
        )
        returns = "An `AsyncInputEventStream` for client-to-server streaming."
    elif output_event is not None:
        stream = _OUTPUT_STREAM if mode.is_async else _SYNC_OUTPUT_STREAM
        output = (
            stream,
            *("[", model(output_event), ", ", model(operation.output_name), "]"),
        )
        returns = f"An `{stream.name}` for server-to-client streaming."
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
        plain_dict = plan.models.input_dict_names[operation.operation.input]
        # A TypedDict's fields are invariant, so the async form doesn't accept the
        # plain form, which the async client also takes.
        plain = (" | ", models, ".", plain_dict) if plain_dict != dict_name else ()
        writer.line(
            "request: ",
            models,
            ".",
            input_name,
            *plain,
            " | ",
            models,
            ".",
            dict_name,
            ",",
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
            + _format_docs(args=(("plugins", _PLUGINS_DOCS),), returns=returns),
            escape_quotes=True,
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
            return (model(f"_{event}Deserializer"), "().deserialize")

        if input_event is not None and output_event is not None:
            writer.line("return await pipeline.duplex_stream(")
            with writer.indent():
                writer.line("call,")
                writer.line(model(input_event), ",")
                writer.line(model(output_event), ",")
                writer.line(*deserializer(output_event))
            writer.line(")")
        elif input_event is not None:
            writer.line("return await pipeline.input_stream(")
            with writer.indent():
                writer.line("call,")
                writer.line(model(input_event))
            writer.line(")")
        else:
            assert output_event is not None  # noqa: S101 - one side streams
            writer.line(
                "return ",
                "await " if mode.is_async else "",
                "pipeline.output_stream(",
            )
            with writer.indent():
                writer.line("call,")
                writer.line(model(output_event), ",")
                writer.line(*deserializer(output_event))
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
    items = (
        " `items()` iterates the items of each page instead."
        if paginator.items is not None
        else ""
    )
    docs = _PAGINATOR_DOCS.format(
        operation=operation.operation.id.name,
        method=operation.method_name,
        items=items,
        output=operation.output_name,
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
        _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
            writer, docs, rewrap=False
        )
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
                ",",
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
    docs = _WAITER_DOCS.format(
        method=operation.method_name,
        waiter=waiter.name,
        deprecated=" This waiter is deprecated." if waiter.deprecated else "",
        min_delay=waiter.min_delay,
        max_delay=waiter.max_delay,
        output=operation.output_name,
    )
    if waiter.documentation:
        docs = f"{_wrapped(waiter.documentation)}\n\n{docs}"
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
        _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
            writer, docs, rewrap=False
        )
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


def _wrapped(text: str) -> str:
    return "\n".join(
        fill(
            line,
            width=_models._DOCSTRING_WIDTH,  # pyright: ignore[reportPrivateUsage]
            break_long_words=False,
            break_on_hyphens=False,
        )
        for line in text.split("\n")
    )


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
