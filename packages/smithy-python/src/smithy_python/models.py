# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of lazy runtime models and their static typing surface."""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import replace
from json import dumps
from textwrap import wrap
from typing import TYPE_CHECKING, Final

from . import _docs
from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import model as _model
from . import symbols as _symbols

if TYPE_CHECKING:
    from .generation import (
        GenerationContext,
        ModelArtifactSettings,
        ModelPlan,
        OperationModel,
    )
    from .writer import PythonWriter

__all__ = ["ModelGenerator"]


class ModelGenerator:
    """Emit lazy runtime models and the complete static model stub."""

    def generate(self, context: GenerationContext[ModelArtifactSettings]) -> None:
        """Register ``models.py`` and ``models.pyi`` with the file manifest."""
        _validate_member_names(context)
        import_name = context.settings.import_name
        directory = import_name.replace(".", "/")
        context.dependencies.add(_dependencies.SMITHY_CORE)
        _write_runtime(
            context.files.python_module(
                f"src/{directory}/models.py",
                f"{import_name}.models",
            ),
            context,
        )
        facade = _StubEmitter(
            context.files.python_module(
                f"src/{directory}/models.pyi",
                f"{import_name}.models",
            ),
            context,
        )
        shapes = context.plan.models.shapes
        size = context.settings.stub_partition_size
        if size is None or len(shapes) <= size:
            facade.write()
            return

        partitions = tuple(
            shapes[index : index + size] for index in range(0, len(shapes), size)
        )
        width = len(str(len(partitions) - 1))
        facade.write_facade(partitions)
        for index, shapes in enumerate(partitions):
            module = f"models_{index:0{width}d}"
            _StubEmitter(
                context.files.python_module(
                    f"src/{directory}/_private/{module}.pyi",
                    f"{import_name}._private.{module}",
                ),
                context,
                partition=f"{import_name}._private.{module}",
            ).write_partition(shapes)


def _core_reference(name: str, module: str) -> _symbols.TypeReference:
    return _symbols.TypeReference(
        name, f"smithy_core.{module}", dependencies=(_dependencies.SMITHY_CORE,)
    )


_API_OPERATION: Final = _core_reference("APIOperation", "schemas")
_MODELED_ERROR: Final = _core_reference("ModeledError", "exceptions")
_SHAPE_SERIALIZER: Final = _core_reference("ShapeSerializer", "serializers")
_SHAPE_DESERIALIZER: Final = _core_reference("ShapeDeserializer", "deserializers")
_UNKNOWN_ENUM_MIXIN: Final = _core_reference("UnknownEnumMixin", "types")
_RESPONSE_METADATA: Final = _core_reference("ResponseMetadata", "response")
_STREAMING_BLOB: Final = _core_reference("StreamingBlob", "aio.interfaces")
# The writer aliases it, since the async StreamingBlob has the same name.
_SYNC_STREAMING_BLOB: Final = _core_reference("StreamingBlob", "interfaces")
_ERROR_RESPONSE_METADATA: Final = _core_reference("ErrorResponseMetadata", "response")
_DATACLASS: Final = _symbols.TypeReference("dataclass", "dataclasses")
_STR: Final = _symbols.TypeReference("str", "builtins")
_LIST: Final = _symbols.TypeReference("list", "builtins")
_DICT: Final = _symbols.TypeReference("dict", "builtins")
_JSON_STRING: Final = _core_reference("JsonString", "types")
_UNION: Final = _symbols.TypeReference("Union", "typing")
_SELF: Final = _symbols.TypeReference("Self", "typing")
_STR_ENUM: Final = _symbols.TypeReference("StrEnum", "enum")
_INT_ENUM: Final = _symbols.TypeReference("IntEnum", "enum")
_TYPED_DICT: Final = _symbols.TypeReference("TypedDict", "typing")
_REQUIRED: Final = _symbols.TypeReference("Required", "typing")
_SEQUENCE: Final = _symbols.TypeReference("Sequence", "collections.abc")
_MAPPING: Final = _symbols.TypeReference("Mapping", "collections.abc")

type _SourcePart = str | _symbols.TypeReference

