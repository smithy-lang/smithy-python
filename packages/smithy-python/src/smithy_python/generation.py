# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared settings and state for artifact generators."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Protocol

from . import dependencies as _dependencies
from . import files as _files
from . import model as _model
from . import schemas as _schemas
from . import selection as _selection
from . import symbols as _symbols

__all__ = [
    "ArtifactGenerator",
    "ArtifactSettings",
    "ClientSettings",
    "GenerationContext",
    "GenerationPlan",
    "ModelArtifactSettings",
    "ModelPlan",
    "OperationModel",
    "TypesSettings",
]

_SERVICE_ERROR = "ServiceError"
_UNIT = _model.ShapeId("smithy.api", "Unit")
_UNIT_SHAPE = _model.StructureShape(id=_UNIT, type=_model.ShapeType.STRUCTURE)


@dataclass(frozen=True, slots=True)
class ArtifactSettings:
    """Settings shared by generated artifacts.

    ``package`` is the distribution name, used as given in ``pyproject.toml``.
    ``import_name`` derives the name to import from it.
    """

    package: str
    package_version: str
    package_description: str | None

    @property
    def import_name(self) -> str:
        """The name to import: ``package`` with dashes replaced by underscores."""
        return self.package.replace("-", "_")


@dataclass(frozen=True, slots=True)
class ModelArtifactSettings(ArtifactSettings):
    """Settings for artifacts that emit schemas and models."""

    schema_partition_size: int | None = field(default=100, kw_only=True)
    stub_partition_size: int | None = field(default=250, kw_only=True)

    def __post_init__(self) -> None:
        if any(
            size is not None and size < 1
            for size in (self.schema_partition_size, self.stub_partition_size)
        ):
            raise ValueError("Partition sizes must be positive")


@dataclass(frozen=True, slots=True)
class TypesSettings(ModelArtifactSettings):
    """Settings for a standalone types package."""

    selector: _selection.Selector = field(default_factory=_selection.Selector.identity)
    generate_inputs_and_outputs: bool = False


@dataclass(frozen=True, slots=True)
class ClientSettings(ModelArtifactSettings):
    """Settings for a service client package.

    Protocol selection is interpreted by the client protocol contribution, not
    by model normalization. Partition targets match standalone types defaults.
    """

    protocol: _model.ShapeId | None = None

    def __post_init__(self) -> None:
        ModelArtifactSettings.__post_init__(self)
        if self.protocol is not None and self.protocol.is_member:
            raise ValueError("A protocol must be a non-member shape ID")


@dataclass(frozen=True, slots=True)
class OperationModel:
    """Data needed to construct one lazy ``APIOperation`` export.

    ``name`` is both the exported constant and its compact schema constant.
    """

    name: str
    id: _model.ShapeId
    input_name: str
    output_name: str
    error_ids: tuple[_model.ShapeId, ...]
    auth_scheme_ids: tuple[_model.ShapeId, ...]


