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
from . import model as _model
from . import models as _models
from ._client_features import HOST_PREFIX_FIELD, REQUEST_COMPRESSION_FIELDS
from ._client_features import core as _core
from ._client_features import generic as _generic
from ._client_features import http as _http
from .integrations import ClientMode, CodegenIntegration, ConfigPlan
from .symbols import TypeReference

if TYPE_CHECKING:
    from ._client_features import MethodPlan, ModePlan, ResolvedClient
    from .clients import ClientPlan
    from .generation import ClientSettings, GenerationContext
    from .writer import PythonWriter


def write_client(
    context: GenerationContext[ClientSettings],
    client: ResolvedClient,
) -> None:
    """Render both clients, their tests and package metadata from one plan."""
    sync, aio = client.sync, client.aio
    features = client.features
    integrations = features.integrations
    plan, service = features.plan, features.service
    import_name = context.settings.import_name
    directory = import_name.replace(".", "/")
    endpoints_module = f"{import_name}._private.endpoints"
    _endpoints.write_endpoints(
        context.files.python_module(
            f"src/{directory}/_private/endpoints.py", endpoints_module
        ),
        features.endpoints,
        service,
    )
    if features.auth_schemes:
        _write_auth(
            context.files.python_module(
                f"src/{directory}/auth.py", f"{import_name}.auth"
            ),
            plan,
            service,
            features.auth_schemes,
        )
    for mode_plan in (sync, aio):
        prefix = f"src/{directory}/{mode_plan.mode.directory}"
        _write_config(
            context.files.python_module(
                f"{prefix}config.py", f"{mode_plan.module}.config"
            ),
            mode_plan.config,
            integrations,
        )
        _write_client(
            context.files.python_module(
                f"{prefix}client.py",
                f"{mode_plan.module}.client",
                future_annotations=True,
            ),
            mode_plan,
            integrations,
        )
    for integration in integrations:
        integration.write_files(context, plan, (sync.mode, aio.mode))
    _endpoint_tests.write_endpoint_tests(
        context,
        plan,
        features.endpoints,
        aio.client_ref,
        aio.config_ref,
        aio.factory,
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
    _conformance_tests.write_conformance_tests(context, client)
    _protocol_tests.write_protocol_tests(context, client)
    _smoke_tests.write_smoke_tests(
        context,
        plan,
        aio.client_ref,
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
    _write_exports(aio_init, {aio.mode.client: ".client", aio.mode.config: ".config"})
    init = _package.write_package_modules(context)
    _write_exports(
        init,
        {
            sync.mode.client: ".client",
            sync.mode.config: ".config",
            aio.mode.client: ".aio.client",
            aio.mode.config: ".aio.config",
        },
    )

    def customize_readme(readme: str) -> str:
        for integration in integrations:
            readme = integration.readme(plan, readme)
        return readme

    _package.write_metadata(context, service, customize_readme=customize_readme)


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


def _typing(name: str) -> TypeReference:
    return TypeReference(name, "typing")


_ANY: Final = _typing("Any")
_CAST: Final = _typing("cast")
_OVERLOAD: Final = _typing("overload")
_UNPACK: Final = _typing("Unpack")
_TYPED_DICT: Final = _typing("TypedDict")
_INTERCEPTOR: Final = _core("Interceptor", "interceptors")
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


_AUTH: Final = _model.ShapeId("smithy.api", "auth")
_AUTH_RESOLVER_NAME: Final = "HTTPAuthSchemeResolver"
_XML_NAMESPACE: Final = _model.ShapeId("smithy.api", "xmlNamespace")


def _write_exports(writer: PythonWriter, exports: dict[str, str]) -> None:
    # Importing the package builds no client: each export loads on first use.
    writer._links.lazy_exports.update(exports)  # pyright: ignore[reportPrivateUsage]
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
        writer.inline_import(_INTERCEPTOR)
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
    client: ModePlan,
    integrations: Sequence[CodegenIntegration],
) -> None:
    plan, service = client.config.plan, client.config.service
    if any(method.streams != (None, None) for method in client.methods):
        # The event stream codec is required only by modes with streaming methods.
        writer.add_dependency(
            replace(_dependencies.SMITHY_AWS_CORE, extras=("eventstream",))
        )
    mode = client.mode
    config_module = f"{client.module}.config"
    config = client.config_ref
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
        if client.plugins:
            writer.line("_client_plugins = (", *_items(client.plugins), ")")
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
        for method in client.methods:
            _write_operation(writer, plan, mode, method, models, plugin)
            if method.paginator is not None:
                _write_paginator(writer, mode, method, models, plugin, method.paginator)
            for waiter in method.waiters:
                _write_waiter(writer, mode, method, models, plugin, waiter)
        writer.line()
        define = "async def " if mode.is_async else "def "
        writer.line(
            define, "_new_config(self, inputs: dict[str, ", _ANY, "]) -> ", config, ":"
        )
        with writer.indent():
            writer.line("return ", *client.factory, "(**inputs)")
        for integration in integrations:
            integration.write_client_methods(writer, plan, mode, config)


def _write_operation(
    writer: PythonWriter,
    plan: ClientPlan,
    mode: ClientMode,
    method: MethodPlan,
    models: TypeReference,
    plugin: TypeReference,
) -> None:
    operation = method.operation
    name = operation.method_name
    input_name = operation.input_name
    input_event, output_event = method.streams
    dict_name = method.input_dict
    models_module = f"{plan.settings.import_name}.models"
    # The import names the module, while dispatch needs the operation constant.
    writer._links.required.add((models_module, method.constant))  # pyright: ignore[reportPrivateUsage]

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
        plain_dict = method.plain_dict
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
        if method.streams == (None, None):
            writer.line("return ", "await " if mode.is_async else "", "self._invoke(")
        else:
            writer.line(
                "pipeline, call = ",
                "await " if mode.is_async else "",
                "self._prepare_call(",
            )
        with writer.indent():
            writer.line(
                "self._select_input(", models, ".", method.constant, ", args, kwargs),"
            )
            writer.line(models, ".", method.constant, ",")
            writer.line("[", *_list_items(method.plugins), "],")
            writer.line("plugins,")
        writer.line(")")
        if method.streams == (None, None):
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


def _write_paginator(
    writer: PythonWriter,
    mode: ClientMode,
    method: MethodPlan,
    models: TypeReference,
    plugin: TypeReference,
    paginator: _pagination.PaginatorPlan,
) -> None:
    # A plain def in both modes: the async paginator is iterated, not awaited.
    name = paginator.method_name
    operation = method.operation
    dict_name = method.input_dict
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
                    "self._select_input(",
                    models,
                    ".",
                    method.constant,
                    ", args, kwargs),",
                )
                writer.line(models, ".", method.constant, ",")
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
    mode: ClientMode,
    method: MethodPlan,
    models: TypeReference,
    plugin: TypeReference,
    waiter: _waiters.WaiterPlan,
) -> None:
    name = waiter.method_name
    operation = method.operation
    dict_name = method.input_dict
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
                    "self._select_input(",
                    models,
                    ".",
                    method.constant,
                    ", args, kwargs),",
                )
                writer.line(models, ".", method.constant, ",")
            writer.line("),")
            writer.line(models, ".", method.constant, ",")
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
