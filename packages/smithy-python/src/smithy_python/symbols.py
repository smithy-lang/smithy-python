# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Python names and symbolic type references for an already selected model."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace

from . import dependencies as _dependencies
from .exceptions import ModelError
from .model import (
    DECLARATION_TYPES,
    ListShape,
    MapShape,
    MemberShape,
    Model,
    Shape,
    ShapeId,
    ShapeType,
)
from .model import (
    OperationShape as _OperationShape,
)
from .selection import Selection

__all__ = ["ClientSymbolProvider", "ExternalModule", "SymbolProvider", "TypeReference"]


@dataclass(frozen=True, slots=True)
class TypeReference:
    """A symbolic name, its public module, and ordered generic arguments.

    ``module=None`` denotes the None literal. ``nullable`` permits None in
    addition to this reference, and is used only for sparse collection entries.
    ``type_checking`` imports the name only under ``if TYPE_CHECKING:``, for a
    reference used in annotations alone. Dependencies are recorded when a writer
    consumes the reference. No imports or annotation rendering are performed here.
    """

    name: str
    module: str | None = None
    arguments: tuple[TypeReference, ...] = ()
    nullable: bool = False
    dependencies: tuple[_dependencies.Dependency, ...] = ()
    type_checking: bool = False


@dataclass(frozen=True, slots=True)
class ExternalModule:
    """An import path paired with the distribution that provides it.

    Several modules may share a dependency. Only writing a symbol records it.
    """

    module: str
    dependency: _dependencies.Dependency

    def __post_init__(self) -> None:
        if not _is_module(self.module):
            raise ValueError("An external module requires an absolute import path")

    def symbol(
        self,
        name: str,
        *,
        arguments: tuple[TypeReference, ...] = (),
        nullable: bool = False,
        type_checking: bool = False,
    ) -> TypeReference:
        """Return a reference that requests this module's dependency when used."""
        return TypeReference(
            name,
            self.module,
            arguments=arguments,
            nullable=nullable,
            dependencies=(self.dependency,),
            type_checking=type_checking,
        )


