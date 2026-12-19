# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Planning and emission for compact, lazily hydrated schemas."""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from enum import Enum
from math import ceil, isfinite, sqrt
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from . import _graphs
from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import model as _model
from . import symbols as _symbols

if TYPE_CHECKING:
    from .generation import GenerationContext, ModelArtifactSettings
    from .writer import PythonWriter

__all__ = ["SchemaGenerator", "SchemaPlan"]

_PARTITION_BALANCE_TOLERANCE: Final = 0.25
_MIN_COMMON_OPERATION_COUNT: Final = 12
_AFFINITY_PASSES: Final = 3


@dataclass(frozen=True, slots=True)
class SchemaPlan:
    """Derived semantic data used to emit compact schemas."""

    shapes: tuple[_model.Shape, ...]
    partition_groups: tuple[tuple[_model.Shape, ...], ...]
    operations_by_group: tuple[frozenset[_model.ShapeId], ...]
    names: Mapping[_model.ShapeId, str]
    strings: Mapping[str, str]
    traits: Mapping[_model.ShapeId, _TraitPlan]
    shape_weights: Mapping[_model.ShapeId, int]

    @classmethod
    def from_shapes(
        cls,
        model: _model.Model,
        shapes: tuple[_model.Shape, ...],
        symbols: _symbols.SymbolProvider,
        *,
        retained_traits: Collection[_model.ShapeId] = (),
    ) -> SchemaPlan:
        """Plan schema order, filtered traits, names, and interned strings.

        ``retained_traits`` are kept even when the model omits their definitions.
        """
        emitted = _topological_order(model, shapes)
        operations = tuple(
            shape for shape in emitted if isinstance(shape, _model.OperationShape)
        )
        partition_groups = _merge_operation_groups(
            operations, _recursive_groups(emitted)
        )
        operations_by_group = _operations_by_group(
            partition_groups,
            _operation_closures(emitted, operations),
        )
        included = _included_traits(model) | frozenset(retained_traits)
        inputs = {
            operation.input for operation in model.iter_shapes(_model.OperationShape)
        }
        outputs = {
            operation.output for operation in model.iter_shapes(_model.OperationShape)
        }
        strings = _StringStore()
        filtered: dict[_model.ShapeId, _FilteredTraits] = {}
        for shape in emitted:
            additional: list[_model.ShapeId] = []
            if shape.type is _model.ShapeType.STRUCTURE:
                if shape.id in inputs:
                    additional.append(_INPUT_TRAIT)
                if shape.id in outputs:
                    additional.append(_OUTPUT_TRAIT)
            filtered[shape.id] = _filter_traits(shape, included, additional)
            strings.intern(shape.id.namespace, preferred="n")
            strings.intern(shape.id.name)
            _intern_traits(strings, filtered[shape.id])
            for member in shape.members.values():
                filtered[member.id] = _filter_traits(member, included)
                # A primitive target is written as its boxed shape, which has no
                # default, so the member carries the primitive's.
                if (
                    member.target in _PRIMITIVE_DEFAULTS
                    and _DEFAULT_TRAIT in included
                    and _DEFAULT_TRAIT not in filtered[member.id]
                ):
                    filtered[member.id][_DEFAULT_TRAIT] = _PRIMITIVE_DEFAULTS[
                        member.target
                    ]
                strings.intern(member.name)
                _intern_traits(strings, filtered[member.id])

        names = {shape.id: symbols.schema_name(shape.id) for shape in emitted}
        return cls(
            shapes=emitted,
            partition_groups=partition_groups,
            operations_by_group=operations_by_group,
            names=MappingProxyType(names),
            strings=MappingProxyType(strings.values),
            traits=MappingProxyType(
                {key: _plan_traits(value) for key, value in filtered.items()}
            ),
            shape_weights=MappingProxyType(
                {
                    shape.id: _schema_shape_weight(
                        shape, filtered, strings.values, names, symbols
                    )
                    for shape in emitted
                }
            ),
        )


class SchemaGenerator:
    """Emit the compact schema module for a standalone types package."""

    def generate(self, context: GenerationContext[ModelArtifactSettings]) -> None:
        """Register ``<package>._private.schemas`` with the file manifest."""
        import_name = context.settings.import_name
        directory = import_name.replace(".", "/")
        plan = context.plan.schemas
        size = context.settings.schema_partition_size
        if size is None or len(plan.shapes) <= size:
            writer = context.files.python_module(
                f"src/{directory}/_private/schemas.py",
                f"{import_name}._private.schemas",
            )
            _write_schema_module(writer, plan, plan.shapes)
            return

        partitions = _schema_partitions(plan, size)
        width = len(str(len(partitions) - 1))
        _write_schema_facade(
            context.files.python_module(
                f"src/{directory}/_private/schemas.py",
                f"{import_name}._private.schemas",
            ),
            plan,
            partitions,
        )
        for index, shapes in enumerate(partitions):
            module = f"schemas_{index:0{width}d}"
            _write_schema_module(
                context.files.python_module(
                    f"src/{directory}/_private/{module}.py",
                    f"{import_name}._private.{module}",
                ),
                plan,
                shapes,
                facade=_SCHEMAS_FACADE,
            )


_IMPORT_MODULE: Final = _symbols.TypeReference("import_module", "importlib")
_SCHEMAS_FACADE: Final = _symbols.TypeReference("schemas", ".")


