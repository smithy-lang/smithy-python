# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import pytest
import smithy_aws_core
import smithy_core
import smithy_http
import smithy_test
from smithy_python.aws import SMITHY_AWS_CORE
from smithy_python.dependencies import (
    HATCHLING,
    PYTEST,
    PYTEST_ASYNCIO,
    SMITHY_CORE,
    SMITHY_HTTP,
    SMITHY_TEST,
    Dependency,
    DependencyGroup,
    DependencySet,
)
from smithy_python.exceptions import CodegenError


def test_dependency_normalizes_extras() -> None:
    dependency = Dependency(
        package="example",
        specifier="~=1.0",
        group="runtime",
        extras=("xml", "auth", "xml"),
    )
    assert dependency.extras == ("auth", "xml")


@pytest.mark.parametrize(
    "dependency",
    [
        lambda: Dependency("", "", "runtime"),
        lambda: Dependency(" example", "", "runtime"),
        lambda: Dependency("example", "", "invalid"),  # type: ignore[arg-type]
        lambda: Dependency("example", "", "runtime", ("",)),
    ],
)
def test_dependency_rejects_invalid_values(dependency: object) -> None:
    with pytest.raises(ValueError):
        dependency()  # type: ignore[operator]


def test_dependency_set_merges_extras_and_orders_groups() -> None:
    dependencies = DependencySet(
        (
            Dependency("docs", "", "docs"),
            Dependency("testing", "", "test"),
            Dependency("builder", "", "build"),
            Dependency("z-runtime", "~=1.0", "runtime", ("xml",)),
        )
    )
    dependencies.add(Dependency("z-runtime", "~=1.0", "runtime", ("auth", "xml")))
    dependencies.add(Dependency("a-runtime", "~=2.0", "runtime"))

    assert tuple(dependencies) == (
        Dependency("a-runtime", "~=2.0", "runtime"),
        Dependency("z-runtime", "~=1.0", "runtime", ("auth", "xml")),
        Dependency("builder", "", "build"),
        Dependency("testing", "", "test"),
        Dependency("docs", "", "docs"),
    )
    assert dependencies.for_group("runtime") == tuple(dependencies)[:2]


def test_dependency_set_rejects_specifier_conflicts() -> None:
    dependencies = DependencySet((Dependency("example", "~=1.0", "runtime"),))
    with pytest.raises(CodegenError, match="Conflicting runtime dependency"):
        dependencies.add(Dependency("example", "~=2.0", "runtime"))

    assert tuple(dependencies) == (Dependency("example", "~=1.0", "runtime"),)


@pytest.mark.parametrize(
    "dependency, name, version, group",
    [
        (SMITHY_CORE, "smithy-core", smithy_core.__version__, "runtime"),
        (SMITHY_HTTP, "smithy-http", smithy_http.__version__, "runtime"),
        (SMITHY_AWS_CORE, "smithy-aws-core", smithy_aws_core.__version__, "runtime"),
        (SMITHY_TEST, "smithy-test", smithy_test.__version__, "test"),
    ],
)
def test_smithy_dependencies_track_current_minor_version(
    dependency: Dependency, name: str, version: str, group: DependencyGroup
) -> None:
    major, minor, _ = version.split(".", 2)
    assert dependency == Dependency(name, f"~={major}.{minor}.0", group)


def test_build_and_test_dependencies() -> None:
    assert HATCHLING == Dependency("hatchling", "", "build")
    assert PYTEST == Dependency("pytest", ">=9.0.3,<10.0.0", "test")
    assert PYTEST_ASYNCIO == Dependency("pytest-asyncio", ">=1.3.0,<2.0.0", "test")
