# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Service features and protocol-specific decisions shared by clients and tests."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Final

from . import _auth, _endpoints, _pagination, _waiters
from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import model as _model
from . import protocols as _protocols
from .integrations import ClientMode, ClientNames, CodegenIntegration, ConfigPlan, Part
from .symbols import TypeReference

if TYPE_CHECKING:
    from .clients import ClientPlan, OperationPlan


@dataclass(frozen=True, slots=True)
class MethodPlan:
    """One callable operation, including the helpers that accept its input."""

    operation: OperationPlan
    constant: str
    plain_dict: str
    input_dict: str
    streams: tuple[str | None, str | None]
    plugins: tuple[TypeReference, ...]
    paginator: _pagination.PaginatorPlan | None
    waiters: tuple[_waiters.WaiterPlan, ...]


@dataclass(frozen=True, slots=True)
class ModePlan:
    """The config, plugins and methods of one sync or async client."""

    config: ConfigPlan
    module: str
    config_ref: TypeReference
    factory: tuple[Part, ...]
    plugins: tuple[TypeReference, ...]
    methods: tuple[MethodPlan, ...]

    @property
    def mode(self) -> ClientMode:
        return self.config.mode

    @property
    def client_ref(self) -> TypeReference:
        return TypeReference(self.mode.client, f"{self.module}.client")


@dataclass(frozen=True, slots=True)
class ResolvedClient:
    """The two clients that use a particular protocol and package."""

    protocol: _protocols.ProtocolContribution
    sync: ModePlan
    aio: ModePlan
    features: ServiceFeatures


@dataclass(frozen=True, slots=True)
class ServiceFeatures:
    """Features shared even when a supplied context selects another protocol."""

    plan: ClientPlan
    service: _model.ServiceShape
    integrations: tuple[CodegenIntegration, ...]
    auth_schemes: tuple[_auth.AuthContribution, ...]
    endpoints: _endpoints.EndpointPlan
    names: ClientNames
    protocol_fields: frozenset[str]
    host_prefix: bool
    request_compression: bool
    streams: tuple[tuple[str | None, str | None], ...]
    paginators: tuple[_pagination.PaginatorPlan | None, ...]
    waiters: tuple[tuple[_waiters.WaiterPlan, ...], ...]

    @classmethod
    def from_plan(
        cls,
        plan: ClientPlan,
        service: _model.ServiceShape,
        providers: Sequence[CodegenIntegration],
        protocols: Mapping[_model.ShapeId, _protocols.ProtocolContribution],
    ) -> ServiceFeatures:
        """Resolve service-wide contributions in registration order."""
        integrations = tuple(
            provider for provider in providers if provider.matches(service)
        )
        contributions = dict(_auth.DEFAULT_AUTH_SCHEMES)
        for integration in integrations:
            contributions.update(integration.auth_schemes(service))
        auth_schemes = _auth.supported_schemes(service, contributions)
        _check_supported(plan, auth_schemes=auth_schemes)
        endpoints = _plan_endpoints(service, integrations, auth_schemes=auth_schemes)
        paginators = _pagination.plan_paginators(plan)
        waiters = _waiters.plan_waiters(plan, paginators)
        names = ClientNames(
            client=plan.symbols.service_name,
            config="Config",
            async_client=plan.symbols.aio_service_name,
            async_config="AsyncConfig",
        )
        for integration in integrations:
            names = integration.client_names(service, names)
        return cls(
            plan=plan,
            service=service,
            integrations=integrations,
            auth_schemes=auth_schemes,
            endpoints=endpoints,
            names=names,
            # Any protocol the service supports may be selected at runtime.
            protocol_fields=frozenset(
                field
                for trait_id, contribution in protocols.items()
                if service.has_trait(trait_id)
                for field in contribution.settings
            ),
            host_prefix=any(
                op.operation.has_trait(_ENDPOINT) for op in plan.operations
            ),
            request_compression=any(
                op.operation.has_trait(_REQUEST_COMPRESSION) for op in plan.operations
            ),
            streams=tuple(_event_streams(plan, op) for op in plan.operations),
            paginators=paginators,
            waiters=waiters,
        )

    def resolve(
        self, protocol: _protocols.ProtocolContribution, package: str
    ) -> ResolvedClient:
        """Choose both modes' runtime types before planning their methods."""
        sync, aio = (
            _with_client_base(mode, self.integrations)
            for mode in _modes(self.names, protocol)
        )
        return ResolvedClient(
            protocol=protocol,
            sync=self._plan_mode(sync, package),
            aio=self._plan_mode(aio, package),
            features=self,
        )

    def _plan_mode(self, mode: ClientMode, package: str) -> ModePlan:
        plan = self.plan
        module = f"{package}.aio" if mode.is_async else package
        config = ConfigPlan(
            plan=plan,
            service=self.service,
            mode=mode,
            endpoints=self.endpoints,
            bdd=TypeReference("BDD", f"{package}._private.endpoints"),
            auth_schemes=self.auth_schemes,
            protocol_settings="_PROTOCOL_SETTINGS",
            protocol_fields=self.protocol_fields,
            host_prefix=self.host_prefix,
            request_compression=self.request_compression,
        )
        plugins = tuple(
            reference
            for integration in self.integrations
            for reference in integration.client_plugins(
                plan, mode, plan.settings.import_name
            )
        )
        methods: list[MethodPlan] = []
        for operation, export, streams, paginator, waiters in zip(
            plan.operations,
            plan.models.operations,
            self.streams,
            self.paginators,
            self.waiters,
            strict=True,
        ):
            # Sync clients can receive event streams but cannot send them.
            if streams[0] is not None and not mode.is_async:
                continue
            shape_id = operation.operation.input
            plain = plan.models.input_dict_names[shape_id]
            methods.append(
                MethodPlan(
                    operation=operation,
                    constant=export.name,
                    plain_dict=plain,
                    input_dict=plan.models.async_input_dict_names.get(shape_id, plain)
                    if mode.is_async
                    else plain,
                    streams=streams,
                    plugins=tuple(
                        reference
                        for integration in self.integrations
                        for reference in integration.operation_plugins(
                            plan, mode, operation
                        )
                    ),
                    paginator=paginator,
                    waiters=waiters,
                )
            )
        config_ref = TypeReference(mode.config, f"{module}.config")
        return ModePlan(
            config=config,
            module=module,
            config_ref=config_ref,
            factory=_new_config(mode, config_ref, self.integrations),
            plugins=plugins,
            methods=tuple(methods),
        )