def _write_schema_facade(
    writer: PythonWriter,
    plan: SchemaPlan,
    partitions: tuple[tuple[_model.Shape, ...], ...],
) -> None:
    width = len(str(len(partitions) - 1))
    writer.line("_PARTITION_NAMES: tuple[tuple[str, ...], ...] = (")
    with writer.indent():
        for index, shapes in enumerate(partitions):
            module = f".schemas_{index:0{width}d}"
            writer.line("(")
            with writer.indent():
                for shape in shapes:
                    name = plan.names[shape.id]
                    writer._links.lazy_exports[name] = module  # pyright: ignore[reportPrivateUsage]
                    writer.line(repr(name), ",")
            writer.line("),")
    writer.line(")")
    writer.line("_PARTITIONS = {")
    with writer.indent():
        writer.line("name: index")
        writer.line("for index, names in enumerate(_PARTITION_NAMES)")
        writer.line("for name in names")
    writer.line("}")
    writer.line(
        "__all__ = list(_PARTITIONS)  # pyright: ignore[reportUnsupportedDunderAll]"
    )
    writer.line("del _PARTITION_NAMES")
    writer.line("def __getattr__(name: str):")
    with writer.indent():
        writer.line("try:")
        with writer.indent():
            writer.line("partition = _PARTITIONS[name]")
        writer.line("except KeyError as error:")
        with writer.indent():
            writer.line("raise AttributeError(name) from error")
        writer.line(
            "module = ",
            _IMPORT_MODULE,
            f'(f".schemas_{{partition:0{width}d}}", __package__)',
        )
        writer.line("value = getattr(module, name)")
        writer.line("globals()[name] = value")
        writer.line("return value")
    writer.line()
    writer.line()
    writer.line("def __dir__() -> list[str]:")
    with writer.indent():
        writer.line("return sorted({*globals(), *__all__})")


def _write_schema_module(
    writer: PythonWriter,
    plan: SchemaPlan,
    shapes: tuple[_model.Shape, ...],
    *,
    facade: _symbols.TypeReference | None = None,
) -> None:
    local = frozenset(shape.id for shape in shapes)
    strings = _schema_strings(plan, shapes)
    for value, name in plan.strings.items():
        if value in strings:
            writer.line(name, " = ", repr(value))
    if strings:
        writer.line()

    written: set[_model.ShapeId] = set()
    for shape in shapes:
        _write_shape(writer, plan, shape, written, local=local, facade=facade)
        written.add(shape.id)


# This contract is intentionally local to the generator. It must match
# smithy_core._schema_compact without making smithy-python import smithy-core.
_ENCODING_VERSION: Final = 2
_UNIT_INT: Final = -1

_TYPE_INTS: Final[Mapping[_model.ShapeType, int]] = {
    _model.ShapeType.BLOB: 1,
    _model.ShapeType.BOOLEAN: 2,
    _model.ShapeType.STRING: 3,
    _model.ShapeType.TIMESTAMP: 4,
    _model.ShapeType.BYTE: 5,
    _model.ShapeType.SHORT: 6,
    _model.ShapeType.INTEGER: 7,
    _model.ShapeType.LONG: 8,
    _model.ShapeType.FLOAT: 9,
    _model.ShapeType.DOUBLE: 10,
    _model.ShapeType.BIG_INTEGER: 11,
    _model.ShapeType.BIG_DECIMAL: 12,
    _model.ShapeType.DOCUMENT: 13,
    _model.ShapeType.ENUM: 14,
    _model.ShapeType.INT_ENUM: 15,
    _model.ShapeType.LIST: 16,
    _model.ShapeType.MAP: 17,
    _model.ShapeType.STRUCTURE: 18,
    _model.ShapeType.UNION: 19,
    _model.ShapeType.SERVICE: 21,
    _model.ShapeType.OPERATION: 23,
}


def _shape_id(value: str) -> _model.ShapeId:
    return _model.ShapeId.from_string(value)


_PRIMITIVE_DEFAULTS: Final[Mapping[_model.ShapeId, _model.Node]] = {
    _shape_id("smithy.api#PrimitiveBoolean"): False,
    **{
        _shape_id(f"smithy.api#Primitive{name}"): 0
        for name in ("Byte", "Short", "Integer", "Long", "Float", "Double")
    },
}

_PRELUDE_INTS: Final[Mapping[_model.ShapeId, int]] = {
    _shape_id("smithy.api#Blob"): 1,
    _shape_id("smithy.api#Boolean"): 2,
    _shape_id("smithy.api#String"): 3,
    _shape_id("smithy.api#Timestamp"): 4,
    _shape_id("smithy.api#Byte"): 5,
    _shape_id("smithy.api#Short"): 6,
    _shape_id("smithy.api#Integer"): 7,
    _shape_id("smithy.api#Long"): 8,
    _shape_id("smithy.api#Float"): 9,
    _shape_id("smithy.api#Double"): 10,
    _shape_id("smithy.api#BigInteger"): 11,
    _shape_id("smithy.api#BigDecimal"): 12,
    _shape_id("smithy.api#Document"): 13,
    # As in the Java generator, primitives share their boxed shapes' targets.
    _shape_id("smithy.api#PrimitiveBoolean"): 2,
    _shape_id("smithy.api#PrimitiveByte"): 5,
    _shape_id("smithy.api#PrimitiveShort"): 6,
    _shape_id("smithy.api#PrimitiveInteger"): 7,
    _shape_id("smithy.api#PrimitiveLong"): 8,
    _shape_id("smithy.api#PrimitiveFloat"): 9,
    _shape_id("smithy.api#PrimitiveDouble"): 10,
    _shape_id("smithy.api#Unit"): _UNIT_INT,
}

