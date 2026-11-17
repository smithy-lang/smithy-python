# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of lazy runtime models and their static typing surface."""

from __future__ import annotations

import sys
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

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType


if TYPE_CHECKING:
    from .generation import GenerationContext, ModelArtifactSettings, ModelPlan
    from .writer import PythonWriter

__all__ = ["ModelGenerator"]


class ModelGenerator:
    """Emit lazy runtime models and the complete static model stub."""

    def generate(self, context: GenerationContext[ModelArtifactSettings]) -> None:
        """Register ``models.py`` and ``models.pyi`` with the file manifest."""
        _validate_member_names(context)
        import_name = context.settings.import_name
        directory = import_name.replace(".", "/")
        _write_runtime(
            context.files.python_module(
                f"src/{directory}/models.py", f"{import_name}.models"
            ),
            context.plan.models,
        )
        facade = _StubEmitter(
            context.files.python_module(
                f"src/{directory}/models.pyi", f"{import_name}.models"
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
                external_bases=True,
            ).write_partition(shapes)


def _core_reference(name: str, module: str) -> _symbols.TypeReference:
    return _symbols.TypeReference(
        name, f"smithy_core.{module}", dependencies=(_dependencies.SMITHY_CORE,)
    )


_MODEL_REGISTRY: Final = _core_reference("ModelRegistry", "_dynamic_models")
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
_SELF: Final = _symbols.TypeReference("Self", "typing")
_STR_ENUM: Final = _symbols.TypeReference("StrEnum", "enum")
_INT_ENUM: Final = _symbols.TypeReference("IntEnum", "enum")
_SCHEMAS: Final = _symbols.TypeReference("schemas", "._private")
_TYPED_DICT: Final = _symbols.TypeReference("TypedDict", "typing")
_REQUIRED: Final = _symbols.TypeReference("Required", "typing")
_SEQUENCE: Final = _symbols.TypeReference("Sequence", "collections.abc")
_MAPPING: Final = _symbols.TypeReference("Mapping", "collections.abc")
_UNIT_ID: Final = _model.ShapeId("smithy.api", "Unit")

_SourcePart = TypeAliasType("_SourcePart", str | _symbols.TypeReference)

_ERROR_MESSAGE_NAMES: Final = frozenset({"errormessage", "error_message", "message"})
_DOCSTRING_WIDTH: Final = 72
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
    "Some exceptions do not extend from this class, including synthetic, implicit, "
    "and shared exception types."
)
_UNKNOWN_UNION_DOC: Final = (
    "Represents an unknown variant.\n\n"
    "If you receive this value, you will need to update your library to receive "
    "the parsed value.\n\n"
    "This value may not be deliberately sent."
)


def _write_runtime(writer: PythonWriter, plan: ModelPlan) -> None:
    exports = _model_exports(plan)
    writer.line("class ServiceError(", _MODELED_ERROR, "):")
    with writer.indent():
        _write_docstring(writer, _SERVICE_ERROR_DOC)
    writer.line()
    writer.line()
    _write_mapping(writer, "_MODEL_INDEX", plan.registry_index)
    writer.line()
    _write_mapping(writer, "_RENAMES", plan.renames)
    writer.line()
    _write_mapping(writer, "_TARGET_NAMES", plan.target_names)
    writer.line()
    if plan.operations:
        _write_operations(writer, plan)
        writer.line()
    additional = exports[len(plan.registry_index) + 1 :]
    if additional:
        writer.line(
            "_MODEL_NAMES = (*tuple(_MODEL_INDEX), ",
            ", ".join(map(_quote, additional)),
            ")",
        )
    else:
        writer.line("_MODEL_NAMES = tuple(_MODEL_INDEX)")
    writer.line(
        "__all__ = (",
        _quote(exports[0]),
        ", *_MODEL_NAMES",
        ", *_OPERATIONS" if plan.operations else "",
        ")  # pyright: ignore[reportUnsupportedDunderAll]",
    )
    writer.line()
    writer.line()
    writer.line("_registry = ", _MODEL_REGISTRY, "(")
    with writer.indent():
        writer.line(_SCHEMAS, ",")
        writer.line("renames=_RENAMES,")
        writer.line("index=_MODEL_INDEX,")
        writer.line("target_names=_TARGET_NAMES,")
        _write_string_set(writer, "shape_names", plan.shape_names, suffix=",")
        writer.line('service_error="ServiceError",')
    writer.line(")")
    writer.line("del ", _SCHEMAS, ", ", _MODEL_REGISTRY, ", ", _MODELED_ERROR)
    writer.line()
    writer.line()
    writer.line("def __getattr__(name: str):")
    with writer.indent():
        if plan.operations:
            writer.line("if (data := _OPERATIONS.get(name)) is not None:")
            with writer.indent():
                writer.line(
                    "return globals().setdefault(",
                    "name, _registry.build_operation(name, *data))",
                )
        writer.line("value = _registry.build(name)")
        writer.line("globals()[name] = value")
        writer.line("return value")
    writer.line()
    writer.line()
    writer.line("def __dir__() -> list[str]:")
    with writer.indent():
        writer.line("return sorted({*globals(), *__all__})")