class SymbolProvider:
    """Naming for selected data shapes; IDs and wire names are never modified."""

    def __init__(
        self,
        model: Model,
        selection: Selection,
        *,
        package: str,
        reserved_member_names: Callable[[Shape], Collection[str]] | None = None,
    ) -> None:
        if not _DISTRIBUTION_NAME.fullmatch(package) or not _is_module(package):
            raise ValueError(
                f"Invalid Python package or distribution name: {package!r}"
            )
        self._model = model
        self._selection = selection
        self._package = package
        self._reserved_member_names: dict[ShapeId, frozenset[str]] = {}
        self._type_references: dict[ShapeId, TypeReference] = {}
        self._declaration_names: dict[ShapeId, str] = {}
        self._schema_names = _plan_schema_names(selection)
        self._union_variant_names: dict[ShapeId, str] = {}
        self._union_unknown_names: dict[ShapeId, str] = {}
        self._selected = frozenset(shape.id for shape in selection.shapes)
        self._reserved_declarations = _RESERVED_DECLARATIONS
        if any(
            shape.type not in _ENUMS
            and any(member.target == _UNIT for member in shape.members.values())
            for shape in selection.shapes
        ):
            self._reserved_declarations |= {"Unit"}
        self._shape_names: frozenset[str] = frozenset()
        declarations: dict[str, ShapeId] = {}
        for shape in selection.shapes:
            if shape.type not in DECLARATION_TYPES:
                continue
            self._check_collision(
                declarations, self.declaration_name(shape.id), shape.id
            )
            if reserved_member_names:
                self._reserved_member_names[shape.id] = frozenset(
                    reserved_member_names(shape)
                )
            members: dict[str, ShapeId] = {}
            for member in shape.members.values():
                self._check_collision(members, self.member_name(member.id), member.id)
        self._shape_names = frozenset((*declarations, *self._reserved_declarations))
        for shape in selection.shapes:
            if shape.type is not ShapeType.UNION:
                continue
            for member in shape.members.values():
                self._check_collision(
                    declarations, self.union_variant_name(member.id), member.id
                )
            self._check_collision(
                declarations, self.union_unknown_name(shape.id), shape.id
            )

    def declaration_name(self, shape_id: ShapeId | str) -> str:
        """Return a generated type's PascalCase name; aliases have no declaration."""
        shape = self._shape(shape_id)
        cached = self._declaration_names.get(shape.id)
        if cached is not None:
            return cached
        if shape.type not in DECLARATION_TYPES or self._model.is_prelude(shape):
            raise ModelError(f"No generated declaration for {shape.id}")
        service = self._selection.service
        name = service.rename.get(shape.id, shape.id.name) if service else shape.id.name
        result = _name(name, pascal=True, reserved=self._reserved_declarations)
        if not re.fullmatch(r"[A-Za-z0-9_]+", name) or not result.isidentifier():
            raise ModelError(
                f"Invalid Python declaration name {result!r} for {shape.id}"
            )
        self._declaration_names[shape.id] = result
        return result

    def schema_name(self, shape_id: ShapeId | str) -> str:
        """Return the module-level compact schema constant name."""
        shape = self._selected_shape(shape_id)
        if (
            shape.id.is_member
            or shape.is_mixin
            or shape.has_trait("trait")
            or shape.type
            in (ShapeType.SERVICE, ShapeType.OPERATION, ShapeType.RESOURCE)
        ):
            raise ModelError(f"No data schema for {shape.id} ({shape.type})")
        cached = self._schema_names.get(shape.id)
        if cached is not None:
            return cached
        if self._model.is_prelude(shape):
            return _name(shape.id.name, constant=True)
        raise ModelError(f"No schema name planned for {shape.id}")

    def union_variant_name(self, shape_id: ShapeId | str) -> str:
        """Return the generated class name for a union member."""
        member = self._shape(shape_id)
        if not isinstance(member, MemberShape):
            raise ModelError(f"Union variant naming requires a member ID: {member.id}")
        cached = self._union_variant_names.get(member.id)
        if cached is not None:
            return cached
        container = self._shape(member.container)
        if container.type is not ShapeType.UNION:
            raise ModelError(f"{member.id} is not a union member")
        container_name = self.declaration_name(container.id)
        capitalized = member.name[:1].upper() + member.name[1:]
        result = container_name + capitalized
        if result in self._shape_names:
            result = container_name + "_" + capitalized
        self._union_variant_names[member.id] = result
        return result

    def union_unknown_name(self, shape_id: ShapeId | str) -> str:
        """Return the generated unknown-variant class name for a union."""
        shape = self._shape(shape_id)
        cached = self._union_unknown_names.get(shape.id)
        if cached is not None:
            return cached
        if shape.type is not ShapeType.UNION:
            raise ModelError(f"{shape.id} is not a union")
        container_name = self.declaration_name(shape.id)
        result = container_name + "Unknown"
        if result in self._shape_names:
            result = container_name + "_Unknown"
        self._union_unknown_names[shape.id] = result
        return result

    def type_reference(self, shape_id: ShapeId | str) -> TypeReference:
        """Resolve a value type; enums use str/int to permit unknown values."""
        root = self._model.get_shape(shape_id).id
        # Entries are complete references, so a failed walk leaves the cache valid.
        resolved = self._type_references
        active: dict[ShapeId, None] = {}
        pending = [(root, False)]
        while pending:
            current, expanded = pending.pop()
            if current in resolved:
                continue
            shape = self._shape(current)
            if isinstance(shape, MemberShape):
                raise ModelError(
                    f"Type references require a target, not member ID {current}"
                )
            if isinstance(shape, (ListShape, MapShape)):
                targets = (
                    (shape.member.target,)
                    if isinstance(shape, ListShape)
                    else (shape.key.target, shape.value.target)
                )
                if expanded:
                    arguments = tuple(self.type_reference(target) for target in targets)
                    if shape.has_trait("sparse"):
                        arguments = (
                            *arguments[:-1],
                            replace(arguments[-1], nullable=True),
                        )
                    resolved[current] = TypeReference(
                        "list" if isinstance(shape, ListShape) else "dict",
                        "builtins",
                        arguments,
                    )
                    del active[current]
                else:
                    if current in active:
                        cycle = list(active)
                        cycle = [*cycle[cycle.index(current) :], current]
                        path = " -> ".join(str(item) for item in cycle)
                        raise ModelError(f"Collection-only cycle: {path}")
                    active[current] = None
                    pending.append((current, True))
                    pending.extend((target, False) for target in reversed(targets))
            elif current == ShapeId("smithy.api", "Unit"):
                resolved[current] = TypeReference("Unit", f"{self._package}.models")
            elif shape.type in (ShapeType.STRUCTURE, ShapeType.UNION):
                resolved[current] = TypeReference(
                    self.declaration_name(current), f"{self._package}.models"
                )
            elif shape.type is ShapeType.BLOB and shape.has_trait("streaming"):
                resolved[current] = _STREAMING_BLOB
            elif shape.type in _FIXED_TYPES:
                resolved[current] = _FIXED_TYPES[shape.type]
            else:
                raise ModelError(
                    f"No Python type reference for {current} ({shape.type})"
                )
        return resolved[root]

    def member_name(self, shape_id: ShapeId | str) -> str:
        """Return a field name or an enum constant, not a wire name."""
        member = self._shape(shape_id)
        if not isinstance(member, MemberShape):
            raise ModelError(f"Member naming requires a member ID: {member.id}")
        container = self._shape(member.container)
        if container.type not in DECLARATION_TYPES or self._model.is_prelude(container):
            raise ModelError(f"No generated member name for {member.id}")
        reserved = self._reserved_member_names.get(container.id, frozenset())
        if container.type in _ENUMS:
            return _name(
                member.name, constant=True, preserve_underscores=True, reserved=reserved
            )
        # Escaping for a client method's own parameter skips past the siblings'
        # names, as smithy_core._model_naming.escape_input_member_names does.
        # Every other reserved name gets one underscore, and may still collide.
        parameters = reserved & _OPERATION_PARAMETER_NAMES
        other = reserved - parameters
        name = _name(member.name, preserve_underscores=True, reserved=other)
        if name not in parameters:
            return name
        siblings = {
            _name(sibling.name, preserve_underscores=True, reserved=other)
            for sibling in container.members.values()
        }
        name += "_"
        while name in siblings:
            name += "_"
        return name

    @staticmethod
    def _check_collision(
        scope: dict[str, ShapeId], name: str, shape_id: ShapeId
    ) -> None:
        if name in scope:
            raise ModelError(
                f"Python name collision {name!r}: {scope[name]}, {shape_id}"
            )
        scope[name] = shape_id

    def _selected_shape(self, shape_id: ShapeId | str) -> Shape:
        shape = self._model.get_shape(shape_id)
        if shape.id.root not in self._selected and not self._model.is_prelude(shape):
            raise ModelError(f"Shape {shape.id} is not selected")
        return shape

    def _shape(self, shape_id: ShapeId | str) -> Shape:
        shape = self._selected_shape(shape_id)
        if (
            shape.is_mixin
            or shape.has_trait("trait")
            or shape.type
            in (ShapeType.SERVICE, ShapeType.OPERATION, ShapeType.RESOURCE)
        ):
            raise ModelError(f"No data symbol for {shape.id} ({shape.type})")
        return shape


