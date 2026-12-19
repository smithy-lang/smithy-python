# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of a client's model conformance test and static type fixture.

``tests/test_model_conformance.py`` checks the lazily built models against their
schemas and the ``models.pyi`` stub. ``tests/_typecheck.py`` is only type-checked:
it constructs each structure and calls each operation in each form the stub
declares.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from . import dependencies as _dependencies
from . import model as _model
from .symbols import TypeReference

if TYPE_CHECKING:
    from ._client_features import ModePlan, ResolvedClient
    from .generation import ClientSettings, GenerationContext


def write_conformance_tests(
    context: GenerationContext[ClientSettings],
    client: ResolvedClient,
) -> None:
    """Register the package's test modules that check the generated models."""
    package = client.features.plan.settings.import_name
    context.files.python_module("tests/__init__.py", "tests")
    _write_conformance_test(context, package)
    _TypecheckWriter(context, client).write()


def _write_conformance_test(
    context: GenerationContext[ClientSettings], package: str
) -> None:
    writer = context.files.python_module(
        "tests/test_model_conformance.py", "tests.test_model_conformance"
    )
    writer.add_dependency(_dependencies.PYTEST)
    writer.first_party(package)
    writer.alias(package, "models", "_models")
    writer.alias(f"{package}._private", "schemas", "_schemas")
    models = TypeReference("models", package)
    schemas = TypeReference("schemas", f"{package}._private")
    verify = TypeReference(
        "verify_models", "smithy_test", dependencies=(_dependencies.SMITHY_TEST,)
    )
    writer.line()
    writer.line()
    writer.line("def test_model_conformance() -> None:")
    with writer.indent():
        writer.line(
            "pyi = ",
            TypeReference("Path", "pathlib"),
            "(",
            models,
            '.__file__).with_suffix(".pyi")',
        )
        writer.line(verify, "(")
        with writer.indent():
            writer.line(models, ",")
            writer.line(schemas, ",")
            writer.line("pyi_path=str(pyi) if pyi.exists() else None,")
        writer.line(")")