# Bit position must match smithy_core._schema_compact._TRAIT_BITS.
_TRAIT_BITS: Final = tuple(
    map(
        _shape_id,
        (
            "smithy.api#required",
            "smithy.api#idempotencyToken",
            "smithy.api#sensitive",
            "smithy.api#httpLabel",
            "smithy.api#httpPayload",
            "smithy.api#idempotent",
            "smithy.api#sparse",
            "smithy.api#httpResponseCode",
            "smithy.api#hostLabel",
            "smithy.api#requiresLength",
            "smithy.api#httpQueryParams",
            "smithy.api#notProperty",
        ),
    )
)
_TRAIT_BIT_INDEX: Final = {
    trait_id: index for index, trait_id in enumerate(_TRAIT_BITS)
}

# This is the client-side set from Java's SchemaTraitFilterIndex. Constraint
# traits are intentionally omitted because standalone types do not enable
# server-side validation.
_INCLUDED_TRAITS: Final = frozenset(
    map(
        _shape_id,
        (
            "smithy.api#sparse",
            "smithy.api#sensitive",
            "smithy.api#idempotencyToken",
            "smithy.api#default",
            "smithy.api#enumValue",
            "smithy.api#required",
            "smithy.api#clientOptional",
            "smithy.api#input",
            "smithy.api#output",
            "smithy.api#timestampFormat",
            "smithy.synthetic#originalShapeId",
            "aws.api#service",
            # Endpoint parameter plans read these at runtime.
            "smithy.rules#contextParam",
            "smithy.rules#staticContextParams",
            "smithy.rules#operationContextParams",
            "smithy.api#longPoll",
            "smithy.api#requestCompression",
            "smithy.api#jsonName",
            "smithy.api#mediaType",
            "smithy.api#xmlAttribute",
            "smithy.api#xmlFlattened",
            "smithy.api#xmlName",
            "smithy.api#xmlNamespace",
            "smithy.api#streaming",
            "smithy.api#endpoint",
            "smithy.api#error",
            "smithy.api#retryable",
            "smithy.api#requiresLength",
            "smithy.api#eventHeader",
            "smithy.api#eventPayload",
            "smithy.api#httpError",
            "smithy.api#http",
            "smithy.api#httpHeader",
            "smithy.api#httpQuery",
            "smithy.api#httpLabel",
            "smithy.api#httpPayload",
            "smithy.api#httpPrefixHeaders",
            "smithy.api#httpQueryParams",
            "smithy.api#httpResponseCode",
            "smithy.api#hostLabel",
            # The loaded model has no prelude shapes to mark these as auth definitions.
            "smithy.api#httpBasicAuth",
            "smithy.api#httpDigestAuth",
            "smithy.api#httpBearerAuth",
            "smithy.api#httpApiKeyAuth",
            # awsJson1_0 and rpcv2 read these at runtime for query compatibility.
            "aws.protocols#awsQueryCompatible",
            "aws.protocols#awsQueryError",
            # ec2Query reads this at runtime. Java includes it from the protocol's
            # definition, which service models don't carry.
            "aws.protocols#ec2QueryName",
            # The flexible checksums interceptor reads this from operations.
            "aws.protocols#httpChecksum",
            # restXml reads this to take an output from its root element's text.
            "aws.customizations#s3UnwrappedXmlOutput",
            # The waiter runtime reads an operation's waiters from its schema.
            "smithy.waiters#waitable",
        ),
    )
)
_DEFAULT_TRAIT: Final = _shape_id("smithy.api#default")
_INPUT_TRAIT: Final = _shape_id("smithy.api#input")
_OUTPUT_TRAIT: Final = _shape_id("smithy.api#output")
_DEFINITION_TRAITS: Final = (
    _shape_id("smithy.api#protocolDefinition"),
    _shape_id("smithy.api#authDefinition"),
)

_STATIC_SCHEMA: Final = _symbols.TypeReference(
    "StaticSchema",
    "smithy_core._schema_compact",
    dependencies=(_dependencies.SMITHY_CORE,),
)
_STATIC_OPERATION_SCHEMA: Final = _symbols.TypeReference(
    "StaticOperationSchema",
    "smithy_core._schema_compact",
    dependencies=(_dependencies.SMITHY_CORE,),
)
_MAPPING_PROXY: Final = _symbols.TypeReference("MappingProxyType", "types")
_TYPED_MAPPING_PROXY: Final = _symbols.TypeReference(
    "MappingProxyType",
    "types",
    arguments=(
        _symbols.TypeReference("str", "builtins"),
        _symbols.TypeReference("object", "builtins"),
    ),
)

type _SourcePart = str | _symbols.TypeReference
type _TraitPlan = int | Mapping[_model.ShapeId, _model.Node]


class _Valueless(Enum):
    VALUELESS = "valueless"


type _FilteredTraits = dict[_model.ShapeId, _model.Node | _Valueless]