_ERROR_MESSAGE_NAMES: Final = frozenset({"errormessage", "error_message", "message"})
_DOCSTRING_WIDTH: Final = 72
_PANDOC_ESCAPED: Final = frozenset("'\"*`<>[]$|~^\\")
_TAG: Final = re.compile(r"</?[A-Za-z][^>]*>")
_NOT_PARAGRAPH: Final = re.compile(
    r"[ \t]|[-+*](?:\s|$)|\(?(?:\d+|[A-Za-z]|#)[.)](?:\s|$)|#{1,6}(?:\s|$)|[>|:]"
    r"|```|~~~|\[[^\]]*\]:|<"
)
_MODEL_MEMBER_NAMES: Final = frozenset(
    {
        "bool",
        "bytes",
        "bytearray",
        "dict",
        "float",
        "int",
        "list",
        "str",
        "datetime",
        "serialize",
        "serialize_members",
        "deserialize",
        "__init__",
        "__post_init__",
        "_smithy_default",
        "__repr__",
        "__annotations__",
    }
)
_ERROR_MEMBER_NAMES: Final = frozenset(
    {"is_retry_safe", "retry_after", "is_throttling_error", "fault"}
)
# The runtime escapes client method parameter names on operation inputs, whose
# members are those methods' keyword parameters, so the generated stub has to as
# well. The symbol provider escapes them past sibling names, like the runtime.
_OPERATION_PARAMETER_NAMES: Final = _symbols._OPERATION_PARAMETER_NAMES  # pyright: ignore[reportPrivateUsage]
_RESPONSE_METADATA_DOC: Final = (
    "Metadata about the response that produced this output.\n\n"
    "Use this to recover the request identifiers a service's support team needs "
    "in order to investigate a call. Members of the metadata are individually "
    "optional."
)
_ERROR_RESPONSE_METADATA_DOC: Final = (
    "Metadata about the response that produced this error.\n\n"
    "Use this to read the error code or to recover the request identifiers a "
    "service's support team needs in order to investigate a call. Members of the "
    "metadata are individually optional."
)
_SERVICE_ERROR_DOC: Final = (
    "Base error for all errors in the service.\n\n"
    "Some exceptions do not extend from this class, including\n"
    "synthetic, implicit, and shared exception types."
)
_UNKNOWN_UNION_DOC: Final = (
    "Represents an unknown variant.\n\n"
    "If you receive this value, you will need to update your library to receive "
    "the parsed value.\n\n"
    "This value may not be deliberately sent."
)


def _write_runtime(
    writer: PythonWriter, context: GenerationContext[ModelArtifactSettings]
) -> None:
    plan = context.plan.models
    writer.line("from ._private import schemas as _schemas")
    writer.line("from smithy_core._dynamic_models import ModelRegistry")
    writer.line("from smithy_core.exceptions import ModeledError")
    writer.line()
    writer.line()
    writer.line("class ServiceError(ModeledError):")
    with writer.indent():
        _write_docstring(writer, _SERVICE_ERROR_DOC)
    writer.line()
    writer.line()
    writer.line("_registry = ModelRegistry(")
    with writer.indent():
        writer.line("_schemas,")
        _write_dictionary(writer, "renames", plan.renames)
        _write_dictionary(writer, "index", plan.registry_index)
        if plan.target_names:
            _write_dictionary(writer, "target_names", plan.target_names)
        _write_string_set(writer, "shape_names", plan.shape_names, suffix=",")
        writer.line('service_error="ServiceError",')
    writer.line(")")
    writer.line("del _schemas, ModelRegistry, ModeledError")
    writer.line()
    # The annotation keeps strict type checkers able to read the lazy exports.
    writer.line(
        "_operation_data: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {}"
    )
    writer.line("_operation_names = (")
    with writer.indent():
        for operation in _sorted_operations(plan):
            writer.line(_quote(operation.name), ",")
    writer.line(")")
    writer.line()
    # Pyright infers no element type for a tuple literal of over 256 items.
    writer.line("_model_names: tuple[str, ...] = (")
    with writer.indent():
        for name in _model_exports(plan):
            writer.line(_quote(name), ",")
    writer.line(")")
    writer.line()
    # The names are built on first access, which a type checker can't see.
    writer.line(
        "__all__ = [*_model_names, *_operation_names]"
        "  # pyright: ignore[reportUnsupportedDunderAll]"
    )
    writer.line()
    writer.line()
    writer.line("def __getattr__(name: str):")
    with writer.indent():
        writer.line("if (data := _operation_data.get(name)) is not None:")
        with writer.indent():
            writer.line(
                "return globals().setdefault(name, _registry.build_operation(*data))"
            )
        writer.line("value = _registry.build(name)")
        writer.line("globals()[name] = value")
        writer.line("return value")
    writer.line()
    writer.line()
    writer.line("def __dir__():")
    with writer.indent():
        writer.line("return sorted({*globals(), *__all__})")
    writer.line()
    for operation in _operation_data_order(context):
        writer.line("_operation_data[", _quote(operation.name), "] = (")
        with writer.indent():
            writer.line(_quote(operation.name), ",")
            for ids in (operation.error_ids, operation.auth_scheme_ids):
                writer.line("(")
                with writer.indent():
                    for shape_id in ids:
                        writer.line(_quote(str(shape_id)), ",")
                writer.line("),")
        writer.line(")")
        writer.line()


