# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of ``tests/smoke/test_smoke.py`` from ``smithy.test#smokeTests``.

Each case becomes a test that takes a ``smoke_client`` fixture, which the test
harness provides. The fixture is called with the case's config fields and returns
an async client, so the harness decides how clients are built and closed.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Final

from . import _endpoint_tests, _endpoints
from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import model as _model
from .symbols import (
    TypeReference,
    _name,  # pyright: ignore[reportPrivateUsage]
)

if TYPE_CHECKING:
    from .clients import ClientPlan, OperationPlan
    from .generation import ClientSettings, GenerationContext
    from .writer import PythonWriter

type SmokeTestConfig = tuple[Mapping[str, _model.Node], tuple[str, ...]]
"""The config fields a case's vendor params set, and the reasons it can't run."""

type SmokeTestConfigFinder = Callable[
    [Mapping[str, _model.Node]], SmokeTestConfig | None
]
"""Finds the config a case's vendor params set, or None if nothing reads them."""


def write_smoke_tests(
    context: GenerationContext[ClientSettings],
    plan: ClientPlan,
    client: TypeReference,
    smoke_test_config: SmokeTestConfigFinder,
) -> None:
    """Register ``tests/smoke/test_smoke.py`` when operations have smoke tests.

    :param client: The async client class.
    :raises CodegenError: If a case is malformed or sets an input member the
        operation doesn't have.
    """
    operations = [
        (operation, cases)
        for operation in plan.operations
        if (cases := _cases(operation))
    ]
    if not operations:
        return
    context.dependencies.add(_dependencies.PYTEST_ASYNCIO)
    service = plan.selection.service
    assert service is not None  # noqa: S101 - ClientPlan requires a service
    writer = context.files.python_module(
        "tests/smoke/test_smoke.py", "tests.smoke.test_smoke"
    )
    writer.line(f"# Smoke tests from the smokeTests traits of {service.id}.")
    writer.line()
    writer.line(
        "type SmokeClient = ", _CALLABLE, "[..., ", _AWAITABLE, "[", client, "]]"
    )
    for operation, cases in operations:
        for case in cases:
            _write_test(writer, plan, operation, case, smoke_test_config)


_SMOKE_TESTS: Final = _model.ShapeId("smithy.test", "smokeTests")
_PYTEST_MARK: Final = TypeReference(
    "mark", "pytest", dependencies=(_dependencies.PYTEST,)
)
_PYTEST_RAISES: Final = TypeReference(
    "raises", "pytest", dependencies=(_dependencies.PYTEST,)
)
_CALL_ERROR: Final = TypeReference(
    "CallError", "smithy_core.exceptions", dependencies=(_dependencies.SMITHY_CORE,)
)
_AWAITABLE: Final = TypeReference("Awaitable", "collections.abc")
_CALLABLE: Final = TypeReference("Callable", "collections.abc")


def _cases(operation: OperationPlan) -> tuple[Mapping[str, _model.Node], ...]:
    trait = operation.operation.get_trait(_SMOKE_TESTS)
    if trait is None:
        return ()
    if not isinstance(trait, tuple):
        raise _exceptions.CodegenError("Invalid smokeTests trait: expected a list")
    return tuple(_object(case, "test case") for case in trait)


def _write_test(
    writer: PythonWriter,
    plan: ClientPlan,
    operation: OperationPlan,
    case: Mapping[str, _model.Node],
    smoke_test_config: SmokeTestConfigFinder,
) -> None:
    case_id = case.get("id")
    if not isinstance(case_id, str):
        raise _exceptions.CodegenError("Invalid smokeTests trait: id")
    fields, skips = _config(case, smoke_test_config)
    params = _object(case.get("params", {}), "params")
    skip_list = list(skips)
    arguments = _arguments(plan, operation, params, skip_list)
    expect = _object(case.get("expect"), "expect")
    writer.line()
    writer.line()
    if skip_list:
        reason = _endpoints.literal("; ".join(dict.fromkeys(skip_list)))
        writer.line("@", _PYTEST_MARK, ".skip(reason=", reason, ")")
    writer.line(f"async def test_{_name(case_id)}(smoke_client: SmokeClient) -> None:")
    config = ", ".join(
        f"{name}={_endpoint_tests.literal(value)}" for name, value in fields.items()
    )
    call = f"await client.{operation.method_name}({', '.join(arguments)})"
    with writer.indent():
        writer.line(f"client = await smoke_client({config})")
        if "failure" in expect and (error := _modeled_error(plan, expect)) is not None:
            writer.line("with ", _PYTEST_RAISES, "(", error, "):")
            with writer.indent():
                writer.line(call)
        elif "failure" in expect:
            writer.line(
                "# A client-side error, such as missing credentials, doesn't count."
            )
            writer.line("with ", _PYTEST_RAISES, "(", _CALL_ERROR, ") as error:")
            with writer.indent():
                writer.line(call)
            writer.line(
                "assert error.value.response_metadata.http_status_code is not None"
            )
        else:
            writer.line(call)