@dataclass(frozen=True, slots=True)
class ModelPlan:
    """Derived semantic data used to emit lazy model declarations."""

    shapes: tuple[_model.Shape, ...]
    declaration_names: Mapping[_model.ShapeId, str]
    renames: Mapping[str, str]
    union_variant_names: Mapping[_model.ShapeId, str]
    union_unknown_names: Mapping[_model.ShapeId, str]
    registry_index: Mapping[str, str]
    target_names: Mapping[str, str]
    shape_names: frozenset[str]
    includes_unit: bool
    operations: tuple[OperationModel, ...] = ()
    input_dict_names: Mapping[_model.ShapeId, str] = field(
        default_factory=lambda: MappingProxyType({})
    )
    """``TypedDict`` names for structures, unions, and union members that callers
    may pass as dictionaries. Only client plans have them."""

    async_input_dict_names: Mapping[_model.ShapeId, str] = field(
        default_factory=lambda: MappingProxyType({})
    )
    """The async client's ``TypedDict`` names for operation inputs with a streaming
    blob, which may also be an async stream there. The plain form takes only a
    stream a sync client can send."""

    @classmethod
    def from_shapes(
        cls,
        shapes: tuple[_model.Shape, ...],
        symbols: _symbols.SymbolProvider,
        schema_names: Mapping[_model.ShapeId, str],
        operations: tuple[OperationModel, ...] = (),
        input_dict_names: Mapping[_model.ShapeId, str] | None = None,
        async_input_dict_names: Mapping[_model.ShapeId, str] | None = None,
    ) -> ModelPlan:
        """Plan declaration and union names in shape ID order."""
        model_shapes: list[_model.Shape] = []
        declarations: dict[_model.ShapeId, str] = {}
        variants: dict[_model.ShapeId, str] = {}
        unknowns: dict[_model.ShapeId, str] = {}
        index: dict[str, str] = {}
        renames: dict[str, str] = {}
        target_names: dict[str, str] = {}
        includes_unit = any(
            shape.type not in (_model.ShapeType.ENUM, _model.ShapeType.INT_ENUM)
            and any(member.target == _UNIT for member in shape.members.values())
            for shape in shapes
        )
        candidates = (*shapes, _UNIT_SHAPE) if includes_unit else shapes
        for shape in sorted(candidates, key=_id_order):
            if shape.type not in _model.DECLARATION_TYPES:
                continue
            model_shapes.append(shape)
            if shape.id == _UNIT:
                declarations[shape.id] = "Unit"
                continue
            declaration = symbols.declaration_name(shape.id)
            schema = schema_names[shape.id]
            declarations[shape.id] = declaration
            index[declaration] = schema
            if declaration != shape.id.name:
                renames[declaration] = schema
                target_names[str(shape.id)] = declaration
            if shape.type is _model.ShapeType.UNION:
                for member in shape.members.values():
                    variant = symbols.union_variant_name(member.id)
                    variants[member.id] = variant
                    index[variant] = schema
                unknown = symbols.union_unknown_name(shape.id)
                unknowns[shape.id] = unknown
                index[unknown] = schema

        return cls(
            shapes=tuple(model_shapes),
            declaration_names=MappingProxyType(declarations),
            renames=MappingProxyType(renames),
            union_variant_names=MappingProxyType(variants),
            union_unknown_names=MappingProxyType(unknowns),
            registry_index=MappingProxyType(index),
            target_names=MappingProxyType(target_names),
            shape_names=frozenset(
                (
                    *declarations.values(),
                    *(("Unit",) if includes_unit else ()),
                )
            ),
            includes_unit=includes_unit,
            operations=operations,
            input_dict_names=MappingProxyType(dict(input_dict_names or {})),
            async_input_dict_names=MappingProxyType(dict(async_input_dict_names or {})),
        )


@dataclass(frozen=True, slots=True)
class GenerationPlan:
    """Derived semantic data shared by artifact emitters."""

    schemas: _schemas.SchemaPlan
    models: ModelPlan

    @classmethod
    def from_selection(
        cls,
        model: _model.Model,
        selection: _selection.Selection,
        symbols: _symbols.SymbolProvider,
    ) -> GenerationPlan:
        """Build focused plans in stable selection order."""
        selected = selection.shapes
        schemas = _schemas.SchemaPlan.from_shapes(model, selected, symbols)
        return cls(
            schemas=schemas,
            models=ModelPlan.from_shapes(selected, symbols, schemas.names),
        )


@dataclass(frozen=True, slots=True)
class GenerationContext[SettingsT: ArtifactSettings]:
    """State shared by one artifact generation."""

    model: _model.Model
    selection: _selection.Selection
    settings: SettingsT
    symbols: _symbols.SymbolProvider
    plan: GenerationPlan
    dependencies: _dependencies.DependencySet
    files: _files.FileManifest

    def __post_init__(self) -> None:
        if self.files.dependencies is not self.dependencies:
            raise ValueError(
                "GenerationContext dependencies must be shared with FileManifest"
            )


class ArtifactGenerator[SettingsT: ArtifactSettings](Protocol):
    """Generate one artifact into the context's file manifest."""

    def generate(self, context: GenerationContext[SettingsT]) -> None:
        """Register every generated file and dependency."""
        ...


def _id_order(item: _model.Shape) -> tuple[str, str]:
    text = str(item.id)
    return text.lower(), text