def _operation_data_order(
    context: GenerationContext[ModelArtifactSettings],
) -> tuple[OperationModel, ...]:
    """Order operations with the ones that reach a recursive shape last."""
    model = context.model
    graph: dict[_model.ShapeId, list[_model.ShapeId]] = {}
    for shape in model.iter_shapes():
        if shape.type is not _model.ShapeType.MEMBER:
            graph[shape.id] = [member.target for member in shape.members.values()]
    cyclic = _cyclic_shapes(graph)
    ordered: list[OperationModel] = []
    trailing: list[OperationModel] = []
    for operation in _sorted_operations(context.plan.models):
        shape = model.expect_shape(operation.id, _model.OperationShape)
        pending = [shape.input, shape.output, *shape.errors]
        seen: set[_model.ShapeId] = set()
        reaches = False
        while pending and not reaches:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            reaches = current in cyclic
            pending.extend(graph.get(current, ()))
        (trailing if reaches else ordered).append(operation)
    return (*ordered, *trailing)


def _cyclic_shapes(
    graph: Mapping[_model.ShapeId, list[_model.ShapeId]],
) -> set[_model.ShapeId]:
    """Return shapes that can reach themselves, by iterative Tarjan SCC."""
    index: dict[_model.ShapeId, int] = {}
    low: dict[_model.ShapeId, int] = {}
    on_stack: set[_model.ShapeId] = set()
    stack: list[_model.ShapeId] = []
    cyclic: set[_model.ShapeId] = set()
    counter = 0
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(graph[root]))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            node, targets = work[-1]
            advanced = False
            for target in targets:
                if target not in graph:
                    continue
                if target == node:
                    cyclic.add(node)
                if target not in index:
                    index[target] = low[target] = counter
                    counter += 1
                    stack.append(target)
                    on_stack.add(target)
                    work.append((target, iter(graph[target])))
                    advanced = True
                    break
                if target in on_stack:
                    low[node] = min(low[node], index[target])
            if advanced:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component: list[_model.ShapeId] = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1:
                    cyclic.update(component)
    return cyclic


