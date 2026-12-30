# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of `tests/smoke/test_smoke.py` from `smithy.test#smokeTests`.

Each case becomes a test that takes a `smoke_client` fixture, which the test
harness provides. The fixture is called with the case's config fields and returns
an async client, so the harness decides how clients are built and closed.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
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

type _Part = str | TypeReference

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
    """Register `tests/smoke/test_smoke.py` when operations have smoke tests.

    Args:
        client: The async client class.

    Raises:
        CodegenError: If a case is malformed or sets an input member the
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
    context.files.python_module("tests/smoke/__init__.py", "tests.smoke")
    writer = context.files.python_module(
        "tests/smoke/test_smoke.py", "tests.smoke.test_smoke"
    )
    writer.first_party(plan.settings.import_name)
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
_DOCUMENT: Final = TypeReference(
    "Document", "smithy_core.documents", dependencies=(_dependencies.SMITHY_CORE,)
)
_DATETIME: Final = TypeReference("datetime", "datetime")
_TIMEZONE: Final = TypeReference("timezone", "datetime")
_DECIMAL: Final = TypeReference("Decimal", "decimal")
_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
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
    arguments = _arguments(plan, operation, params)
    expect = _object(case.get("expect"), "expect")
    writer.line()
    writer.line()
    if skips:
        reason = _endpoints.literal("; ".join(dict.fromkeys(skips)))
        writer.line("@", _PYTEST_MARK, ".skip(reason=", reason, ")")
    writer.line(f"async def test_{_name(case_id)}(smoke_client: SmokeClient) -> None:")
    config = ", ".join(
        f"{name}={_endpoint_tests.literal(value)}" for name, value in fields.items()
    )
    call = ["await client.", operation.method_name, "(", *arguments, ")"]
    with writer.indent():
        writer.line(f"client = await smoke_client({config})")
        if "failure" in expect and (error := _modeled_error(plan, expect)) is not None:
            writer.line("with ", _PYTEST_RAISES, "(", error, "):")
            with writer.indent():
                writer.line(*call)
        elif "failure" in expect:
            writer.line(
                "# A client-side error, such as missing credentials, doesn't count."
            )
            writer.line("with ", _PYTEST_RAISES, "(", _CALL_ERROR, ") as error:")
            with writer.indent():
                writer.line(*call)
            writer.line(
                "assert error.value.response_metadata.http_status_code is not None"
            )
        else:
            writer.line(*call)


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
    plan: ClientPlan, operation: OperationPlan, params: Mapping[str, _model.Node]
) -> list[_Part]:
    shape = plan.model.get_shape(operation.operation.input)
    arguments: list[list[_Part]] = []
    for name, value in params.items():
        member = shape.members.get(name)
        if member is None:
            raise _exceptions.CodegenError(
                f"Smoke test input for {shape.id} sets {name}, which it doesn't have"
            )
        arguments.append(
            [
                f"{plan.symbols.member_name(member.id)}=",
                *_member_value(plan, member, value),
            ]
        )
    return _join(arguments)


def _member_value(
    plan: ClientPlan, member: _model.MemberShape, value: _model.Node
) -> list[_Part]:
    """A member's value, written as the member's target shape requires."""
    target = plan.model.get_target(member)
    if target.type is _model.ShapeType.DOCUMENT:
        return [_DOCUMENT, "(", _endpoint_tests.literal(value), ")"]
    return _value(plan, target, member, value)


def _value(
    plan: ClientPlan,
    shape: _model.Shape,
    member: _model.MemberShape | None,
    value: _model.Node,
) -> list[_Part]:
    """A value as a model, with members by their generated names."""
    if value is None:
        return ["None"]
    if isinstance(shape, _model.ListShape) and isinstance(value, tuple):
        items = [_member_value(plan, shape.member, item) for item in value]
        return ["[", *_join(items), "]"]
    if isinstance(shape, _model.MapShape) and isinstance(value, Mapping):
        entries = [
            [f"{_endpoints.literal(key)}: ", *_member_value(plan, shape.value, item)]
            for key, item in value.items()
        ]
        return ["{", *_join(entries), "}"]
    if shape.type in (_model.ShapeType.STRUCTURE, _model.ShapeType.UNION) and (
        isinstance(value, Mapping)
    ):
        entries: list[list[_Part]] = []
        for name, item in value.items():
            target = shape.members.get(name)
            if target is None:
                raise _exceptions.CodegenError(
                    f"Smoke test input for {shape.id} sets {name}, which it "
                    "doesn't have"
                )
            entries.append(
                [
                    f"{plan.symbols.member_name(target.id)}=",
                    *_member_value(plan, target, item),
                ]
            )
        models = f"{plan.settings.import_name}.models"
        if shape.type is _model.ShapeType.UNION:
            ((_, *rest),) = entries
            name = plan.symbols.union_variant_name(shape.members[next(iter(value))].id)
            return [TypeReference(name, models), "(value=", *rest, ")"]
        return [
            TypeReference(plan.symbols.declaration_name(shape.id), models),
            "(",
            *_join(entries),
            ")",
        ]
    return _scalar(shape, member, value)


def _scalar(
    shape: _model.Shape, member: _model.MemberShape | None, value: _model.Node
) -> list[_Part]:
    kind = shape.type
    if kind is _model.ShapeType.BLOB and isinstance(value, str):
        return [repr(value.encode())]
    if kind is _model.ShapeType.TIMESTAMP:
        return _timestamp(shape, member, value)
    if kind is _model.ShapeType.BIG_DECIMAL and isinstance(value, int | float | str):
        return [_DECIMAL, "(", _endpoints.literal(str(value)), ")"]
    if kind in (_model.ShapeType.FLOAT, _model.ShapeType.DOUBLE):
        return _float(value)
    return [_endpoint_tests.literal(value)]


def _float(value: _model.Node) -> list[_Part]:
    if isinstance(value, int | float) and not isinstance(value, bool):
        return [f"float({value})"]
    special = {"NaN": "nan", "Infinity": "inf", "-Infinity": "-inf"}
    if isinstance(value, str) and value in special:
        return [f'float("{special[value]}")']
    raise _exceptions.CodegenError(f"Invalid smokeTests float value: {value!r}")


def _timestamp(
    shape: _model.Shape, member: _model.MemberShape | None, value: _model.Node
) -> list[_Part]:
    if isinstance(value, int | float) and not isinstance(value, bool):
        moment = _EPOCH + timedelta(milliseconds=int(value * 1000))
    elif isinstance(value, str):
        fmt = (member.get_trait("timestampFormat") if member else None) or (
            shape.get_trait("timestampFormat")
        )
        if fmt in (None, "date-time"):
            moment = datetime.fromisoformat(value)
        elif fmt == "http-date":
            moment = parsedate_to_datetime(value)
        else:
            raise _exceptions.CodegenError(
                f"Invalid smokeTests timestamp format {fmt!r} for {value!r}"
            )
        if moment.tzinfo is None:
            raise _exceptions.CodegenError(
                f"Invalid smokeTests timestamp without a time zone: {value!r}"
            )
        moment = moment.astimezone(UTC)
    else:
        raise _exceptions.CodegenError(f"Invalid smokeTests timestamp: {value!r}")
    fields = ", ".join(
        str(part)
        for part in (
            moment.year,
            moment.month,
            moment.day,
            moment.hour,
            moment.minute,
            moment.second,
            moment.microsecond,
        )
    )
    return [_DATETIME, f"({fields}, ", _TIMEZONE, ".utc)"]


def _join(items: list[list[_Part]]) -> list[_Part]:
    joined: list[_Part] = []
    for index, item in enumerate(items):
        if index:
            joined.append(", ")
        joined.extend(item)
    return joined


def _object(node: _model.Node, what: str) -> Mapping[str, _model.Node]:
    if not isinstance(node, Mapping):
        raise _exceptions.CodegenError(f"Invalid smokeTests trait: {what}")
    return node