class _TypecheckWriter:
    def __init__(
        self,
        context: GenerationContext[ClientSettings],
        client: ResolvedClient,
    ) -> None:
        self.client = client
        self.plan = client.features.plan
        self.model = self.plan.model
        self.package = self.plan.settings.import_name
        self.models = f"{self.package}.models"
        self.inputs = frozenset(op.operation.input for op in self.plan.operations)
        self.writer = context.files.python_module(
            "tests/_typecheck.py", "tests._typecheck"
        )
        self.writer._links.type_only = True  # pyright: ignore[reportPrivateUsage]
        self.writer.first_party(self.package)

    def write(self) -> None:
        writer = self.writer
        writer.line()
        writer.line()
        writer.line(
            "# Static type fixture: pyright over this validates models.pyi and the"
        )
        writer.line(
            "# client method signatures. Not executed as a test; it only needs to"
        )
        writer.line("# type-check.")
        writer.line()
        writer.line("_: ", TypeReference("Any", "typing"), " = ...")
        writer.line()
        for shape in self.plan.models.shapes:
            if shape.type is _model.ShapeType.STRUCTURE and not shape.has_trait(_ERROR):
                self._write_struct_usage(shape)
        self._write_params_usage()
        self._write_operation_calls()

    def _write_struct_usage(self, shape: _model.Shape) -> None:
        arguments: list[str] = []
        if shape.id not in self.inputs:
            arguments = [
                f"{self.plan.symbols.member_name(member.id)}=_"
                for member in shape.members.values()
                if member.has_trait(_REQUIRED)
                and not member.has_trait(_CLIENT_OPTIONAL)
                and not member.has_trait(_DEFAULT)
                and not self._is_event_stream(member)
            ]
        self.writer.line(self._model_reference(shape), "(", ", ".join(arguments), ")")

    def _write_params_usage(self) -> None:
        names = self.plan.models.input_dict_names
        count = 0
        for shape in self.plan.models.shapes:
            name = names.get(shape.id)
            if name is None:
                continue
            if shape.type is _model.ShapeType.UNION:
                variant = next(iter(shape.members.values()))
                keys = f'"{self.plan.symbols.member_name(variant.id)}": _'
            else:
                keys = ", ".join(
                    f'"{key}": _' for key in self._required_parameters(shape)
                )
            self.writer.line(
                f"_params_{count}: ", TypeReference(name, self.models), f" = {{{keys}}}"
            )
            count += 1

    def _write_operation_calls(self) -> None:
        writer = self.writer
        writer.line()
        writer.line()
        writer.line("def _request[T](form: type[T]) -> T:")
        with writer.indent():
            writer.line("raise NotImplementedError")
        writer.line()
        writer.line()
        writer.line(
            "async def check_async_calls(client: ",
            TypeReference(self.client.aio.mode.client, f"{self.package}.aio.client"),
            ") -> None:",
        )
        with writer.indent():
            self._write_calls(self.client.aio)
        writer.line()
        writer.line()
        writer.line(
            "def check_sync_calls(client: ",
            TypeReference(self.client.sync.mode.client, f"{self.package}.client"),
            ") -> None:",
        )
        with writer.indent():
            self._write_calls(self.client.sync)

    def _write_calls(self, client: ModePlan) -> None:
        self.writer.line("pass")
        prefix = "await " if client.mode.is_async else ""
        for method in client.methods:
            operation = method.operation
            call = f"{prefix}client.{operation.method_name}"
            input_shape = self.model.get_shape(operation.operation.input)
            arguments = ", ".join(
                f"{name}=_" for name in self._required_parameters(input_shape)
            )
            input_model = TypeReference(operation.input_name, self.models)
            plain = TypeReference(method.plain_dict, self.models)
            self.writer.line(f"{call}({arguments})")
            self.writer.line(f"{call}(**_request(", plain, "))")
            self.writer.line(f"{call}(_request(", input_model, "))")
            self.writer.line(f"{call}(_request(", plain, "))")
            if method.input_dict != method.plain_dict:
                form = TypeReference(method.input_dict, self.models)
                self.writer.line(f"{call}(**_request(", form, "))")
                self.writer.line(f"{call}(_request(", form, "))")

    def _model_reference(self, shape: _model.Shape) -> TypeReference:
        name = (
            "Unit"
            if shape.id == _UNIT
            else self.plan.symbols.declaration_name(shape.id)
        )
        return TypeReference(name, self.models)

    def _required_parameters(self, shape: _model.Shape) -> list[str]:
        return [
            self.plan.symbols.member_name(member.id)
            for member in shape.members.values()
            if not self._is_event_stream(member) and self._must_be_set(shape, member)
        ]

    def _must_be_set(self, shape: _model.Shape, member: _model.MemberShape) -> bool:
        target = self.model.get_target(member)
        if (
            (target.type is _model.ShapeType.BLOB and target.has_trait(_STREAMING))
            or not member.has_trait(_REQUIRED)
            or member.has_trait(_DEFAULT)
            or target.has_trait(_DEFAULT)
            or member.has_trait(_CLIENT_OPTIONAL)
        ):
            return False
        return not (
            (
                member.has_trait(_IDEMPOTENCY_TOKEN)
                or target.has_trait(_IDEMPOTENCY_TOKEN)
            )
            and shape.id in self.inputs
        )

    def _is_event_stream(self, member: _model.MemberShape) -> bool:
        target = self.model.get_target(member)
        return target.type is _model.ShapeType.UNION and target.has_trait(_STREAMING)


_UNIT: Final = _model.ShapeId("smithy.api", "Unit")
_ERROR: Final = _model.ShapeId("smithy.api", "error")
_REQUIRED: Final = _model.ShapeId("smithy.api", "required")
_DEFAULT: Final = _model.ShapeId("smithy.api", "default")
_CLIENT_OPTIONAL: Final = _model.ShapeId("smithy.api", "clientOptional")
_STREAMING: Final = _model.ShapeId("smithy.api", "streaming")
_IDEMPOTENCY_TOKEN: Final = _model.ShapeId("smithy.api", "idempotencyToken")