class _StubEmitter:
    def __init__(
        self,
        writer: PythonWriter,
        context: GenerationContext[ModelArtifactSettings],
        *,
        partition: str | None = None,
    ) -> None:
        self.writer = writer
        self.model = context.model
        self.plan = context.plan.models
        self.symbols = context.symbols
        self.module = f"{context.settings.import_name}.models"
        self.partition = partition
        self.local_names: frozenset[str] = frozenset()
        self.html = _docs.documentation_is_html(context.selection.service)
        self.serde_shape: str | _symbols.TypeReference = (
            _symbols.TypeReference("_SerdeShape", "..models")
            if partition is not None
            else "_SerdeShape"
        )
        writer.alias(
            _SYNC_STREAMING_BLOB.module or "",
            _SYNC_STREAMING_BLOB.name,
            "SyncStreamingBlob",
        )
        self.service_error: str | _symbols.TypeReference = (
            _symbols.TypeReference("ServiceError", "..models")
            if partition is not None
            else "ServiceError"
        )
        operations = tuple(context.model.iter_shapes(_model.OperationShape))
        self.inputs = {operation.input for operation in operations} | {
            shape.id for shape in self.plan.shapes if shape.has_trait("input")
        }
        self.outputs = {operation.output for operation in operations} | {
            shape.id for shape in self.plan.shapes if shape.has_trait("output")
        }

    def write(self) -> None:
        """Write the complete unpartitioned public stub."""
        self._write_preamble()
        self._write_shapes(self.plan.shapes)
        self._write_operations()

    def write_facade(self, partitions: tuple[tuple[_model.Shape, ...], ...]) -> None:
        """Write the public stub facade and re-export private declarations."""
        writer = self.writer
        width = len(str(len(partitions) - 1))
        for index, shapes in enumerate(partitions):
            writer.line(f"from ._private.models_{index:0{width}d} import (")
            with writer.indent():
                for shape in shapes:
                    for name in _stub_shape_names(self.plan, shape):
                        writer.line(name, " as ", name, ",")
            writer.line(")")
            writer.line()
        self._write_preamble()
        self._write_operations()

    def write_partition(self, shapes: tuple[_model.Shape, ...]) -> None:
        """Write declarations assigned to one private stub partition."""
        self.local_names = frozenset(
            name for shape in shapes for name in _stub_shape_names(self.plan, shape)
        )
        self._write_shapes(shapes)

    def _write_preamble(self) -> None:
        writer = self.writer
        _write_all(writer, self.plan)
        writer.line()
        writer.line("class _SerdeShape:")
        with writer.indent():
            writer.line(
                "def serialize(self, serializer: ",
                _SHAPE_SERIALIZER,
                ") -> None: ...",
            )
            writer.line(
                "def serialize_members(self, serializer: ",
                _SHAPE_SERIALIZER,
                ") -> None: ...",
            )
            writer.line("@classmethod")
            writer.line(
                "def deserialize(cls, deserializer: ",
                _SHAPE_DESERIALIZER,
                ") -> ",
                _SELF,
                ": ...",
            )
        writer.line()
        writer.line("class ServiceError(", _MODELED_ERROR, "):")
        with writer.indent():
            _write_docstring(writer, _SERVICE_ERROR_DOC)

    def _write_shapes(self, shapes: Collection[_model.Shape]) -> None:
        writer = self.writer
        for shape in shapes:
            writer.line()
            match shape.type:
                case _model.ShapeType.STRUCTURE:
                    self._write_structure(shape)
                    self._write_structure_dict(shape)
                case _model.ShapeType.UNION:
                    self._write_union(shape)
                    self._write_union_dict(shape)
                case _model.ShapeType.ENUM | _model.ShapeType.INT_ENUM:
                    self._write_enum(shape)
                case _:
                    pass

    # The dictionary a caller may pass in place of an input model. It exists only
    # in the stub. At runtime its name resolves to plain ``dict``.
    def _write_structure_dict(self, shape: _model.Shape) -> None:
        name = self.plan.input_dict_names.get(shape.id)
        if name is None:
            return
        model_name = self.plan.declaration_names.get(shape.id, "Unit")
        async_name = self.plan.async_input_dict_names.get(shape.id)
        if async_name is None:
            self._write_structure_dict_form(
                shape, name, f"Dictionary form of `{model_name}`.", _STREAMING_BLOB
            )
            return
        # A sync client can't send an async stream, so each client gets a form.
        self._write_structure_dict_form(
            shape,
            name,
            f"Dictionary form of `{model_name}` that either client accepts. Its "
            "streaming body is one a sync client can send. Use "
            f"`{async_name}` for an async stream.",
            _SYNC_STREAMING_BLOB,
        )
        self._write_structure_dict_form(
            shape,
            async_name,
            f"Dictionary form of `{model_name}` for the async client. Its "
            "streaming body may also be an async stream.",
            _STREAMING_BLOB,
        )

    def _write_structure_dict_form(
        self,
        shape: _model.Shape,
        name: str,
        summary: str,
        streaming_blob: _symbols.TypeReference,
    ) -> None:
        writer = self.writer
        writer.line()
        writer.line("class ", name, "(", _TYPED_DICT, ", total=False):")
        with writer.indent():
            _write_docstring(writer, summary)
            for member in shape.members.values():
                if _is_event_stream_member(self.model, member) or (
                    shape.has_trait("error")
                    and member.name.lower() in _ERROR_MESSAGE_NAMES
                ):
                    continue
                target = self.model.get_shape(member.target)
                parts: tuple[_SourcePart, ...] = (
                    (streaming_blob,)
                    if _is_data_stream(target)
                    else self._dict_type(member.target)
                )
                if self._must_be_set(shape, member):
                    parts = (_REQUIRED, "[", *parts, "]")
                elif not _is_data_stream(target):
                    parts = (*parts, " | None")
                writer.line(self.symbols.member_name(member.id), ": ", *parts)
                if docs := _member_documentation(
                    self.model, member, shape.id in self.inputs, self.html
                ):
                    _write_docstring(writer, docs)

    # A union's dictionary form sets exactly one variant, so a type checker
    # rejects a dictionary that sets none or more than one.
    def _write_union_dict(self, shape: _model.Shape) -> None:
        name = self.plan.input_dict_names.get(shape.id)
        if name is None:
            return
        writer = self.writer
        variants: list[_symbols.TypeReference] = []
        for member in shape.members.values():
            variant = self.plan.input_dict_names[member.id]
            variants.append(self._public_reference(variant))
            writer.line()
            writer.line("class ", variant, "(", _TYPED_DICT, "):")
            with writer.indent():
                writer.line(
                    self.symbols.member_name(member.id),
                    ": ",
                    *self._dict_type(member.target),
                )
                if docs := _documentation(member, self.html, self.model):
                    _write_docstring(writer, docs)
        writer.line()
        writer.line(name, " = ", _UNION, "[", *_join_types(variants), "]")
        _write_docstring(
            writer,
            f"Dictionary form of `{self.plan.declaration_names[shape.id]}`, "
            "setting exactly one variant.",
        )

    def _dict_type(self, target_id: _model.ShapeId) -> tuple[_SourcePart, ...]:
        target = self.model.get_shape(target_id)
        if isinstance(target, _model.ListShape | _model.MapShape):
            element = (
                target.member if isinstance(target, _model.ListShape) else target.value
            )
            parts = self._dict_type(element.target)
            if target.has_trait("sparse"):
                parts = (*parts, " | None")
            if isinstance(target, _model.ListShape):
                return (_SEQUENCE, "[", *parts, "]")
            return (_MAPPING, "[str, ", *parts, "]")
        if (name := self.plan.input_dict_names.get(target.id)) is not None:
            return (
                self._type_reference(target.id),
                " | ",
                self._public_reference(name),
            )
        return self._value_type(target.id)

    def _must_be_set(self, shape: _model.Shape, member: _model.MemberShape) -> bool:
        # Keyword inputs enforce @required, unlike input models. A defaulted or
        # @clientOptional member and an input's idempotency token may be omitted.
        # CAUTION: smithy_core._dynamic_models.ModelRegistry enforces the same rule.
        if (
            _is_data_stream(self.model.get_target(member))
            or not member.has_trait("required")
            or member.has_trait("default")
            or member.has_trait("clientOptional")
        ):
            return False
        return not (member.has_trait("idempotencyToken") and shape.id in self.inputs)

    def _write_operations(self) -> None:
        if self.plan.operations:
            self.writer.line()
        for operation in _sorted_operations(self.plan):
            self.writer.line(
                operation.name,
                ": ",
                _symbols.TypeReference(
                    _API_OPERATION.name,
                    _API_OPERATION.module,
                    arguments=(
                        self._public_reference(operation.input_name),
                        self._public_reference(operation.output_name),
                    ),
                    dependencies=_API_OPERATION.dependencies,
                ),
            )

    def _write_structure(self, shape: _model.Shape) -> None:
        writer = self.writer
        name = self.plan.declaration_names[shape.id]
        error = shape.has_trait("error")
        writer.line("@", _DATACLASS, "(kw_only=True)")
        bases: tuple[str | _symbols.TypeReference, ...] = (
            (self.service_error, ", ", self.serde_shape)
            if error
            else (self.serde_shape,)
        )
        writer.line(
            "class ",
            name,
            "(",
            *bases,
            "):",
        )
        with writer.indent():
            members = tuple(
                member
                for member in shape.members.values()
                if not _is_event_stream_member(self.model, member)
                and (not error or member.name.lower() not in _ERROR_MESSAGE_NAMES)
            )
            carries_metadata = error or shape.id in self.outputs
            _write_docstring(
                writer,
                _documentation(shape, self.html)
                or f"Dataclass for {shape.id.name} structure.",
            )
            if members or carries_metadata:
                writer.line()
            for member in members:
                parts = self._value_type(member.target)
                has_default = member.has_trait("default") or self.model.get_target(
                    member
                ).has_trait("default")
                data_stream = _is_data_stream(self.model.get_target(member))
                mandatory = (
                    not data_stream
                    and shape.id not in self.inputs
                    and member.has_trait("required")
                    and not member.has_trait("clientOptional")
                    and not has_default
                )
                nullable = not mandatory and not data_stream
                writer.line(
                    self.symbols.member_name(member.id),
                    ": ",
                    *parts,
                    " | None" if nullable else "",
                    "" if mandatory else " = ...",
                )
                if docs := _member_documentation(
                    self.model, member, shape.id in self.inputs, self.html
                ):
                    _write_docstring(writer, docs)
            if error:
                writer.line("response_metadata: ", _ERROR_RESPONSE_METADATA, " = ...")
                _write_docstring(
                    writer, _reflow(_ERROR_RESPONSE_METADATA_DOC, joined=self.html)
                )
            elif carries_metadata:
                writer.line("response_metadata: ", _RESPONSE_METADATA, " = ...")
                _write_docstring(
                    writer, _reflow(_RESPONSE_METADATA_DOC, joined=self.html)
                )

    def _write_union(self, shape: _model.Shape) -> None:
        writer = self.writer
        variants: list[_symbols.TypeReference] = []
        for member in shape.members.values():
            name = self.plan.union_variant_names[member.id]
            variants.append(self._public_reference(name))
            writer.line("@", _DATACLASS)
            writer.line("class ", name, "(", self.serde_shape, "):")
            with writer.indent():
                if docs := _documentation(member, self.html, self.model):
                    _write_docstring(writer, docs)
                    writer.line()
                writer.line("value: ", *self._value_type(member.target))
            writer.line()

        unknown = self.plan.union_unknown_names[shape.id]
        variants.append(self._public_reference(unknown))
        writer.line("@", _DATACLASS)
        writer.line("class ", unknown, "(", self.serde_shape, "):")
        with writer.indent():
            _write_docstring(writer, _reflow(_UNKNOWN_UNION_DOC, joined=self.html))
            writer.line()
            writer.line("tag: str")
        writer.line()

        name = self.plan.declaration_names[shape.id]
        writer.line(name, " = ", _UNION, "[", *_join_types(variants), "]")
        if docs := _documentation(shape, self.html):
            _write_docstring(writer, docs)
        writer.line()
        writer.line("class _", name, "Deserializer:")
        with writer.indent():
            writer.line(
                "def deserialize(self, deserializer: ",
                _SHAPE_DESERIALIZER,
                ") -> ",
                self._public_reference(name),
                ": ...",
            )

    def _write_enum(self, shape: _model.Shape) -> None:
        writer = self.writer
        name = self.plan.declaration_names[shape.id]
        base = _INT_ENUM if shape.type is _model.ShapeType.INT_ENUM else _STR_ENUM
        writer.line("class ", name, "(", _UNKNOWN_ENUM_MIXIN, ", ", base, "):")
        with writer.indent():
            docs = _documentation(shape, self.html)
            if docs:
                _write_docstring(writer, docs)
                if shape.members:
                    writer.line()
            for member in shape.members.values():
                value = member.get_trait("enumValue")
                writer.line(
                    self.symbols.member_name(member.id),
                    " = ",
                    _literal(member.name if value is None else value),
                )
                if docs := _documentation(member, self.html, self.model):
                    _write_docstring(writer, docs)
            if not docs and not shape.members:
                writer.line("pass")

    def _value_type(self, shape_id: _model.ShapeId) -> tuple[_SourcePart, ...]:
        target = self.model.get_shape(shape_id)
        if not _has_json_string(self.model, target):
            return (self._type_reference(shape_id),)
        if _is_json_string(target):
            return (_STR, " | ", _JSON_STRING)
        if isinstance(target, _model.ListShape):
            parts = self._value_type(target.member.target)
            if target.has_trait("sparse"):
                parts = (*parts, " | None")
            return (_LIST, "[", *parts, "]")
        if isinstance(target, _model.MapShape):
            parts = self._value_type(target.value.target)
            if target.has_trait("sparse"):
                parts = (*parts, " | None")
            key = self._value_type(target.key.target)
            return (_DICT, "[", *key, ", ", *parts, "]")
        return (self._type_reference(shape_id),)

    def _type_reference(self, shape_id: _model.ShapeId) -> _symbols.TypeReference:
        return self._partition_reference(self.symbols.type_reference(shape_id))

    def _public_reference(self, name: str) -> _symbols.TypeReference:
        return _symbols.TypeReference(name, self._module_of(name))

    def _module_of(self, name: str) -> str:
        if self.partition is None:
            return self.module
        return self.partition if name in self.local_names else "..models"

    def _partition_reference(
        self, reference: _symbols.TypeReference
    ) -> _symbols.TypeReference:
        arguments = tuple(map(self._partition_reference, reference.arguments))
        module = (
            self._module_of(reference.name)
            if self.partition is not None and reference.module == self.module
            else reference.module
        )
        if module == reference.module and arguments == reference.arguments:
            return reference
        return replace(reference, module=module, arguments=arguments)


