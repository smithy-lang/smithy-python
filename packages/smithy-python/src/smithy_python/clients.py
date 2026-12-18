# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Client model normalization, planning, and package generation."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType

from . import _auth, _client_emitter, _endpoints, _pagination, _waiters
from . import dependencies as _dependencies
from . import files as _files
from . import generation as _generation
from . import integrations as _integrations
from . import model as _model
from . import models as _models
from . import protocols as _protocols
from . import schemas as _schemas
from . import selection as _selection
from . import symbols as _symbols

__all__ = ["ClientGenerator", "ClientPlan", "OperationPlan", "normalize_client_model"]


class ClientGenerator:
    """Generate a client package with paired sync and async clients."""

    def __init__(
        self,
        plan: ClientPlan,
        *,
        protocols: Mapping[
            _model.ShapeId, _protocols.ProtocolContribution
        ] = _protocols.DEFAULT_PROTOCOLS,
        integrations: Sequence[_integrations.CodegenIntegration] = (),
    ) -> None:
        """Create a generator for a planned client.

        The generator copies the protocol registry and integration sequence.
        Create a new generator if registrations or planning inputs change.

        :param protocols: The protocol contributions by protocol ID.
        :param integrations: Integrations that may change the generated clients.
            Those that match the service apply, in order.
        """
        self._plan = plan
        self._protocols = dict(protocols)
        self._integrations = tuple(integrations)
        self._selected: dict[
            _model.ShapeId | None, _protocols.ProtocolContribution
        ] = {}
        self._features: _ClientFeatures | None = None

    @classmethod
    def from_model(
        cls,
        model: _model.Model,
        settings: _generation.ClientSettings,
        *,
        service_id: str | None = None,
        protocols: Mapping[
            _model.ShapeId, _protocols.ProtocolContribution
        ] = _protocols.DEFAULT_PROTOCOLS,
        integrations: Sequence[_integrations.CodegenIntegration] = (),
    ) -> ClientGenerator:
        """Use the same protocols and integrations for planning and generation.

        The registry determines which traits the schema retains and which
        implementations the client can use. Integrations preprocess the model
        in order and match again against the normalized service.
        """
        registry = dict(protocols)
        providers = tuple(integrations)
        plan = ClientPlan.from_model(
            model,
            settings,
            service_id=service_id,
            protocols=registry,
            integrations=providers,
        )
        return cls(plan, protocols=registry, integrations=providers)

    def resolve(self) -> _protocols.ProtocolContribution:
        """Validate the client plan without writing files and return its protocol.

        Each render reuses the matching integrations, auth schemes, endpoint
        rules, paginators and waiters for this service.

        :raises CodegenError: If the service needs an unsupported feature.
        """
        protocol, _ = self._resolve(self._plan.settings.protocol)
        return protocol

    def render(self) -> _files.GeneratedFiles:
        """Generate an independent snapshot of the client package in memory."""
        context = self.context()
        self.generate(context)
        return context.files.render()

    def generate(
        self, context: _generation.GenerationContext[_generation.ClientSettings]
    ) -> None:
        """Register every file and dependency in the generation context.

        :raises CodegenError: If no supported protocol can be selected, the
            service's endpoint rules are unsupported, or the service needs another
            feature client generation does not support yet.
        """
        protocol, features = self._resolve(context.settings.protocol)
        _schemas.SchemaGenerator().generate(context)
        _models.ModelGenerator().generate(context)
        _client_emitter.write_client(
            context,
            self._plan,
            protocol,
            features.endpoints,
            features.paginators,
            features.waiters,
            features.integrations,
            auth_schemes=features.auth_schemes,
            protocol_fields=features.protocol_fields,
        )

    def context(
        self,
        dependencies: _dependencies.DependencySet | None = None,
    ) -> _generation.GenerationContext[_generation.ClientSettings]:
        """Return a generation context backed by this generator's plan."""
        plan = self._plan
        files = _files.FileManifest(dependencies)
        return _generation.GenerationContext(
            model=plan.model,
            selection=plan.selection,
            settings=plan.settings,
            symbols=plan.symbols,
            plan=_generation.GenerationPlan(schemas=plan.schemas, models=plan.models),
            dependencies=files.dependencies,
            files=files,
        )

    def _resolve(
        self, protocol_id: _model.ShapeId | None
    ) -> tuple[_protocols.ProtocolContribution, _ClientFeatures]:
        # A supplied context can change the protocol, but the service is fixed.
        service = self._plan.selection.service
        assert service is not None  # noqa: S101 - ClientPlan requires a service
        if protocol_id not in self._selected:
            self._selected[protocol_id] = _protocols.select_protocol(
                service, protocol_id, self._protocols
            )
        if self._features is None:
            self._features = self._plan_features(service)
        return self._selected[protocol_id], self._features

    def _plan_features(self, service: _model.ServiceShape) -> _ClientFeatures:
        plan = self._plan
        integrations = tuple(
            integration
            for integration in self._integrations
            if integration.matches(service)
        )
        contributions = dict(_auth.DEFAULT_AUTH_SCHEMES)
        for integration in integrations:
            contributions.update(integration.auth_schemes(service))
        auth_schemes = _auth.supported_schemes(service, contributions)
        _client_emitter.check_supported(plan, auth_schemes=auth_schemes)
        endpoints = _client_emitter.plan_endpoints(
            plan, integrations, auth_schemes=auth_schemes
        )
        paginators = _pagination.plan_paginators(plan)
        waiters = _waiters.plan_waiters(plan, paginators)
        return _ClientFeatures(
            auth_schemes=auth_schemes,
            integrations=integrations,
            endpoints=endpoints,
            paginators=paginators,
            waiters=waiters,
            # Any protocol the service supports may be selected at runtime.
            protocol_fields=frozenset(
                field
                for trait_id, contribution in self._protocols.items()
                if service.has_trait(trait_id)
                for field in contribution.settings
            ),
        )