class ClientSymbolProvider(SymbolProvider):
    """Data symbols plus service, operation, and dedicated I/O names.

    Control schemas share the data schema namespace. Client methods share the
    inherited runtime method namespace. Neither changes Smithy wire identifiers.
    """

    def __init__(
        self,
        model: Model,
        selection: Selection,
        *,
        package: str,
        operations: tuple[_OperationShape, ...],
        reserved_member_names: Callable[[Shape], Collection[str]] | None = None,
    ) -> None:
        if selection.service is None:
            raise ModelError("Client symbols require a selected service")
        super().__init__(
            model,
            selection,
            package=package,
            reserved_member_names=reserved_member_names,
        )
        service = selection.service
        self._service_name = _name(
            service.id.name,
            pascal=True,
            reserved={"Client", "AsyncClient", "Config", "AsyncConfig"},
        )
        self._operation_names: dict[ShapeId, str] = {}
        self._io_names: dict[ShapeId, tuple[str, str]] = {}
        candidates: dict[str, ShapeId] = {}
        for operation in operations:
            context_name = service.rename.get(operation.id, operation.id.name)
            name = _name(context_name, preserve_underscores=True)
            self._check_collision(candidates, name, operation.id)
            stem = _name(context_name, pascal=True)
            self._io_names[operation.id] = (stem + "Input", stem + "Output")
        used = set(candidates) | _CLIENT_METHOD_NAMES
        for name, shape_id in candidates.items():
            if name in _CLIENT_METHOD_NAMES:
                while name in used:
                    name += "_"
            self._operation_names[shape_id] = name
            used.add(name)

        used_schemas = set(_plan_schema_names(selection).values())
        used_schemas.update(self.model_names())
        self._control_schemas: dict[ShapeId, str] = {}
        for shape in (service, *operations):
            base = _name(service.rename.get(shape.id, shape.id.name), constant=True)
            name = base
            suffix = 2
            while name in used_schemas:
                name = f"{base}_{suffix}"
                suffix += 1
            self._control_schemas[shape.id] = name
            used_schemas.add(name)

    @property
    def service_name(self) -> str:
        """The sync client class name."""
        return self._service_name

    @property
    def aio_service_name(self) -> str:
        """The async client class name."""
        return "Async" + self._service_name

    def operation_name(self, shape_id: ShapeId | str) -> str:
        """The public method name for a contained operation."""
        operation = self._model.expect_shape(shape_id, _OperationShape)
        try:
            return self._operation_names[operation.id]
        except KeyError as error:
            raise ModelError(f"Operation {operation.id} is not selected") from error

    def operation_io_names(self, shape_id: ShapeId | str) -> tuple[str, str]:
        """Preferred dedicated input/output names for a contained operation."""
        operation = self._model.expect_shape(shape_id, _OperationShape)
        try:
            return self._io_names[operation.id]
        except KeyError as error:
            raise ModelError(f"Operation {operation.id} is not selected") from error

    def schema_name(self, shape_id: ShapeId | str) -> str:
        """A data, service, or operation compact schema constant."""
        shape = self._model.get_shape(shape_id)
        if shape.id in self._control_schemas:
            return self._control_schemas[shape.id]
        return super().schema_name(shape.id)

    def model_names(self) -> frozenset[str]:
        """Names reserved by public model declarations and generated variants."""
        names = set(self._reserved_declarations)
        for shape in self._selection.shapes:
            if shape.type not in DECLARATION_TYPES:
                continue
            names.add(self.declaration_name(shape.id))
            if shape.type is ShapeType.UNION:
                names.add(self.union_unknown_name(shape.id))
                names.update(
                    self.union_variant_name(member.id)
                    for member in shape.members.values()
                )
        return frozenset(names)