def _sorted_operations(plan: ModelPlan) -> list[OperationModel]:
    return sorted(
        plan.operations, key=lambda item: (str(item.id).lower(), str(item.id))
    )


def _model_exports(plan: ModelPlan) -> tuple[str, ...]:
    exports = ("ServiceError", *plan.registry_index)
    return (*exports, "Unit") if plan.includes_unit else exports


def _stub_shape_names(plan: ModelPlan, shape: _model.Shape) -> tuple[str, ...]:
    declaration = plan.declaration_names[shape.id]
    dicts = plan.input_dict_names
    if shape.type is not _model.ShapeType.UNION:
        forms = (dicts[shape.id],) if shape.id in dicts else ()
        if shape.id in plan.async_input_dict_names:
            forms = (*forms, plan.async_input_dict_names[shape.id])
        return (declaration, *forms)
    return (
        *(plan.union_variant_names[member.id] for member in shape.members.values()),
        plan.union_unknown_names[shape.id],
        declaration,
        # Event stream clients pass the union's deserializer.
        f"_{declaration}Deserializer",
        *(
            (*(dicts[member.id] for member in shape.members.values()), dicts[shape.id])
            if shape.id in dicts
            else ()
        ),
    )


def _write_all(writer: PythonWriter, plan: ModelPlan) -> None:
    writer.line("__all__ = [")
    with writer.indent():
        for name in sorted((*_model_exports(plan), *(o.name for o in plan.operations))):
            writer.line(_quote(name), ",")
    writer.line("]")