@dataclass(frozen=True, slots=True)
class OperationPlan:
    """Names and normalized relationships for one contained operation."""

    operation: _model.OperationShape
    method_name: str
    schema_name: str
    input_name: str
    output_name: str


@dataclass(frozen=True, slots=True)
class ClientPlan:
    """A normalized service and the shared plans needed by client emitters.

    The schema plan covers selected data shapes, contained operations, and the
    service. The model plan covers data declarations and lazy operation exports.
    Planning neither writes files nor resolves a protocol implementation.
    """

    model: _model.Model
    selection: _selection.Selection
    settings: _generation.ClientSettings
    symbols: _symbols.ClientSymbolProvider
    schemas: _schemas.SchemaPlan
    models: _generation.ModelPlan
    operations: tuple[OperationPlan, ...]

    @classmethod
    def from_model(
        cls,
        model: _model.Model,
        settings: _generation.ClientSettings,
        *,
        service_id: str | None = None,
        protocols: Collection[_model.ShapeId] = _protocols.DEFAULT_PROTOCOLS,
        integrations: Sequence[_integrations.CodegenIntegration] = (),
    ) -> ClientPlan:
        """Resolve a service, normalize its I/O, and plan in deterministic order.

        :param protocols: The IDs of the protocols the client may use, whose
            traits the service schema keeps.
        :param integrations: Integrations whose ``preprocess_model`` applies first.
        """
        selection = _selection.select_shapes(
            model, service_id=service_id, require_service=True
        )
        service = selection.service
        assert service is not None  # noqa: S101 - required service invariant
        for integration in integrations:
            if integration.matches(service):
                model = integration.preprocess_model(model, service)
                service = model.expect_shape(service.id, _model.ServiceShape)
        model = normalize_client_model(model, service, package=settings.import_name)
        selection = _selection.select_shapes(
            model, service_id=str(service.id), require_service=True
        )
        service = model.expect_shape(service.id, _model.ServiceShape)
        operations = _selection.contained_operations(model, service)
        symbols = _symbols.ClientSymbolProvider(
            model,
            selection,
            package=settings.import_name,
            operations=operations,
            reserved_member_names=_models._model_reserved_member_names(model),  # pyright: ignore[reportPrivateUsage]
        )
        schemas = _schemas.SchemaPlan.from_shapes(
            model,
            (*selection.shapes, *operations, service),
            symbols,
            retained_traits=(
                *protocols,
                *(() if settings.protocol is None else (settings.protocol,)),
            ),
        )
        operation_models = tuple(
            _generation.OperationModel(
                name=symbols.schema_name(operation.id),
                id=operation.id,
                input_name=symbols.declaration_name(operation.input),
                output_name=symbols.declaration_name(operation.output),
                error_ids=operation.errors,
                auth_scheme_ids=_effective_auth_schemes(model, service, operation),
            )
            for operation in operations
        )
        return cls(
            model=model,
            selection=selection,
            settings=settings,
            symbols=symbols,
            schemas=schemas,
            models=_generation.ModelPlan.from_shapes(
                selection.shapes,
                symbols,
                schemas.names,
                operation_models,
                dict_names := _input_dict_names(model, operations, symbols),
                _streaming_dict_names(model, operations, dict_names),
            ),
            operations=tuple(
                OperationPlan(
                    operation=operation,
                    method_name=symbols.operation_name(operation.id),
                    schema_name=symbols.schema_name(operation.id),
                    input_name=symbols.declaration_name(operation.input),
                    output_name=symbols.declaration_name(operation.output),
                )
                for operation in operations
            ),
        )