_CLIENT_METHOD_NAMES = frozenset(
    {
        "close",
        "__init__",
        "__enter__",
        "__exit__",
        "__aenter__",
        "__aexit__",
        "_invoke",
        "_prepare_call",
        "_ensure_setup",
        "_new_config",
        "_post_setup",
        "_client_plugins",
        "_pipeline_type",
        "_call_type",
        "_config",
        "_plugins",
        "_setup_done",
        "_closed",
        "_transport",
        "_derive_lock",
        "_retry_strategy_resolver",
        "_resolve_retry_strategy",
        "_build_call",
        "_raise_if_closed",
        "_close",
        "_setup",
        "_prepare",
    }
)


# Union of Python 3.12-3.15 hard keywords, independent of the host interpreter.
# Soft keywords (match, case, type, lazy, _) remain ordinary identifiers here.
# Update this when adding support for another Python version.
_KEYWORDS = frozenset(
    "False None True and as assert async await break class continue def del "
    "elif else except finally for from global if import in is lambda nonlocal "
    "not or pass raise return try while with yield".split()
)
_ENUMS = frozenset({ShapeType.ENUM, ShapeType.INT_ENUM})
# The names generated client methods use besides their input members: the
# parameters they declare, and the models module alias their bodies reference.
# Paginator and waiter options are reserved on every operation input, so an
# input's names don't depend on its pagination or waiters.
# Where a caller reserves one, it is escaped past its siblings, as the runtime
# escapes it, rather than colliding like other reserved names.
# CAUTION: mirrors smithy_core._model_naming._RESERVED_INPUT_MEMBERS and
# PythonSymbolProvider.OPERATION_PARAMETER_NAMES.
_OPERATION_PARAMETER_NAMES = frozenset(
    {
        "self",
        "plugins",
        "_models",
        "stop_on_same_token",
        "max_wait_time",
        "min_delay",
        "max_delay",
    }
)
_RESERVED_DECLARATIONS = frozenset({"ServiceError"})
_UNIT = ShapeId("smithy.api", "Unit")
_DISTRIBUTION_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
_ACRONYM_BOUNDARY = re.compile(r"([A-Z]+)([A-Z][a-z])")
_WORD_BOUNDARY = re.compile(r"([a-z0-9])([A-Z])")