def _write_dictionary(
    writer: PythonWriter, keyword: str, values: Mapping[str, str]
) -> None:
    if not values:
        writer.line(keyword, "={},")
        return
    writer.line(keyword, "={")
    with writer.indent():
        for key, value in values.items():
            writer.line(_quote(key), ": ", _quote(value), ",")
    writer.line("},")


def _write_string_set(
    writer: PythonWriter,
    name: str,
    values: Collection[str],
    *,
    suffix: str = "",
) -> None:
    if not values:
        writer.line(name, "=frozenset()", suffix)
        return
    writer.line(name, "=frozenset(")
    with writer.indent():
        writer.line("{")
        with writer.indent():
            for value in sorted(values):
                writer.line(_quote(value), ",")
        writer.line("}")
    writer.line(")", suffix)


def _write_docstring(
    writer: PythonWriter,
    value: str,
    *,
    rewrap: bool = True,
    escape_quotes: bool = False,
) -> None:
    lines = (
        [
            wrapped
            for line in value.split("\n")
            for wrapped in (
                wrap(
                    line,
                    width=_DOCSTRING_WIDTH,
                    break_long_words=False,
                    break_on_hyphens=False,
                )
                or [""]
            )
        ]
        if rewrap
        else value.split("\n")
    )
    escaped = [
        line.replace("\\", "\\\\").replace('"', '\\"')
        if escape_quotes
        else line.replace("\\", "\\\\").replace('"""', '\\"""')
        for line in lines
    ]
    if len(escaped) > 1:
        writer.line('"""')
        for line in escaped:
            writer.line(line)
        writer.line('"""')
        return
    text = escaped[0]
    writer.line('"""', text[:-1] + '\\"' if text.endswith('"') else text, '"""')