def _write_shape(
    writer: PythonWriter,
    plan: SchemaPlan,
    shape: _model.Shape,
    written: set[_model.ShapeId],
    *,
    local: Collection[_model.ShapeId],
    facade: _symbols.TypeReference | None,
) -> None:
    is_operation = isinstance(shape, _model.OperationShape)
    annotation = _STATIC_OPERATION_SCHEMA if is_operation else _STATIC_SCHEMA
    writer.line(plan.names[shape.id], ": ", annotation, " = (")
    with writer.indent():
        writer.line(f"{_TYPE_INTS[shape.type]},")
        writer.line(plan.strings[shape.id.namespace], ",")
        writer.line(plan.strings[shape.id.name], ",")
        writer.line(*_trait_parts(plan, plan.traits[shape.id]), ",")
        if shape.members:
            # Tuples are written inline, without a trailing comma unless they hold
            # one item, so a formatter packs them instead of one item per line.
            names = [plan.strings[member.name] for member in shape.members.values()]
            writer.line(*_inline_tuple([[name] for name in names]), ",")
            targets = [
                [
                    "(",
                    *_schema_ref(
                        plan, member.target, written, local=local, facade=facade
                    ),
                    ", ",
                    *_trait_parts(plan, plan.traits[member.id]),
                    ")",
                ]
                for member in shape.members.values()
            ]
            writer.line(*_inline_tuple(targets), ",")
        if isinstance(shape, _model.OperationShape):

            def ref(target: _model.ShapeId) -> tuple[_SourcePart, ...]:
                return _schema_ref(plan, target, written, local=local, facade=facade)

            writer.line(*ref(shape.input), ",")
            writer.line(*ref(shape.output), ",")
            writer.line(*_inline_tuple([list(ref(e)) for e in shape.errors]), ",")
    writer.line(")")
    writer.line()


def _inline_tuple(items: list[list[_SourcePart]]) -> tuple[_SourcePart, ...]:
    parts: list[_SourcePart] = ["("]
    for index, item in enumerate(items):
        parts.extend((", " if index else "", *item))
    parts.append(",)" if len(items) == 1 else ")")
    return tuple(parts)


def _included_traits(model: _model.Model) -> frozenset[_model.ShapeId]:
    included = set(_INCLUDED_TRAITS)
    for shape in model.iter_shapes():
        for definition_trait in _DEFINITION_TRAITS:
            if not shape.has_trait(definition_trait):
                continue
            included.add(shape.id)
            definition = shape.get_trait(definition_trait)
            if not isinstance(definition, Mapping):
                continue
            referenced = definition.get("traits")
            if not isinstance(referenced, tuple):
                continue
            for value in referenced:
                if isinstance(value, str):
                    included.add(_shape_id(value))
    return frozenset(included)


def _filter_traits(
    shape: _model.Shape,
    included: frozenset[_model.ShapeId],
    additional: Collection[_model.ShapeId] = (),
) -> _FilteredTraits:
    filtered: _FilteredTraits = {}
    for trait_id, value in shape.traits.items():
        if trait_id not in included:
            continue
        valueless = (
            trait_id != _DEFAULT_TRAIT and isinstance(value, Mapping) and not value
        )
        filtered[trait_id] = _Valueless.VALUELESS if valueless else value
    for trait_id in additional:
        filtered[trait_id] = _Valueless.VALUELESS
    return filtered


def _plan_traits(filtered: _FilteredTraits) -> _TraitPlan:
    bits = 0
    values: dict[_model.ShapeId, _model.Node] = {}
    valueless_bits: list[_model.ShapeId] = []
    for trait_id, value in filtered.items():
        bit = _TRAIT_BIT_INDEX.get(trait_id)
        if value is _Valueless.VALUELESS:
            if bit is None:
                values[trait_id] = None
            else:
                bits |= 1 << bit
                valueless_bits.append(trait_id)
        else:
            values[trait_id] = value
    if not values:
        return bits
    values.update(dict.fromkeys(valueless_bits))
    return MappingProxyType(values)


def _trait_parts(plan: SchemaPlan, traits: _TraitPlan) -> tuple[_SourcePart, ...]:
    if isinstance(traits, int):
        return (str(traits),)
    parts: list[_SourcePart] = ["{"]
    for index, (trait_id, value) in enumerate(traits.items()):
        if index:
            parts.append(", ")
        parts.extend((plan.strings[str(trait_id)], ": "))
        parts.extend(
            _node_parts(
                value,
                strings=plan.strings,
                intern_string=True,
            )
        )
    parts.append("}")
    return tuple(parts)


def _node_parts(
    value: _model.Node,
    *,
    strings: Mapping[str, str],
    intern_string: bool = False,
) -> tuple[_SourcePart, ...]:
    if value is None:
        return ("None",)
    if isinstance(value, bool):
        return ("True" if value else "False",)
    if isinstance(value, str):
        if intern_string:
            return (strings[value],)
        return (repr(value),)
    if isinstance(value, float) and not isfinite(value):
        raise _exceptions.CodegenError("Cannot emit a non-finite numeric trait value")
    if isinstance(value, int | float):
        return (repr(value),)
    if isinstance(value, tuple):
        parts: list[_SourcePart] = ["("]
        for index, item in enumerate(value):
            if index:
                parts.append(", ")
            parts.extend(_node_parts(item, strings=strings))
        if len(value) == 1:
            parts.append(",")
        parts.append(")")
        return tuple(parts)

    proxy = _TYPED_MAPPING_PROXY if not value else _MAPPING_PROXY
    parts = [proxy, "({"]
    for index, (key, item) in enumerate(value.items()):
        if index:
            parts.append(", ")
        parts.extend((repr(key), ": "))
        parts.extend(_node_parts(item, strings=strings))
    parts.append("})")
    return tuple(parts)