def _config(
    case: Mapping[str, _model.Node], smoke_test_config: SmokeTestConfigFinder
) -> SmokeTestConfig:
    if (config := smoke_test_config(case)) is not None:
        return config
    vendor_params = case.get("vendorParams")
    if isinstance(vendor_params, Mapping) and vendor_params:
        shape = case.get("vendorParamsShape", "")
        return {}, (f"No integration reads the vendor params {shape}",)
    return {}, ()


def _modeled_error(
    plan: ClientPlan, expect: Mapping[str, _model.Node]
) -> TypeReference | None:
    failure = _object(expect["failure"], "failure")
    error_id = failure.get("errorId")
    if error_id is None:
        return None
    if not isinstance(error_id, str):
        raise _exceptions.CodegenError("Invalid smokeTests trait: errorId")
    return plan.symbols.type_reference(_model.ShapeId.from_string(error_id))


def _arguments(
    plan: ClientPlan,
    operation: OperationPlan,
    params: Mapping[str, _model.Node],
    skips: list[str],
) -> list[str]:
    shape = plan.model.get_shape(operation.operation.input)
    arguments: list[str] = []
    for name, value in params.items():
        member = shape.members.get(name)
        if member is None:
            raise _exceptions.CodegenError(
                f"Smoke test input for {shape.id} sets {name}, which it doesn't have"
            )
        if plan.model.get_target(member).type in _UNWRITABLE:
            skips.append(
                f"Smoke tests can't set {plan.model.get_target(member).type} values"
            )
        arguments.append(
            f"{plan.symbols.member_name(member.id)}="
            f"{_value(plan, plan.model.get_target(member), value)}"
        )
    return arguments


# Member types whose values a test can't write as JSON literals.
_UNWRITABLE: Final = frozenset(
    {
        _model.ShapeType.BLOB,
        _model.ShapeType.TIMESTAMP,
        _model.ShapeType.BIG_DECIMAL,
        _model.ShapeType.DOCUMENT,
    }
)


def _value(plan: ClientPlan, shape: _model.Shape, value: _model.Node) -> str:
    """A value in its dictionary form, with members by their generated names."""
    if isinstance(shape, _model.ListShape) and isinstance(value, tuple):
        target = plan.model.get_target(shape.member)
        return "[" + ", ".join(_value(plan, target, item) for item in value) + "]"
    if isinstance(shape, _model.MapShape) and isinstance(value, Mapping):
        target = plan.model.get_target(shape.value)
        return (
            "{"
            + ", ".join(
                f"{_endpoints.literal(k)}: {_value(plan, target, v)}"
                for k, v in value.items()
            )
            + "}"
        )
    if shape.type in (_model.ShapeType.STRUCTURE, _model.ShapeType.UNION) and (
        isinstance(value, Mapping)
    ):
        entries: list[str] = []
        for name, item in value.items():
            member = shape.members.get(name)
            if member is None:
                raise _exceptions.CodegenError(
                    f"Smoke test input for {shape.id} sets {name}, which it "
                    "doesn't have"
                )
            entries.append(
                f"{_endpoints.literal(plan.symbols.member_name(member.id))}: "
                f"{_value(plan, plan.model.get_target(member), item)}"
            )
        return "{" + ", ".join(entries) + "}"
    return _endpoint_tests.literal(value)


def _object(node: _model.Node, what: str) -> Mapping[str, _model.Node]:
    if not isinstance(node, Mapping):
        raise _exceptions.CodegenError(f"Invalid smokeTests trait: {what}")
    return node