def _literal(value: object) -> str:
    return _quote(value) if isinstance(value, str) else repr(value)


def _quote(value: str) -> str:
    return dumps(value, ensure_ascii=False)


def _join_types(
    types: Collection[_symbols.TypeReference],
) -> tuple[str | _symbols.TypeReference, ...]:
    parts: list[str | _symbols.TypeReference] = []
    for reference in types:
        if parts:
            parts.append(" | ")
        parts.append(reference)
    return tuple(parts)


def _documentation(
    shape: _model.Shape, html: bool = False, model: _model.Model | None = None
) -> str | None:
    """A shape's documentation as Markdown.

    :param html: Whether the documentation is HTML, as AWS services' is.
    :param model: Given for a member, which takes its target's documentation
        when it has none of its own.
    """
    value = shape.get_trait("documentation")
    if not isinstance(value, str) and model is not None:
        if isinstance(shape, _model.MemberShape):
            value = model.get_target(shape).get_trait("documentation")
    if not isinstance(value, str):
        return None
    if _TAG.search(value) is None or not html:
        return _reflow(value, joined=html) or None
    return _docs.html_to_markdown(value) or None


def _reflow(text: str, *, joined: bool) -> str:
    """Wrap plain paragraphs as Pandoc does, leaving other blocks alone."""
    # HTML collapses blank lines, so its text is one paragraph.
    if joined:
        blocks = [" ".join(text.split())]
    else:
        blocks = re.split(r"\n[ \t]*\n", text.strip())
    return "\n\n".join(
        (
            block
            if any(_NOT_PARAGRAPH.match(line) for line in block.split("\n"))
            else _pandoc_wrap(block.split())
        )
        for block in blocks
    )