def normalize_client_model(
    model: _model.Model, service: _model.ServiceShape, *, package: str
) -> _model.Model:
    """Return a separate immutable model with dedicated operation I/O.

    Canonically named I/O with no other references can keep its ID. Shared,
    recursive, and implicitly Unit I/O get fresh structures. Source objects are
    never mutated; original shapes remain available to other references.
    """
    service = model.expect_shape(service.id, _model.ServiceShape)
    selection = _selection.select_shapes(model, service_id=str(service.id))
    operations = _selection.contained_operations(model, service)
    symbols = _symbols.ClientSymbolProvider(
        model, selection, package=package, operations=operations
    )
    references = _reference_counts(model)
    names = {name.casefold() for name in symbols.model_names()}
    shapes = dict(model.shapes)
    for operation in operations:
        io: list[_model.ShapeId] = []
        for source_id, preferred, marker in zip(
            (operation.input, operation.output),
            symbols.operation_io_names(operation.id),
            (_INPUT, _OUTPUT),
            strict=True,
        ):
            source = model.expect_shape(source_id, _model.StructureShape)
            target = _model.ShapeId(operation.id.namespace, preferred)
            normalized = source.has_trait(_ORIGINAL) and source.has_trait(marker)
            reusable = references[source.id] == 1 and (
                target == source.id or normalized
            )
            if reusable:
                target = source.id
            if not reusable:

                def taken(shape_id: _model.ShapeId) -> bool:
                    return shape_id in shapes or shape_id.name.casefold() in names

                # Smithy's dedicated input and output names, as the Java generator
                # sees them: {Operation}Operation{Input|Output} on a conflict.
                kind = "Input" if marker == _INPUT else "Output"
                if taken(target):
                    preferred = f"{preferred.removesuffix(kind)}Operation{kind}"
                    target = _model.ShapeId(operation.id.namespace, preferred)
                suffix = 2
                while taken(target):
                    target = _model.ShapeId(
                        operation.id.namespace, f"{preferred}{suffix}"
                    )
                    suffix += 1
            traits = {
                trait_id: value
                for trait_id, value in source.traits.items()
                if trait_id not in (_INPUT, _OUTPUT, _ORIGINAL)
            }
            original = (
                source.get_trait(_ORIGINAL)
                if source.has_trait(_ORIGINAL)
                else str(source.id)
            )
            # Unit detection and XML root names read the original only when it differs.
            if original != str(target):
                traits[_ORIGINAL] = original
            traits[marker] = _EMPTY_TRAIT
            shapes[target] = replace(
                source,
                id=target,
                traits=MappingProxyType(traits),
                members=MappingProxyType(
                    {
                        name: replace(member, id=target.with_member(name))
                        for name, member in source.members.items()
                    }
                ),
            )
            names.add(target.name.casefold())
            io.append(target)
        shapes[operation.id] = replace(
            operation,
            input=io[0],
            output=io[1],
            errors=tuple(dict.fromkeys((*operation.errors, *service.errors))),
        )
    return _model.Model(
        smithy_version=model.smithy_version,
        metadata=model.metadata,
        shapes=shapes,
    )


