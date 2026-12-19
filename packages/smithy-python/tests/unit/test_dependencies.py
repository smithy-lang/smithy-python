# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from collections.abc import Iterable
from typing import get_type_hints

import pytest
from smithy_python.dependencies import (
    HATCHLING,
    PYTEST,
    PYTEST_ASYNCIO,
    Dependency,
    DependencySet,
)
from smithy_python.exceptions import CodegenError
from smithy_python.files import FileManifest
from smithy_python.symbols import ExternalModule, TypeReference


def test_dependency_defaults_to_runtime() -> None:
    assert Dependency("example", ">=1") == Dependency("example", ">=1", "runtime")


def test_import_type_hints_resolve_at_runtime() -> None:
    assert get_type_hints(Dependency)["package"] is str
    assert get_type_hints(Dependency.module)["return"] is ExternalModule
    assert get_type_hints(ExternalModule)["dependency"] is Dependency
    assert get_type_hints(ExternalModule.symbol)["return"] is TypeReference
    assert get_type_hints(TypeReference)["dependencies"] == tuple[Dependency, ...]


def test_dependency_module_can_be_reused_across_files() -> None:
    dependency = Dependency("widget-kit", ">=1", group="test", extras=("json",))
    widgets = dependency.module("acme.widgets")
    assert widgets == ExternalModule("acme.widgets", dependency)

    files = FileManifest()
    for path in ("books/client.py", "books/client.pyi"):
        writer = files.python_module(path, "books.client")
        writer.line("item: ", widgets.symbol("Widget"))
        assert "from acme.widgets import Widget" in writer.render()
        assert files.dependencies.for_source(path) == (dependency,)
    assert tuple(files.dependencies) == (
        Dependency("widget-kit", ">=1", "test", ("json",)),
    )


def test_dependency_module_requires_an_absolute_path() -> None:
    with pytest.raises(ValueError, match="absolute import path"):
        PYTEST.module(".helpers")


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


def test_build_and_test_dependencies() -> None:
    assert HATCHLING == Dependency("hatchling", "", "build")
    assert PYTEST == Dependency("pytest", ">=9.0.3,<10.0.0", "test")
    assert PYTEST_ASYNCIO == Dependency("pytest-asyncio", ">=1.3.0,<2.0.0", "test")


def test_conflict_within_a_single_file_is_atomic() -> None:
    dependencies = DependencySet()
    with pytest.raises(CodegenError, match=r"==1.*module\.py.*==2.*module\.py"):
        dependencies.add_all(
            (Dependency("lib", "==1", "runtime"), Dependency("lib", "==2", "runtime")),
            source="module.py",
        )
    assert not dependencies


def test_package_and_file_requests_stay_independent_across_groups() -> None:
    runtime = Dependency("lib", "==1", "runtime")
    test = Dependency("lib", "==2", "test")
    dependencies = DependencySet([runtime])
    dependencies.add_all((test, runtime), source="example.py")
    assert dependencies.for_source("example.py") == (runtime, test)
    assert dependencies.for_source(None) == (runtime,)
    with pytest.raises(CodegenError, match=r"package request.*other\.py"):
        dependencies.add_all((Dependency("lib", "==2", "runtime"),), source="other.py")
    assert tuple(dependencies) == (runtime, test)


def test_replace_source_recomputes_extras_and_allows_a_new_version() -> None:
    package = Dependency("lib", "==1", "runtime", ("xml",))
    other = Dependency("lib", "==1", "runtime", ("auth",))
    dependencies = DependencySet([package])
    dependencies.add_all([other], source="other.py")
    dependencies.add_all(
        [Dependency("lib", "==1", "runtime", ("old",)), PYTEST], source="module.py"
    )

    updated = Dependency("lib", "==1", "runtime", ("json",))
    test = Dependency("pytest", "==9", "test")
    dependencies._replace_source("module.py", iter([updated, test]))  # pyright: ignore[reportPrivateUsage]
    assert dependencies.for_source("module.py") == (updated, test)
    assert tuple(dependencies) == (
        Dependency("lib", "==1", "runtime", ("auth", "json", "xml")),
        test,
    )

    dependencies._replace_source("module.py", ())  # pyright: ignore[reportPrivateUsage]
    assert dependencies.for_source("module.py") == ()
    assert dependencies.for_source(None) == (package,)
    assert dependencies.for_source("other.py") == (other,)
    assert tuple(dependencies) == (
        Dependency("lib", "==1", "runtime", ("auth", "xml")),
    )


def test_replace_source_rejects_conflicts_with_remaining_sources() -> None:
    original = Dependency("lib", "==1", "runtime")
    dependencies = DependencySet()
    dependencies.add_all([original, PYTEST], source="module.py")
    dependencies.add_all([original], source="other.py")
    with pytest.raises(CodegenError, match=r"other\.py.*module\.py"):
        dependencies._replace_source(  # pyright: ignore[reportPrivateUsage]
            "module.py", [HATCHLING, Dependency("lib", "==2", "runtime")]
        )
    assert dependencies.for_source("module.py") == (original, PYTEST)
    assert dependencies.for_source("other.py") == (original,)
    assert tuple(dependencies) == (original, PYTEST)


def test_replace_source_rolls_back_a_rejected_add_all_override() -> None:
    class RuntimeOnly(DependencySet):
        def add_all(
            self, dependencies: Iterable[Dependency], *, source: str | None = None
        ) -> None:
            super().add_all(dependencies, source=source)
            if source and any(d.group != "runtime" for d in self.for_source(source)):
                raise CodegenError("Runtime dependencies only")

    original = Dependency("lib", "==1", "runtime")
    dependencies = RuntimeOnly([PYTEST])
    dependencies.add_all([original], source="module.py")
    with pytest.raises(CodegenError, match="Runtime dependencies only"):
        dependencies._replace_source("module.py", [PYTEST])  # pyright: ignore[reportPrivateUsage]
    assert dependencies.for_source("module.py") == (original,)
    assert dependencies.for_source(None) == (PYTEST,)