def _schema_ref(
    plan: SchemaPlan,
    target: _model.ShapeId,
    written: set[_model.ShapeId],
    *,
    local: Collection[_model.ShapeId],
    facade: _symbols.TypeReference | None,
) -> tuple[_SourcePart, ...]:
    if (prelude := _PRELUDE_INTS.get(target)) is not None:
        return (str(prelude),)
    try:
        name = plan.names[target]
    except KeyError as error:
        raise _exceptions.CodegenError(
            f"Schema target {target} was not selected"
        ) from error
    if target in local:
        return (name if target in written else f"lambda: {name}",)
    if facade is None:
        raise _exceptions.CodegenError(f"Schema target {target} is not in this module")
    return ("lambda: ", facade, ".", name)


def _topological_order(
    model: _model.Model,
    shapes: tuple[_model.Shape, ...],
) -> tuple[_model.Shape, ...]:
    selected = {shape.id: shape for shape in shapes}
    nodes: dict[_model.ShapeId, _model.Shape] = {}
    for shape in model.iter_shapes():
        nodes[shape.id] = shape
        for member in shape.members.values():
            nodes[member.id] = member
    targets = {node_id: _neighbors(node, nodes) for node_id, node in nodes.items()}
    # Shapes that normalization left unreferenced must not seed the traversal.
    pending = [
        *selected,
        *(shape.id for shape in model.iter_shapes(_model.ServiceShape)),
    ]
    reachable = set(pending)
    while pending:
        for target in targets.get(pending.pop(), ()):
            if target not in reachable:
                reachable.add(target)
                pending.append(target)
    order = sorted(reachable, key=_graphs.id_order)

    recursive = _graphs.reaching_cycles(targets)
    visited: set[_model.ShapeId] = set()
    finished: list[_model.ShapeId] = []
    for root in order:
        if root in visited:
            continue
        visited.add(root)
        stack = [_Frame(root)]
        while stack:
            frame = stack[-1]
            node_targets = targets[frame.node]
            if frame.next < len(node_targets):
                target = node_targets[frame.next]
                frame.next += 1
                if target not in visited:
                    visited.add(target)
                    stack.append(_Frame(target))
                continue
            stack.pop()
            if frame.node not in recursive:
                finished.append(frame.node)

    ordered = (*finished, *_recursive_order(order, targets, recursive))
    missing = selected.keys() - set(ordered)
    if missing:
        raise _exceptions.CodegenError(
            f"Schema shape {min(missing, key=_graphs.id_order)} is not in the model"
        )
    return tuple(selected[shape_id] for shape_id in ordered if shape_id in selected)


@dataclass(slots=True)
class _Frame:
    node: _model.ShapeId
    next: int = 0


_MAX_CLOSURE_EDGES: Final = 1_000_000
_OBJECT_TRAIT_VALUE_WEIGHT: Final = 53
_ARRAY_TRAIT_VALUE_WEIGHT: Final = 52


def _neighbors(
    node: _model.Shape,
    nodes: Mapping[_model.ShapeId, _model.Shape],
) -> tuple[_model.ShapeId, ...]:
    if isinstance(node, _model.MemberShape):
        candidates: tuple[_model.ShapeId, ...] = (node.target,)
    else:
        candidates = tuple(member.id for member in node.members.values())
        if isinstance(node, _model.OperationShape):
            candidates += (node.input, node.output, *node.errors)
        elif isinstance(node, _model.ServiceShape):
            candidates += (*node.operations, *node.resources, *node.errors)
        elif isinstance(node, _model.ResourceShape):
            candidates += (
                *node.identifiers.values(),
                *node.properties.values(),
                *(
                    target
                    for target in (
                        node.create,
                        node.put,
                        node.read,
                        node.update,
                        node.delete,
                        node.list,
                    )
                    if target is not None
                ),
                *node.operations,
                *node.collection_operations,
                *node.resources,
            )
    return tuple(
        sorted(
            {target for target in candidates if target != node.id and target in nodes},
            key=_graphs.id_order,
        )
    )


def _recursive_order(
    order: list[_model.ShapeId],
    targets: Mapping[_model.ShapeId, tuple[_model.ShapeId, ...]],
    recursive: set[_model.ShapeId],
) -> list[_model.ShapeId]:
    recursive_targets = {
        node_id: [target for target in targets[node_id] if target in recursive]
        for node_id in order
        if node_id in recursive
    }
    budget = _MAX_CLOSURE_EDGES
    by_length: dict[int, list[_model.ShapeId]] = {}
    for root in order:
        if root not in recursive:
            continue
        total = 0
        if budget > 0:
            visited = {root}
            path_length = 0
            stack = [_Frame(root)]
            while stack:
                frame = stack[-1]
                node_id = frame.node
                node_targets = recursive_targets[node_id]
                if frame.next < len(node_targets):
                    target = node_targets[frame.next]
                    frame.next += 1
                    if target in visited:
                        if budget <= 0:
                            break
                        size = path_length + 1
                        total += size
                        budget -= size
                    else:
                        path_length += 1
                        visited.add(target)
                        stack.append(_Frame(target))
                else:
                    stack.pop()
                    visited.discard(node_id)
                    if path_length:
                        path_length -= 1
        by_length.setdefault(total, []).append(root)
    return [node_id for length in sorted(by_length) for node_id in by_length[length]]