def core(name: str, module: str) -> TypeReference:
    return TypeReference(
        name, f"smithy_core.{module}", dependencies=(_dependencies.SMITHY_CORE,)
    )


def http(name: str, module: str) -> TypeReference:
    return TypeReference(
        name, f"smithy_http.{module}", dependencies=(_dependencies.SMITHY_HTTP,)
    )


def generic(reference: TypeReference, *arguments: TypeReference) -> TypeReference:
    return TypeReference(
        reference.name,
        reference.module,
        arguments=arguments,
        dependencies=reference.dependencies,
    )


def _check_supported(
    plan: ClientPlan, *, auth_schemes: tuple[_auth.AuthContribution, ...]
) -> None:
    """Reject operations with no supported auth option before writing files."""
    supported = {_NO_AUTH} | {scheme.scheme_id for scheme in auth_schemes}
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


def _plan_endpoints(
    service: _model.ServiceShape,
    integrations: Sequence[CodegenIntegration],
    *,
    auth_schemes: tuple[_auth.AuthContribution, ...],
) -> _endpoints.EndpointPlan:
    """Lower the service's endpoint rules for its client.

    Args:
        integrations: The integrations that match the service.

    Raises:
        CodegenError: If the rules are unsupported, or a client context
            parameter's config field collides with another config field.
    """
    reserved = set(_CONFIG_FIELDS)
    reserved.update(field.name for scheme in auth_schemes for field in scheme.fields)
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
    endpoint_resolver = core("EndpointResolver", "interfaces")
    return (
        ClientMode(
            directory="",
            config=names.config,
            client=names.client,
            client_base=http("HttpClient", "client"),
            protocol=protocol.protocol,
            transport=protocol.transport,
            transport_type=generic(core("ClientTransport", "interfaces"), _ANY, _ANY),
            auth_scheme=generic(core("AuthScheme", "interfaces.auth"), *_ANY4),
            endpoint_resolver=(endpoint_resolver,),
            is_async=False,
        ),
        ClientMode(
            directory="aio/",
            config=names.async_config,
            client=names.async_client,
            client_base=http("AsyncHttpClient", "aio.client"),
            protocol=protocol.async_protocol,
            transport=protocol.async_transport,
            transport_type=generic(
                core("AsyncClientTransport", "aio.interfaces"), _ANY, _ANY
            ),
            auth_scheme=generic(core("AsyncAuthScheme", "aio.interfaces.auth"), *_ANY4),
            endpoint_resolver=(
                endpoint_resolver,
                core("AsyncEndpointResolver", "aio.interfaces"),
            ),
            is_async=True,
        ),
    )


_NO_AUTH: Final = _model.ShapeId("smithy.api", "noAuth")
_ANY: Final = TypeReference("Any", "typing")
_ANY4: Final = (_ANY, _ANY, _ANY, _ANY)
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
