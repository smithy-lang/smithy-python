# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

SPEC = importlib.util.spec_from_file_location(
    "release_plan", Path(__file__).resolve().parent.parent / "plan.py"
)
assert SPEC and SPEC.loader
plan_module: ModuleType = importlib.util.module_from_spec(SPEC)
sys.modules["release_plan"] = plan_module
SPEC.loader.exec_module(plan_module)

PlanError = plan_module.PlanError
plan_release = plan_module.plan_release


def _package(
    packages: Path,
    name: str,
    version: str = "0.1.0",
    dependencies: list[str] | None = None,
    dynamic_version: bool = False,
    init_content: str | None = None,
) -> Path:
    package_dir = packages / name
    src = package_dir / "src" / name.replace("-", "_")
    src.mkdir(parents=True)
    deps = ", ".join(f'"{d}"' for d in dependencies or [])
    version_line = (
        'dynamic = ["version"]' if dynamic_version else f'version = "{version}"'
    )
    (package_dir / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\n{version_line}\ndependencies = [{deps}]\n'
    )
    if init_content is None:
        init_content = f'__version__ = "{version}"\n' if dynamic_version else ""
    (src / "__init__.py").write_text(init_content)
    return package_dir


def _fragment(package_dir: Path, change_type: str, index: int = 0) -> None:
    changes = package_dir / ".changes" / "next-release"
    changes.mkdir(parents=True, exist_ok=True)
    (changes / f"{change_type}-{index}.json").write_text(
        json.dumps({"type": change_type, "description": "x"})
    )


@pytest.fixture
def packages(tmp_path: Path) -> Path:
    path = tmp_path / "packages"
    path.mkdir()
    return path


def _by_name(packages: Path) -> dict[str, tuple[str, str]]:
    plan = plan_release(packages)
    return {p.name: (p.new_version, p.change_type) for p in plan.packages}


def test_no_entries_releases_nothing(packages: Path) -> None:
    _package(packages, "pkg-a")
    plan = plan_release(packages)
    assert plan.packages == []
    assert plan.to_json() == {"packages": []}


@pytest.mark.parametrize(
    "change_type", ["bugfix", "enhancement", "dependency", "other"]
)
def test_non_feature_types_are_patch(packages: Path, change_type: str) -> None:
    _fragment(_package(packages, "pkg-a", "1.2.3"), change_type)
    assert _by_name(packages) == {"pkg-a": ("1.2.4", "patch")}


def test_feature_is_minor(packages: Path) -> None:
    pkg = _package(packages, "pkg-a", "1.2.3")
    _fragment(pkg, "bugfix", 0)
    _fragment(pkg, "feature", 1)
    assert _by_name(packages) == {"pkg-a": ("1.3.0", "minor")}


@pytest.mark.parametrize(
    ("version", "expected"),
    [("0.4.5", ("0.5.0", "minor")), ("1.4.5", ("2.0.0", "major"))],
)
def test_breaking_before_and_after_1_0(
    packages: Path, version: str, expected: tuple[str, str]
) -> None:
    pkg = _package(packages, "pkg-a", version)
    _fragment(pkg, "feature", 0)
    _fragment(pkg, "breaking", 1)
    assert _by_name(packages) == {"pkg-a": expected}