def _recursive_groups(
    shapes: tuple[_model.Shape, ...],
) -> tuple[tuple[_model.Shape, ...], ...]:
    by_id = {shape.id: shape for shape in shapes}
    positions = {shape.id: index for index, shape in enumerate(shapes)}
    graph = {
        shape.id: tuple(
            target for target in _schema_references(shape) if target in by_id
        )
        for shape in shapes
    }
    reverse: dict[_model.ShapeId, list[_model.ShapeId]] = {
        shape.id: [] for shape in shapes
    }
    for source, targets in graph.items():
        for target in targets:
            reverse[target].append(source)

    finished: list[_model.ShapeId] = []
    visited: set[_model.ShapeId] = set()
    for root in graph:
        if root in visited:
            continue
        visited.add(root)
        pending: list[tuple[_model.ShapeId, int]] = [(root, 0)]
        while pending:
            current, index = pending[-1]
            targets = graph[current]
            if index == len(targets):
                finished.append(current)
                pending.pop()
                continue
            target = targets[index]
            pending[-1] = (current, index + 1)
            if target not in visited:
                visited.add(target)
                pending.append((target, 0))

    recursive_components: dict[_model.ShapeId, tuple[_model.ShapeId, ...]] = {}
    visited.clear()
    for root in reversed(finished):
        if root in visited:
            continue
        component: list[_model.ShapeId] = []
        component_pending = [root]
        visited.add(root)
        while component_pending:
            current = component_pending.pop()
            component.append(current)
            for target in reverse[current]:
                if target not in visited:
                    visited.add(target)
                    component_pending.append(target)
        if len(component) > 1 or root in graph[root]:
            ordered_component = tuple(sorted(component, key=positions.__getitem__))
            for shape_id in component:
                recursive_components[shape_id] = ordered_component

    groups: list[tuple[_model.Shape, ...]] = []
    grouped: set[_model.ShapeId] = set()
    for shape in shapes:
        if shape.id in grouped:
            continue
        group_ids = recursive_components.get(shape.id, (shape.id,))
        groups.append(tuple(by_id[shape_id] for shape_id in group_ids))
        grouped.update(group_ids)
    return tuple(groups)


def _schema_references(shape: _model.Shape) -> tuple[_model.ShapeId, ...]:
    references = dict.fromkeys(member.target for member in shape.members.values())
    if isinstance(shape, _model.OperationShape):
        references.update(dict.fromkeys((shape.input, shape.output, *shape.errors)))
    return tuple(references)


def _merge_operation_groups(
    operations: tuple[_model.OperationShape, ...],
    groups: tuple[tuple[_model.Shape, ...], ...],
) -> tuple[tuple[_model.Shape, ...], ...]:
    group_by_shape: dict[_model.ShapeId, int] = {}
    parents = list(range(len(groups)))
    for index, group in enumerate(groups):
        for shape in group:
            group_by_shape[shape.id] = index

    for operation in operations:
        _merge_groups(parents, group_by_shape, operation.id, operation.input)
        _merge_groups(parents, group_by_shape, operation.id, operation.output)

    merged: dict[int, list[_model.Shape]] = {}
    for index, group in enumerate(groups):
        merged.setdefault(_find_group(parents, index), []).extend(group)
    return tuple(tuple(group) for group in merged.values())


def _merge_groups(
    parents: list[int],
    group_by_shape: Mapping[_model.ShapeId, int],
    left_shape: _model.ShapeId,
    right_shape: _model.ShapeId,
) -> None:
    left = group_by_shape.get(left_shape)
    right = group_by_shape.get(right_shape)
    if left is None or right is None:
        return
    left_root = _find_group(parents, left)
    right_root = _find_group(parents, right)
    if left_root != right_root:
        parents[max(left_root, right_root)] = min(left_root, right_root)


def _find_group(parents: list[int], group: int) -> int:
    root = group
    while parents[root] != root:
        root = parents[root]
    while parents[group] != group:
        next_group = parents[group]
        parents[group] = root
        group = next_group
    return root


def _schema_partitions(
    plan: SchemaPlan,
    size: int,
) -> tuple[tuple[_model.Shape, ...], ...]:
    groups = plan.partition_groups
    partitions: list[tuple[_model.Shape, ...]] = []
    current: list[_model.Shape] = []
    for group in groups:
        if current and len(current) + len(group) > size:
            partitions.append(tuple(current))
            current.clear()
        current.extend(group)
    if current:
        partitions.append(tuple(current))
    partition_count = len(partitions)
    if partition_count < 2:
        return tuple(partitions)

    weights = tuple(_schema_group_weight(plan, group) for group in groups)
    layout = _source_balanced_layout(weights, partition_count)
    layout = _improve_operation_affinity_layout(
        tuple(map(len, groups)),
        weights,
        plan.operations_by_group,
        layout,
        size,
    )
    return tuple(
        tuple(shape for group_index in partition for shape in groups[group_index])
        for partition in layout
    )


def _source_balanced_layout(
    weights: tuple[int, ...],
    partition_count: int,
) -> list[list[int]]:
    partitions: list[list[int]] = []
    start = 0
    remaining_weight = sum(weights)
    for remaining_parts in range(partition_count, 1, -1):
        target = remaining_weight / remaining_parts
        end = start
        weight = 0
        last_end = len(weights) - remaining_parts + 1
        while end < last_end:
            next_weight = weight + weights[end]
            if weight and abs(target - weight) <= abs(target - next_weight):
                break
            weight = next_weight
            end += 1
        partitions.append(list(range(start, end)))
        start = end
        remaining_weight -= weight
    partitions.append(list(range(start, len(weights))))
    return partitions