def _write_operations(writer: PythonWriter, plan: ModelPlan) -> None:
    writer.line("_OPERATIONS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {")
    with writer.indent():
        for operation in plan.operations:
            writer.line(_quote(operation.name), ": (")
            with writer.indent():
                for ids in (operation.error_ids, operation.auth_scheme_ids):
                    values = ", ".join(_quote(str(shape_id)) for shape_id in ids)
                    writer.line("(", values, "," if len(ids) == 1 else "", "),")
            writer.line("),")
    writer.line("}")


class _StubEmitter:
    def __init__(
        self,
        writer: PythonWriter,
        context: GenerationContext[ModelArtifactSettings],
        *,
        external_bases: bool = False,
    ) -> None:
        self.writer = writer
        self.model = context.model
        self.plan = context.plan.models
        self.symbols = context.symbols
        self.module = f"{context.settings.import_name}.models"
        self.external_bases = external_bases
        self.html = _docs.documentation_is_html(context.selection.service)
        self.serde_shape = "_SerdeShape"
        self.service_error: str | _symbols.TypeReference = (
            _symbols.TypeReference("ServiceError", "..models")
            if external_bases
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
        self._write_unit()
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
                        if name.startswith("_"):
                            writer.line(
                                name, ",  # pyright: ignore[reportPrivateUsage]"
                            )
                        else:
                            writer.line(name, ",")
            writer.line(")")
            writer.line()
        # A stub re-exports only what __all__ names, so the dictionary forms and
        # union deserializers the clients read from the facade are added.
        exported = set(_model_exports(self.plan))
        self._write_preamble(
            tuple(
                name
                for shapes in partitions
                for shape in shapes
                for name in _stub_shape_names(self.plan, shape)
                if name not in exported
            )
        )
        self._write_unit()
        self._write_operations()

    def write_partition(self, shapes: tuple[_model.Shape, ...]) -> None:
        """Write declarations assigned to one private stub partition."""
        if any(
            shape.type in (_model.ShapeType.STRUCTURE, _model.ShapeType.UNION)
            for shape in shapes
        ):
            self.writer.line(
                "from ..models import _SerdeShape  # pyright: ignore[reportPrivateUsage]"
            )
            self.writer.line()
        self._write_shapes(shapes)

    def _write_preamble(self, reexports: tuple[str, ...] = ()) -> None:
        writer = self.writer
        writer.line("__all__ = [")
        with writer.indent():
            for name in sorted(
                (
                    *_model_exports(self.plan),
                    *(o.name for o in self.plan.operations),
                    *reexports,
                )
            ):
                writer.line(_quote(name), ",")
        writer.line("]")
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
                    member, shape.id in self.inputs, self.html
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
                if docs := _documentation(member, self.html):
                    _write_docstring(writer, docs)
        writer.line()
        writer.line(name, " = ", *_join_types(variants))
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
        return (self._type_reference(target.id),)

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

    def _write_unit(self) -> None:
        writer = self.writer
        if self.plan.includes_unit:
            writer.line()
            writer.line("@", _DATACLASS, "(kw_only=True)")
            writer.line("class Unit(", self.serde_shape, "):")
            with writer.indent():
                writer.line("pass")
        if (name := self.plan.input_dict_names.get(_UNIT_ID)) is not None:
            writer.line()
            writer.line("class ", name, "(", _TYPED_DICT, ", total=False):")
            with writer.indent():
                writer.line(_quote("Dictionary form of `Unit`."))

    def _write_operations(self) -> None:
        if self.plan.operations:
            self.writer.line()
        for operation in self.plan.operations:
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
                reference = self._type_reference(member.target)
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
                if not mandatory and not data_stream:
                    reference = replace(reference, nullable=True)
                writer.line(
                    self.symbols.member_name(member.id),
                    ": ",
                    reference,
                    "" if mandatory else " = ...",
                )
                if docs := _member_documentation(
                    member, shape.id in self.inputs, self.html
                ):
                    _write_docstring(writer, docs)
            if error:
                writer.line("response_metadata: ", _ERROR_RESPONSE_METADATA, " = ...")
                _write_docstring(writer, _ERROR_RESPONSE_METADATA_DOC)
            elif carries_metadata:
                writer.line("response_metadata: ", _RESPONSE_METADATA, " = ...")
                _write_docstring(writer, _RESPONSE_METADATA_DOC)

    def _write_union(self, shape: _model.Shape) -> None:
        writer = self.writer
        variants: list[_symbols.TypeReference] = []
        for member in shape.members.values():
            name = self.plan.union_variant_names[member.id]
            variants.append(self._public_reference(name))
            writer.line("@", _DATACLASS)
            writer.line("class ", name, "(", self.serde_shape, "):")
            with writer.indent():
                if docs := _documentation(member, self.html):
                    _write_docstring(writer, docs)
                    writer.line()
                writer.line("value: ", self._type_reference(member.target))
            writer.line()

        unknown = self.plan.union_unknown_names[shape.id]
        variants.append(self._public_reference(unknown))
        writer.line("@", _DATACLASS)
        writer.line("class ", unknown, "(", self.serde_shape, "):")
        with writer.indent():
            _write_docstring(writer, _UNKNOWN_UNION_DOC)
            writer.line()
            writer.line("tag: str")
        writer.line()

        name = self.plan.declaration_names[shape.id]
        writer.line(name, " = ", *_join_types(variants))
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
                if docs := _documentation(member, self.html):
                    _write_docstring(writer, docs)
            if not docs and not shape.members:
                writer.line("pass")

    def _type_reference(self, shape_id: _model.ShapeId) -> _symbols.TypeReference:
        return self._partition_reference(self.symbols.type_reference(shape_id))

    def _public_reference(self, name: str) -> _symbols.TypeReference:
        return _symbols.TypeReference(
            name, "..models" if self.external_bases else self.module
        )

    def _partition_reference(
        self, reference: _symbols.TypeReference
    ) -> _symbols.TypeReference:
        arguments = tuple(map(self._partition_reference, reference.arguments))
        module = (
            "..models"
            if self.external_bases and reference.module == self.module
            else reference.module
        )
        if module == reference.module and arguments == reference.arguments:
            return reference
        return replace(reference, module=module, arguments=arguments)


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


def _write_mapping(writer: PythonWriter, name: str, values: Mapping[str, str]) -> None:
    if not values:
        writer.line(name, ": dict[str, str] = {}")
        return
    writer.line(name, " = {")
    with writer.indent():
        for key, value in values.items():
            writer.line(_quote(key), ": ", _quote(value), ",")
    writer.line("}")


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


def _write_docstring(writer: PythonWriter, value: str) -> None:
    lines = [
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
    if len(lines) > 1:
        writer.line('"""')
        for line in lines:
            writer.line(line.replace("\\", "\\\\").replace('"""', '\\"""'))
        writer.line('"""')
        return
    writer.line(_quote(lines[0]))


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


def _documentation(shape: _model.Shape, html: bool = False) -> str | None:
    """A shape's documentation as Markdown.

    :param html: Whether the documentation is HTML, as AWS services' is.
    """
    value = shape.get_trait("documentation")
    if not isinstance(value, str):
        return None
    return (_docs.html_to_markdown(value) or None) if html else value


# Matches CodegenUtils.IDEMPOTENCY_TOKEN_DOCS in the Java generator, and botocore.
_AUTOPOPULATED_NOTE = "This field is autopopulated if not provided."


def _member_documentation(
    member: _model.MemberShape, in_input: bool, html: bool = False
) -> str | None:
    """A member's docs, noting that the client fills an unset idempotency token."""
    docs = _documentation(member, html)
    if not (in_input and member.has_trait("idempotencyToken")):
        return docs
    return f"{docs}\n\n{_AUTOPOPULATED_NOTE}" if docs else _AUTOPOPULATED_NOTE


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