def _pandoc_wrap(words: list[str]) -> str:
    lines: list[str] = []
    length = 0
    for word in words:
        # Pandoc measures the backslashes it adds for Markdown, then drops them.
        weight = len(word) + sum(character in _PANDOC_ESCAPED for character in word)
        if lines and length + 1 + weight <= _DOCSTRING_WIDTH:
            lines[-1] += " " + word
            length += 1 + weight
        else:
            lines.append(word)
            length = weight
    return "\n".join(lines)


# Matches CodegenUtils.IDEMPOTENCY_TOKEN_DOCS in the Java generator, and botocore.
_AUTOPOPULATED_NOTE = "This field is autopopulated if not provided."


def _member_documentation(
    model: _model.Model,
    member: _model.MemberShape,
    in_input: bool,
    html: bool = False,
) -> str | None:
    """A member's docs, noting that the client fills an unset idempotency token."""
    docs = _documentation(member, html, model)
    if not (in_input and member.has_trait("idempotencyToken")):
        return docs
    return f"{docs}\n\n{_AUTOPOPULATED_NOTE}" if docs else _AUTOPOPULATED_NOTE


def _is_json_string(shape: _model.Shape) -> bool:
    media_type = shape.get_trait("mediaType")
    return (
        shape.type is _model.ShapeType.STRING
        and isinstance(media_type, str)
        and (
            media_type.lower() == "application/json"
            or media_type.lower().endswith("+json")
        )
    )


def _has_json_string(model: _model.Model, shape: _model.Shape) -> bool:
    if isinstance(shape, _model.ListShape | _model.MapShape):
        return any(
            _has_json_string(model, model.get_target(member))
            for member in shape.members.values()
        )
    return _is_json_string(shape)


def _is_event_stream_member(model: _model.Model, member: _model.MemberShape) -> bool:
    target = model.get_target(member)
    return target.type is _model.ShapeType.UNION and target.has_trait("streaming")


def _is_data_stream(target: _model.Shape) -> bool:
    return target.type is _model.ShapeType.BLOB and target.has_trait("streaming")


def _validate_member_names(context: GenerationContext[ModelArtifactSettings]) -> None:
    reserved = _model_reserved_member_names(context.model)
    for shape in context.plan.models.shapes:
        names: set[str] = set()
        shape_reserved = reserved(shape)
        for member in shape.members.values():
            if _is_event_stream_member(context.model, member):
                continue
            name = context.symbols.member_name(member.id)
            if name in shape_reserved:
                raise _exceptions.CodegenError(
                    f"Symbol provider did not reserve model member name {name!r} "
                    f"for {member.id}"
                )
            if name in names:
                raise _exceptions.CodegenError(
                    f"Generated model member name collision {name!r} in {shape.id}"
                )
            names.add(name)


def _model_reserved_member_names(
    model: _model.Model,
) -> Callable[[_model.Shape], Collection[str]]:
    operations = tuple(model.iter_shapes(_model.OperationShape))
    inputs = {operation.input for operation in operations} | {
        shape.id for shape in model.iter_shapes() if shape.has_trait("input")
    }
    outputs = {operation.output for operation in operations} | {
        shape.id for shape in model.iter_shapes() if shape.has_trait("output")
    }

    def reserved(shape: _model.Shape) -> Collection[str]:
        names = set(_MODEL_MEMBER_NAMES)
        if shape.has_trait("error"):
            names.update(_ERROR_MEMBER_NAMES)
        if shape.has_trait("error") or shape.id in outputs:
            names.add("response_metadata")
        if shape.id in inputs:
            names.update(_OPERATION_PARAMETER_NAMES)
        return names

    return reserved