def _operation_closures(
    shapes: tuple[_model.Shape, ...],
    operations: tuple[_model.OperationShape, ...],
) -> dict[_model.ShapeId, frozenset[_model.ShapeId]]:
    by_id = {shape.id: shape for shape in shapes}
    closures: dict[_model.ShapeId, frozenset[_model.ShapeId]] = {}
    for operation in operations:
        visited: set[_model.ShapeId] = set()
        pending = [operation.id]
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            current_shape = operation if current == operation.id else by_id.get(current)
            if current_shape is None:
                continue
            pending.extend(
                target
                for target in reversed(_schema_references(current_shape))
                if target in by_id and target not in visited
            )
        closures[operation.id] = frozenset(visited)
    return closures


def _operations_by_group(
    groups: tuple[tuple[_model.Shape, ...], ...],
    operation_closures: Mapping[_model.ShapeId, Collection[_model.ShapeId]],
) -> tuple[frozenset[_model.ShapeId], ...]:
    group_by_shape = {
        shape.id: index for index, group in enumerate(groups) for shape in group
    }
    operations_by_group: list[set[_model.ShapeId]] = [set() for _ in groups]
    for operation, closure in operation_closures.items():
        for shape_id in closure:
            if (group := group_by_shape.get(shape_id)) is not None:
                operations_by_group[group].add(operation)
    return tuple(frozenset(operations) for operations in operations_by_group)


def _improve_operation_affinity_layout(
    group_shape_counts: tuple[int, ...],
    group_weights: tuple[int, ...],
    group_operations: tuple[Collection[_model.ShapeId], ...],
    initial_layout: list[list[int]],
    target_size: int,
) -> list[list[int]]:
    assigned = [list(partition) for partition in initial_layout]
    partition_count = len(assigned)
    shape_counts = [0] * partition_count
    source_weights = [0] * partition_count
    operation_counts: list[dict[_model.ShapeId, int]] = []
    operation_locations: dict[_model.ShapeId, set[int]] = {}
    for partition, group_indexes in enumerate(assigned):
        counts: dict[_model.ShapeId, int] = {}
        for group_index in group_indexes:
            shape_counts[partition] += group_shape_counts[group_index]
            source_weights[partition] += group_weights[group_index]
            for operation in sorted(group_operations[group_index]):
                counts[operation] = counts.get(operation, 0) + 1
        operation_counts.append(counts)
        for operation in counts:
            operation_locations.setdefault(operation, set()).add(partition)

    ideal_source_weight = sum(group_weights) / partition_count
    ideal_shape_count = sum(group_shape_counts) / partition_count
    source_ceilings = [
        max(
            ceil(ideal_source_weight * (1 + _PARTITION_BALANCE_TOLERANCE)),
            source_weight,
        )
        for source_weight in source_weights
    ]
    source_floors = [
        min(
            int(ideal_source_weight * (1 - _PARTITION_BALANCE_TOLERANCE)),
            source_weight,
        )
        for source_weight in source_weights
    ]
    shape_ceilings = [
        max(
            shape_count,
            ceil(
                max(target_size, ideal_shape_count) * (1 + _PARTITION_BALANCE_TOLERANCE)
            ),
        )
        for shape_count in shape_counts
    ]
    common_threshold = max(
        _MIN_COMMON_OPERATION_COUNT,
        ceil(sqrt(len(operation_locations))),
    )

    for _ in range(_AFFINITY_PASSES):
        changed = False
        for source in range(partition_count):
            for group_index in tuple(assigned[source]):
                if len(assigned[source]) == 1:
                    continue
                operations = group_operations[group_index]
                if not 2 <= len(operations) <= common_threshold:
                    continue
                candidates = sorted(
                    {
                        partition
                        for operation in sorted(operations)
                        for partition in operation_locations[operation]
                        if partition != source
                    }
                )
                best: tuple[int, float, int] | None = None
                for target in candidates:
                    new_source_weight = (
                        source_weights[source] - group_weights[group_index]
                    )
                    new_target_weight = (
                        source_weights[target] + group_weights[group_index]
                    )
                    new_target_shapes = (
                        shape_counts[target] + group_shape_counts[group_index]
                    )
                    if (
                        new_source_weight < source_floors[source]
                        or new_target_weight > source_ceilings[target]
                        or new_target_shapes > shape_ceilings[target]
                    ):
                        continue
                    delta = _operation_touch_delta(
                        operations,
                        operation_counts[source],
                        operation_counts[target],
                    )
                    if delta >= 0:
                        continue
                    balance = abs(new_source_weight - ideal_source_weight) + abs(
                        new_target_weight - ideal_source_weight
                    )
                    candidate = (delta, balance, target)
                    if best is None or candidate < best:
                        best = candidate
                if best is None:
                    continue

                target = best[2]
                assigned[source].remove(group_index)
                assigned[target].append(group_index)
                shape_counts[source] -= group_shape_counts[group_index]
                shape_counts[target] += group_shape_counts[group_index]
                source_weights[source] -= group_weights[group_index]
                source_weights[target] += group_weights[group_index]
                _update_operation_counts(
                    source,
                    operations,
                    operation_counts,
                    operation_locations,
                    -1,
                )
                _update_operation_counts(
                    target,
                    operations,
                    operation_counts,
                    operation_locations,
                    1,
                )
                changed = True
        if not changed:
            break

    return [sorted(partition) for partition in assigned]