_STREAMING_BLOB = TypeReference(
    "StreamingBlob",
    "smithy_core.aio.interfaces",
    dependencies=(_dependencies.SMITHY_CORE,),
)

# Types whose reference never depends on the shape: Smithy's simple types, with
# enums widened to str/int so unknown values remain representable.
_FIXED_TYPES = {
    ShapeType.BOOLEAN: TypeReference("bool", "builtins"),
    ShapeType.STRING: TypeReference("str", "builtins"),
    ShapeType.ENUM: TypeReference("str", "builtins"),
    ShapeType.INT_ENUM: TypeReference("int", "builtins"),
    **dict.fromkeys(
        (
            ShapeType.BYTE,
            ShapeType.SHORT,
            ShapeType.INTEGER,
            ShapeType.LONG,
            ShapeType.BIG_INTEGER,
        ),
        TypeReference("int", "builtins"),
    ),
    ShapeType.FLOAT: TypeReference("float", "builtins"),
    ShapeType.DOUBLE: TypeReference("float", "builtins"),
    ShapeType.BLOB: TypeReference("bytes", "builtins"),
    ShapeType.BIG_DECIMAL: TypeReference("Decimal", "decimal"),
    ShapeType.TIMESTAMP: TypeReference("datetime", "datetime"),
    ShapeType.DOCUMENT: TypeReference(
        "Document", "smithy_core.documents", dependencies=(_dependencies.SMITHY_CORE,)
    ),
}


def _is_module(name: str) -> bool:
    return all(
        part.isidentifier() and unicodedata.normalize("NFKC", part) not in _KEYWORDS
        for part in name.split(".")
    )


def _name(
    value: str,
    *,
    pascal: bool = False,
    constant: bool = False,
    preserve_underscores: bool = False,
    reserved: Collection[str] = (),
) -> str:
    if pascal:
        result = "".join(word[:1].upper() + word[1:] for word in value.split("_"))
    else:
        value = _ACRONYM_BOUNDARY.sub(r"\1_\2", value)
        value = _WORD_BOUNDARY.sub(r"\1_\2", value)
        result = (
            value.lower()
            if preserve_underscores
            else "_".join(word.lower() for word in value.split("_") if word)
        )
    if result[:1].isdigit():
        result = "_" + result
    if result.startswith("__") and not result.endswith("__"):
        result += "___"
    elif (
        result in _KEYWORDS
        or result in reserved
        or (constant and result.upper() in reserved)
    ):
        result += "_"
    if constant:
        result = _escape_enum_underscores(result).upper()
    return result


def _escape_enum_underscores(name: str) -> str:
    if name.startswith("__"):
        return name + "_" if name.endswith("__") and not name.endswith("___") else name
    if name.startswith("_") and name.endswith("_") and not name.endswith("__"):
        return name + "_"
    return name


def _plan_schema_names(selection: Selection) -> dict[ShapeId, str]:
    names: dict[ShapeId, str] = {}
    used: set[str] = set()
    for shape in selection.shapes:
        selected = (
            selection.service.rename.get(shape.id, shape.id.name)
            if selection.service
            else shape.id.name
        )
        base = _name(selected, constant=True)
        name = base
        suffix = 2
        while name in used:
            name = f"{base}_{suffix}"
            suffix += 1
        used.add(name)
        names[shape.id] = name
    return names