_INPUT = _model.ShapeId("smithy.api", "input")
_OUTPUT = _model.ShapeId("smithy.api", "output")
_ORIGINAL = _model.ShapeId("smithy.synthetic", "originalShapeId")
_EMPTY_TRAIT: Mapping[str, _model.Node] = MappingProxyType({})
_AUTH = _model.ShapeId("smithy.api", "auth")
_AUTH_DEFINITION = _model.ShapeId("smithy.api", "authDefinition")
_OPTIONAL_AUTH = _model.ShapeId("smithy.api", "optionalAuth")
_NO_AUTH = _model.ShapeId("smithy.api", "noAuth")
# The embedded prelude omits trait definitions, and JSON ASTs usually leave out the
# definitions of the AWS auth traits, so those auth traits are listed.
_KNOWN_AUTH_SCHEMES = frozenset(
    (
        *(
            _model.ShapeId("smithy.api", name)
            for name in (
                "httpApiKeyAuth",
                "httpBasicAuth",
                "httpBearerAuth",
                "httpDigestAuth",
            )
        ),
        _model.ShapeId("aws.auth", "sigv4"),
        _model.ShapeId("aws.auth", "sigv4a"),
    )
)


@dataclass(frozen=True, slots=True)
class _ClientFeatures:
    auth_schemes: tuple[_auth.AuthContribution, ...]
    integrations: tuple[_integrations.CodegenIntegration, ...]
    endpoints: _endpoints.EndpointPlan
    paginators: tuple[_pagination.PaginatorPlan | None, ...]
    waiters: tuple[tuple[_waiters.WaiterPlan, ...], ...]
    protocol_fields: frozenset[str]


def _effective_auth_schemes(
    model: _model.Model,
    service: _model.ServiceShape,
    operation: _model.OperationShape,
) -> tuple[_model.ShapeId, ...]:
    """Smithy's effective auth schemes in ``NO_AUTH_AWARE`` mode.

    Service schemes are ordered by shape ID unless an ``auth`` trait on the
    operation, or else the service, orders them. ``noAuth`` is appended when no
    scheme applies or the operation has ``optionalAuth``.
    """
    supported = sorted(
        (
            trait_id
            for trait_id in service.traits
            if trait_id in _KNOWN_AUTH_SCHEMES
            or (
                (definition := model.find_shape(trait_id)) is not None
                and definition.has_trait(_AUTH_DEFINITION)
            )
        ),
        key=str,
    )
    priority = (
        operation.get_trait(_AUTH)
        if operation.has_trait(_AUTH)
        else service.get_trait(_AUTH)
    )
    schemes = (
        supported
        if not isinstance(priority, tuple)
        else [
            scheme_id
            for value in priority
            if isinstance(value, str)
            and (scheme_id := _model.ShapeId.from_string(value)) in supported
        ]
    )
    if not schemes or operation.has_trait(_OPTIONAL_AUTH):
        schemes.append(_NO_AUTH)
    return tuple(schemes)