def _operation_touch_delta(
    operations: Collection[_model.ShapeId],
    source_counts: Mapping[_model.ShapeId, int],
    target_counts: Mapping[_model.ShapeId, int],
) -> int:
    delta = 0
    for operation in sorted(operations):
        if target_counts.get(operation, 0) == 0:
            delta += 1
        if source_counts.get(operation, 0) == 1:
            delta -= 1
    return delta


def _update_operation_counts(
    partition: int,
    operations: Collection[_model.ShapeId],
    operation_counts: list[dict[_model.ShapeId, int]],
    operation_locations: Mapping[_model.ShapeId, set[int]],
    adjustment: int,
) -> None:
    counts = operation_counts[partition]
    for operation in sorted(operations):
        current = counts.get(operation, 0)
        updated = current + adjustment
        if updated == 0:
            counts.pop(operation)
        else:
            counts[operation] = updated
        locations = operation_locations[operation]
        if current == 0 and updated == 1:
            locations.add(partition)
        elif current == 1 and updated == 0:
            locations.remove(partition)


def _schema_group_weight(plan: SchemaPlan, group: tuple[_model.Shape, ...]) -> int:
    declarations = sum(
        len(plan.strings[value]) + len(value) + 4
        for value in _schema_strings(plan, group)
    )
    return declarations + sum(plan.shape_weights[shape.id] for shape in group)


def _schema_shape_weight(
    shape: _model.Shape,
    filtered: Mapping[_model.ShapeId, _FilteredTraits],
    strings: Mapping[str, str],
    names: Mapping[_model.ShapeId, str],
    symbols: _symbols.SymbolProvider,
) -> int:
    def reference(target: _model.ShapeId) -> int:
        if target in _PRELUDE_INTS:
            return 4
        return len(names[target] if target in names else symbols.schema_name(target))

    weight = (
        60
        + len(shape.id.namespace)
        + 2 * len(shape.id.name)
        + _traits_weight(filtered[shape.id], strings)
    )
    for member in shape.members.values():
        weight += (
            40
            + 2 * len(member.name)
            + reference(member.target)
            + _traits_weight(filtered[member.id], strings)
        )
    if isinstance(shape, _model.OperationShape):
        weight += reference(shape.input) + reference(shape.output)
        weight += sum(reference(error) for error in shape.errors)
    return weight


def _traits_weight(traits: _FilteredTraits, strings: Mapping[str, str]) -> int:
    weight = 2
    for trait_id, value in traits.items():
        weight += len(strings[str(trait_id)]) + 4
        if value is _Valueless.VALUELESS:
            continue
        if isinstance(value, str):
            weight += len(strings[value])
        elif isinstance(value, Mapping):
            weight += _OBJECT_TRAIT_VALUE_WEIGHT
        elif isinstance(value, tuple):
            weight += _ARRAY_TRAIT_VALUE_WEIGHT
        else:
            weight += len(_java_scalar_text(value))
    return weight


def _java_scalar_text(value: bool | int | float | None) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    return repr(value)


def _intern_traits(strings: _StringStore, traits: _FilteredTraits) -> None:
    for trait_id, value in traits.items():
        strings.intern(str(trait_id))
        if isinstance(value, str):
            strings.intern(value)


def _schema_strings(
    plan: SchemaPlan, shapes: Collection[_model.Shape]
) -> frozenset[str]:
    values: set[str] = set()
    for shape in shapes:
        values.update((shape.id.namespace, shape.id.name))
        _collect_trait_strings(values, plan.traits[shape.id])
        for member in shape.members.values():
            values.add(member.name)
            _collect_trait_strings(values, plan.traits[member.id])
    return frozenset(values)


def _collect_trait_strings(values: set[str], traits: _TraitPlan) -> None:
    if isinstance(traits, int):
        return
    for trait_id, value in traits.items():
        values.add(str(trait_id))
        if isinstance(value, str):
            values.add(value)


class _StringStore:
    __slots__ = ("_allocated", "values")

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self._allocated: set[str] = set()

    def intern(self, value: str, *, preferred: str | None = None) -> str:
        existing = self.values.get(value)
        if existing is not None:
            return existing
        if preferred is None:
            name = self._allocate_variable(value)
        else:
            name = self._assign_preferred_key(preferred)
        self.values[value] = name
        return name

    def _assign_preferred_key(self, prefix: str) -> str:
        suffix = 0
        candidate = f"{prefix}{suffix}"
        while candidate in self._allocated:
            suffix += 1
            candidate = f"{prefix}{suffix}"
        self._allocated.add(candidate)
        return candidate

    def _allocate_variable(self, literal: str) -> str:
        sections = [section for section in re.split(r"[-_\s]", literal) if section]
        name = "_"
        deconfliction: deque[str] = deque()
        if len(sections) > 1:
            name += "".join(
                section[0] for section in sections if _is_letter(section[0])
            )
        else:
            for char in literal:
                if ("A" <= char <= "Z") or (set(name) == {"_"} and _is_letter(char)):
                    name += char
                elif _is_letter(char):
                    deconfliction.append(char)
        if len(name) == 1:
            name += "v"
        while name in self._allocated:
            name += deconfliction.popleft() if deconfliction else "_"
        self._allocated.add(name)
        return name


def _is_letter(char: str) -> bool:
    return "a" <= char <= "z" or "A" <= char <= "Z"