def test_minor_bump_propagates_to_constrained_dependent(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a", "0.1.0"), "feature")
    _package(packages, "pkg-b", "0.2.3", ["pkg-a~=0.1.0"])
    plan = plan_release(packages)
    assert {p.name: (p.new_version, p.change_type) for p in plan.packages} == {
        "pkg-a": ("0.2.0", "minor"),
        "pkg-b": ("0.3.0", "minor"),
    }
    assert plan.packages[1].reasons == ["depends on pkg-a (minor bump)"]


def test_major_bump_propagates_as_minor(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a", "1.0.0"), "breaking")
    _package(packages, "pkg-b", "1.0.0", ["pkg-a~=1.0.0"])
    assert _by_name(packages) == {
        "pkg-a": ("2.0.0", "major"),
        "pkg-b": ("1.1.0", "minor"),
    }


def test_exact_pin_of_an_in_repo_package_fails(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a"), "bugfix")
    _package(packages, "pkg-b", dependencies=["pkg-a==0.1.0"])
    _package(packages, "pkg-c", dependencies=["pkg-b~=0.1.0", "requests==2.0.0"])

    with pytest.raises(PlanError) as error:
        plan_release(packages)

    assert error.value.problems == [
        "pkg-b pins in-repo dependency pkg-a with ==; use ~="
    ]


def test_patch_bump_does_not_propagate(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a"), "bugfix")
    _package(packages, "pkg-b", dependencies=["pkg-a~=0.1.0"])
    assert _by_name(packages) == {"pkg-a": ("0.1.1", "patch")}


def test_unconstrained_dependency_does_not_propagate(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a"), "feature")
    _package(packages, "pkg-b", dependencies=["pkg-a>=0.1.0"])
    assert _by_name(packages) == {"pkg-a": ("0.2.0", "minor")}


def test_dependent_with_own_major_keeps_major(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a"), "feature")
    _fragment(_package(packages, "pkg-b", "1.0.0", ["pkg-a~=0.1.0"]), "breaking")
    assert _by_name(packages)["pkg-b"] == ("2.0.0", "major")


def test_chain_propagates_transitively(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a"), "feature")
    _package(packages, "pkg-b", dependencies=["pkg-a~=0.1.0"])
    _package(packages, "pkg-c", dependencies=["pkg-b~=0.1.0"])
    assert set(_by_name(packages)) == {"pkg-a", "pkg-b", "pkg-c"}


def test_packages_are_ordered_dependencies_first(packages: Path) -> None:
    _package(packages, "pkg-c", dependencies=["pkg-b~=0.1.0"])
    _package(packages, "pkg-b", dependencies=["pkg-a~=0.1.0"])
    _fragment(_package(packages, "pkg-a"), "feature")
    names = [p.name for p in plan_release(packages).packages]
    assert names == ["pkg-a", "pkg-b", "pkg-c"]


def test_underscore_dependency_names_match(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a"), "feature")
    _package(packages, "pkg-b", dependencies=["pkg_a~=0.1.0"])
    assert "pkg-b" in _by_name(packages)


def test_version_read_from_init_when_dynamic(packages: Path) -> None:
    _fragment(_package(packages, "pkg-a", "3.4.5", dynamic_version=True), "bugfix")
    assert _by_name(packages) == {"pkg-a": ("3.4.6", "patch")}


def test_missing_dynamic_version_fails(packages: Path) -> None:
    _package(packages, "pkg-a", dynamic_version=True, init_content="# none")
    with pytest.raises(PlanError, match="pkg-a: no version"):
        plan_release(packages)


def test_malformed_fragment_fails(packages: Path) -> None:
    pkg = _package(packages, "pkg-a")
    _fragment(pkg, "bugfix")
    (pkg / ".changes" / "next-release" / "bad.json").write_text("{")
    with pytest.raises(PlanError, match="invalid JSON"):
        plan_release(packages)


def test_fragment_without_type_fails(packages: Path) -> None:
    pkg = _package(packages, "pkg-a")
    changes = pkg / ".changes" / "next-release"
    changes.mkdir(parents=True)
    (changes / "no-type.json").write_text('{"description": "x"}')
    with pytest.raises(PlanError, match="missing string 'type'"):
        plan_release(packages)


def test_fragments_for_unknown_package_fail(packages: Path) -> None:
    ghost = packages / "ghost"
    (ghost / ".changes" / "next-release").mkdir(parents=True)
    _fragment(ghost, "bugfix")
    with pytest.raises(PlanError, match="ghost: changelog fragments but no pyproject"):
        plan_release(packages)


def test_all_problems_are_listed(packages: Path) -> None:
    for name in ("pkg-a", "pkg-b"):
        pkg = _package(packages, name)
        changes = pkg / ".changes" / "next-release"
        changes.mkdir(parents=True)
        (changes / "bad.json").write_text("[]")
    with pytest.raises(PlanError) as e:
        plan_release(packages)
    assert len(e.value.problems) == 2


def test_json_schema_matches_release_writer(packages: Path) -> None:
    pkg = _package(packages, "pkg-a")
    _fragment(pkg, "feature")
    assert plan_release(packages).to_json() == {
        "packages": [
            {
                "name": "pkg-a",
                "current_version": "0.1.0",
                "new_version": "0.2.0",
                "change_type": "minor",
                "path": str(pkg),
                "changelog_note": None,
            }
        ]
    }


def test_table_lists_reasons(packages: Path) -> None:
    pkg = _package(packages, "pkg-a")
    _fragment(pkg, "feature", 0)
    _fragment(pkg, "bugfix", 1)
    table = plan_release(packages).render_table()
    assert "bugfix" in table.splitlines()[1]
    assert "1 feature" in table.splitlines()[1]


_GENERATOR = "smithy-python"
_JAVA_PINS = "codegen/core/src/main/java/software/amazon/smithy/python/codegen/SmithyPythonDependency.java"


def _generator(
    packages: Path, version: str = "0.4.0", pins: str = "smithy-core"
) -> Path:
    generator = _package(packages, _GENERATOR, version)
    (generator / "src" / "smithy_python" / "dependencies.py").write_text(
        "".join(
            f'Dependency(package="{name}", specifier="~=0.1.0", group="runtime")\n'
            for name in pins.split()
        )
    )
    return generator


@pytest.mark.parametrize(
    ("bump", "expected"),
    [
        ("feature", ("0.5.0", "minor")),
        ("breaking", ("0.5.0", "minor")),
    ],
)
def test_emitted_dependency_minor_or_major_bump_releases_the_generator(
    packages: Path, bump: str, expected: tuple[str, str]
) -> None:
    _generator(packages)
    _fragment(_package(packages, "smithy-core"), bump)
    assert _by_name(packages)[_GENERATOR] == expected


def test_emitted_dependency_patch_bump_alone_does_not_release_the_generator(
    packages: Path,
) -> None:
    _generator(packages)
    _fragment(_package(packages, "smithy-core"), "bugfix")
    assert _by_name(packages) == {"smithy-core": ("0.1.1", "patch")}


def test_emitted_dependency_patch_bump_does_not_raise_a_patch_of_its_own(
    packages: Path,
) -> None:
    _fragment(_generator(packages), "bugfix")
    _fragment(_package(packages, "smithy-core"), "bugfix")
    plan = {p.name: p for p in plan_release(packages).packages}
    assert (plan[_GENERATOR].new_version, plan[_GENERATOR].change_type) == (
        "0.4.1",
        "patch",
    )
    assert plan[_GENERATOR].reasons == ["1 bugfix"]


def test_emitted_dependency_major_bump_is_major_for_a_stable_generator(
    packages: Path,
) -> None:
    _generator(packages, "1.2.3")
    _fragment(_package(packages, "smithy-core", "1.0.0"), "breaking")
    assert _by_name(packages)[_GENERATOR] == ("2.0.0", "major")


def test_generator_keeps_a_larger_bump_of_its_own(packages: Path) -> None:
    _fragment(_generator(packages), "feature")
    _fragment(_package(packages, "smithy-core"), "bugfix")
    assert _by_name(packages)[_GENERATOR] == ("0.5.0", "minor")


def test_emitted_dependency_raises_a_smaller_bump_of_the_generator(
    packages: Path,
) -> None:
    _fragment(_generator(packages), "bugfix")
    _fragment(_package(packages, "smithy-core"), "feature")
    assert _by_name(packages)[_GENERATOR] == ("0.5.0", "minor")


def test_the_largest_emitted_bump_decides(packages: Path) -> None:
    _generator(packages, pins="smithy-core smithy-http")
    _fragment(_package(packages, "smithy-core"), "feature")
    _fragment(_package(packages, "smithy-http", "1.0.0"), "breaking")
    assert _by_name(packages)[_GENERATOR] == ("0.5.0", "minor")


def test_a_package_the_generator_does_not_emit_does_not_release_it(
    packages: Path,
) -> None:
    _generator(packages)
    _fragment(_package(packages, "smithy-json"), "feature")
    assert _GENERATOR not in _by_name(packages)


def test_java_generator_pins_count_as_emitted(packages: Path) -> None:
    _generator(packages, pins="")
    pins = packages.parent / _JAVA_PINS
    pins.parent.mkdir(parents=True)
    pins.write_text(
        'new PythonDependency(\n        "smithy_core",\n        "~=0.1.0",\n'
    )
    _fragment(_package(packages, "smithy-core"), "feature")
    assert _by_name(packages)[_GENERATOR] == ("0.5.0", "minor")


def test_emitted_dependencies_do_not_become_dependencies_of_the_generator(
    packages: Path,
) -> None:
    generator = _generator(packages)
    _fragment(_package(packages, "smithy-core"), "feature")
    plan = plan_release(packages)
    assert [p.name for p in plan.packages] == ["smithy-core", _GENERATOR]
    assert "dependencies = []" in (generator / "pyproject.toml").read_text()


def test_table_lists_the_emitted_bumps(packages: Path) -> None:
    _generator(packages)
    _fragment(_package(packages, "smithy-core"), "feature")
    row = plan_release(packages).render_table().splitlines()[2]
    assert "emits smithy-core (minor bump)" in row


def test_without_a_generator_package_nothing_is_emitted(packages: Path) -> None:
    _fragment(_package(packages, "smithy-core"), "bugfix")
    assert _by_name(packages) == {"smithy-core": ("0.1.1", "patch")}