def _reference_counts(model: _model.Model) -> Counter[_model.ShapeId]:
    counts: Counter[_model.ShapeId] = Counter()
    for shape in model.iter_shapes(include_prelude=True):
        counts.update(member.target for member in shape.members.values())
        if isinstance(shape, _model.OperationShape):
            counts.update((shape.input, shape.output, *shape.errors))
        elif isinstance(shape, _model.ServiceShape):
            counts.update(shape.errors)
        elif isinstance(shape, _model.ResourceShape):
            counts.update(shape.identifiers.values())
            counts.update(shape.properties.values())
    return counts


_DICT_SUFFIX = "Dict"


def _input_dict_names(
    model: _model.Model,
    operations: tuple[_model.OperationShape, ...],
    symbols: _symbols.ClientSymbolProvider,
) -> Mapping[_model.ShapeId, str]:
    """Name the dictionary forms of shapes reachable from operation inputs.

    A form is its model's name, then underscores until the name is free, then
    ``Dict``. Shapes are named in shape ID order and union members follow their
    union, so adding a shape renames no other form.

    CAUTION: smithy_core._dynamic_models.ModelRegistry._is_dict_name resolves
    these names at runtime by taking the suffix and underscores back off.
    """
    reachable: dict[_model.ShapeId, _model.Shape] = {}
    pending = [model.get_shape(operation.input) for operation in operations]
    while pending:
        shape = pending.pop()
        if isinstance(shape, _model.ListShape):
            pending.append(model.get_target(shape.member))
        elif isinstance(shape, _model.MapShape):
            pending.append(model.get_target(shape.value))
        elif shape.type in _DICT_TYPES and shape.id not in reachable:
            reachable[shape.id] = shape
            pending.extend(
                target
                for member in shape.members.values()
                if not _is_event_stream(target := model.get_target(member))
            )

    taken = set(symbols.model_names()) | {"ServiceError"}
    names: dict[_model.ShapeId, str] = {}

    def allocate(shape_id: _model.ShapeId, name: str) -> None:
        separator = ""
        while f"{name}{separator}{_DICT_SUFFIX}" in taken:
            separator += "_"
        names[shape_id] = f"{name}{separator}{_DICT_SUFFIX}"
        taken.add(names[shape_id])

    for shape_id in sorted(reachable, key=str):
        shape = reachable[shape_id]
        allocate(shape_id, _declaration_name(symbols, shape_id))
        if shape.type is _model.ShapeType.UNION:
            for member in shape.members.values():
                allocate(member.id, symbols.union_variant_name(member.id))
    return MappingProxyType(names)


_DICT_TYPES = frozenset({_model.ShapeType.STRUCTURE, _model.ShapeType.UNION})
_ASYNC_PREFIX = "Async"


def _streaming_dict_names(
    model: _model.Model,
    operations: tuple[_model.OperationShape, ...],
    names: Mapping[_model.ShapeId, str],
) -> Mapping[_model.ShapeId, str]:
    """Name the async forms of operation inputs that have a streaming blob.

    CAUTION: smithy_core._dynamic_models.ModelRegistry._is_dict_name resolves
    these names at runtime by taking the ``Async`` prefix back off.
    """
    return MappingProxyType(
        {
            operation.input: _ASYNC_PREFIX + names[operation.input]
            for operation in operations
            if _has_streaming_blob(model, model.get_shape(operation.input))
        }
    )


def _has_streaming_blob(model: _model.Model, shape: _model.Shape) -> bool:
    """Whether a structure has a streaming blob member."""
    return any(
        (target := model.get_target(member)).type is _model.ShapeType.BLOB
        and target.has_trait("streaming")
        for member in shape.members.values()
    )


def _declaration_name(
    symbols: _symbols.SymbolProvider, shape_id: _model.ShapeId
) -> str:
    return "Unit" if shape_id == _UNIT else symbols.declaration_name(shape_id)


def _is_event_stream(shape: _model.Shape) -> bool:
    return shape.type is _model.ShapeType.UNION and shape.has_trait("streaming")


_UNIT = _model.ShapeId("smithy.api", "Unit")
