#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Plans the next release of each package from its changelog fragments."""

import argparse
import json
import re
import sys
import tomllib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
PACKAGES_DIR = ROOT / "packages"
COMPATIBLE_OPERATOR = "~="
BUMPS_PROPAGATED_TO_DEPENDENTS = ("minor", "major")
BUMP_ORDER = ("none", "patch", "minor", "major")

# The generator package declares no dependency on the packages it emits into generated
# clients, so it learns of them from the files that hold those pins.
GENERATOR_PACKAGE = "smithy-python"
GENERATOR_PIN_FILES = (
    "packages/smithy-python/src/smithy_python/dependencies.py",
    "packages/smithy-python/src/smithy_python/aws/_dependencies.py",
    "codegen/core/src/main/java/software/amazon/smithy/python/codegen/SmithyPythonDependency.java",
    "codegen/aws/core/src/main/java/software/amazon/smithy/python/aws/codegen/AwsPythonDependency.java",
)
_EMITTED_PIN = re.compile(r'package="([^"]+)"|new PythonDependency\(\s*"([^"]+)"')


class PlanError(Exception):
    """The repository is in a state that cannot be released."""

    def __init__(self, problems: Sequence[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = list(problems)


@dataclass
class PackageVersionPlan:
    """The planned release of one package; the fields mirror the release writer's JSON."""

    name: str
    current_version: str | None
    new_version: str
    change_type: str
    path: str
    changelog_note: str | None = None
    reasons: list[str] = field(default_factory=list[str])

    def to_json(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "current_version": self.current_version,
            "new_version": self.new_version,
            "change_type": self.change_type,
            "path": self.path,
            "changelog_note": self.changelog_note,
        }


@dataclass
class VersionPlan:
    """The packages that will release, in dependency order."""

    packages: list[PackageVersionPlan]

    def to_json(self) -> dict[str, Any]:
        return {"packages": [p.to_json() for p in self.packages]}

    def render_table(self) -> str:
        if not self.packages:
            return "No packages have changelog entries; nothing will release."
        rows = [("package", "current", "new", "bump", "why")]
        rows += [
            (
                p.name,
                p.current_version or "",
                p.new_version,
                p.change_type,
                "; ".join(p.reasons),
            )
            for p in self.packages
        ]
        widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
        return "\n".join(
            "  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip()
            for row in rows
        )


def plan_release(packages_dir: Path = PACKAGES_DIR) -> VersionPlan:
    """Plans every package under packages_dir; raises PlanError on an unreleasable state."""
    package_dirs = _discover_packages(packages_dir)
    _forbid_exact_pins(package_dirs)
    graph = _dependency_graph(package_dirs)
    emitted = _emitted_dependencies(packages_dir.parent, package_dirs)
    if emitted:
        # Orders only; the generator takes no dependency on them.
        graph[GENERATOR_PACKAGE] = sorted({*graph[GENERATOR_PACKAGE], *emitted})
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as e:
        raise PlanError([f"dependency cycle among: {', '.join(e.args[1])}"]) from e

    problems: list[str] = []
    planned: dict[str, PackageVersionPlan] = {}
    for name in order:
        package_path = package_dirs[name]
        try:
            current = _current_version(package_path)
            changes = _load_change_entries(package_path / ".changes" / "next-release")
            new_version, change_type = _bump_from_changes(changes, current)
        except PlanError as e:
            problems.extend(e.problems)
            continue

        reasons = _describe_changes(changes)
        for dep in sorted(_constrained_dependencies(package_path)):
            dep_plan = planned.get(dep)
            if dep_plan and dep_plan.change_type in BUMPS_PROPAGATED_TO_DEPENDENTS:
                if change_type not in BUMPS_PROPAGATED_TO_DEPENDENTS:
                    change_type = "minor"
                    new_version = _apply_bump(current, "minor")
                    reasons.append(f"depends on {dep} ({dep_plan.change_type} bump)")
                break

        if name == GENERATOR_PACKAGE:
            change_type, new_version = _raise_for_emitted(
                emitted, planned, current, change_type, new_version, reasons
            )

        planned[name] = PackageVersionPlan(
            name=name,
            current_version=current,
            new_version=new_version,
            change_type=change_type,
            path=str(package_path),
            reasons=reasons,
        )

    if problems:
        raise PlanError(problems)
    return VersionPlan([p for p in planned.values() if p.change_type != "none"])


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json",
        metavar="PATH",
        help="Write the plan as JSON to PATH, or to stdout in place of the table if PATH is -.",
    )
    args = parser.parse_args(argv)

    try:
        plan = plan_release()
    except PlanError as e:
        sys.stderr.write("Repository is not releasable:\n")
        for problem in e.problems:
            sys.stderr.write(f"  {problem}\n")
        return 1

    payload = json.dumps(plan.to_json(), indent=2)
    if args.json == "-":
        sys.stdout.write(payload + "\n")
        return 0
    if args.json:
        Path(args.json).write_text(payload)
    sys.stdout.write(plan.render_table() + "\n")
    return 0


def _discover_packages(packages_dir: Path) -> dict[str, Path]:
    """Maps each package's normalized project name to its directory."""
    packages: dict[str, Path] = {}
    problems: list[str] = []
    for package_dir in sorted(p for p in packages_dir.iterdir() if p.is_dir()):
        pyproject = package_dir / "pyproject.toml"
        if not pyproject.exists():
            if any((package_dir / ".changes" / "next-release").glob("*.json")):
                problems.append(
                    f"{package_dir.name}: changelog fragments but no pyproject.toml"
                )
            continue
        try:
            name = _normalize(_load_pyproject(package_dir)["project"]["name"])
        except KeyError:
            problems.append(f"{package_dir.name}: pyproject.toml has no project name")
            continue
        packages[name] = package_dir
    if problems:
        raise PlanError(problems)
    return packages


def _forbid_exact_pins(package_dirs: dict[str, Path]) -> None:
    problems = [
        f"{name} pins in-repo dependency {dep} with ==; use ~="
        for name, package_dir in package_dirs.items()
        for requirement in _requirements(package_dir)
        if "==" in requirement
        and (dep := _requirement_name(requirement)) in package_dirs
    ]
    if problems:
        raise PlanError(problems)


def _dependency_graph(package_dirs: dict[str, Path]) -> dict[str, list[str]]:
    graph: dict[str, list[str]] = {}
    for name, package_dir in package_dirs.items():
        deps = {_requirement_name(r) for r in _requirements(package_dir)}
        graph[name] = sorted((deps & package_dirs.keys()) - {name})
    return graph


def _emitted_dependencies(root: Path, package_dirs: dict[str, Path]) -> set[str]:
    """The in-repo packages that generated clients depend on, as the generator pins them."""
    if GENERATOR_PACKAGE not in package_dirs:
        return set()
    names: set[str] = set()
    for pin_file in GENERATOR_PIN_FILES:
        path = root / pin_file
        if path.exists():
            names.update(
                _normalize(python or java)
                for python, java in _EMITTED_PIN.findall(path.read_text())
            )
    return (names & package_dirs.keys()) - {GENERATOR_PACKAGE}


def _raise_for_emitted(
    emitted: set[str],
    planned: dict[str, PackageVersionPlan],
    current: str,
    change_type: str,
    new_version: str,
    reasons: list[str],
) -> tuple[str, str]:
    """Raises the generator's bump to the largest minor or major bump of a package it emits.

    Patch bumps of emitted packages release the generator only with changes of its own.
    """
    bumps = {
        dep: planned[dep].change_type
        for dep in sorted(emitted)
        if dep in planned and planned[dep].change_type in BUMPS_PROPAGATED_TO_DEPENDENTS
    }
    if not bumps:
        return change_type, new_version
    reasons.append(
        "emits " + ", ".join(f"{dep} ({bump} bump)" for dep, bump in bumps.items())
    )
    largest = max(bumps.values(), key=BUMP_ORDER.index)
    # A major bump of a 0.x generator is a minor one, as for its own breaking changes.
    if largest == "major" and int(current.split(".")[0]) < 1:
        largest = "minor"
    if BUMP_ORDER.index(largest) > BUMP_ORDER.index(change_type):
        return largest, _apply_bump(current, largest)
    return change_type, new_version


def _constrained_dependencies(package_dir: Path) -> set[str]:
    return {
        _requirement_name(r)
        for r in _requirements(package_dir)
        if COMPATIBLE_OPERATOR in r
    }


def _requirements(package_dir: Path) -> list[str]:
    project = _load_pyproject(package_dir).get("project", {})
    requirements: list[str] = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        requirements.extend(group)
    return requirements


def _requirement_name(requirement: str) -> str:
    return _normalize(re.split(r"[><=!~\[]", requirement)[0].strip())


def _normalize(name: str) -> str:
    return name.replace("_", "-")


def _load_pyproject(package_dir: Path) -> dict[str, Any]:
    try:
        with open(package_dir / "pyproject.toml", "rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise PlanError([f"{package_dir.name}: invalid pyproject.toml: {e}"]) from e


def _current_version(package_dir: Path) -> str:
    project = _load_pyproject(package_dir).get("project", {})
    if "version" not in project.get("dynamic", []) and project.get("version"):
        return _check_version(package_dir, project["version"])

    init_file = package_dir / "src" / package_dir.name.replace("-", "_") / "__init__.py"
    if init_file.exists():
        for line in init_file.read_text().splitlines():
            if line.strip().startswith("__version__"):
                return _check_version(
                    package_dir, line.split("=")[1].strip().strip("\"'")
                )
    raise PlanError(
        [
            f"{package_dir.name}: no version in pyproject.toml or {init_file.relative_to(package_dir)}"
        ]
    )


def _check_version(package_dir: Path, version: str) -> str:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise PlanError(
            [f"{package_dir.name}: version {version!r} is not MAJOR.MINOR.PATCH"]
        )
    return version


def _load_change_entries(changes_dir: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    problems: list[str] = []
    for file in sorted(changes_dir.glob("*.json")):
        try:
            entry = json.loads(file.read_text())
        except json.JSONDecodeError as e:
            problems.append(f"{_display(file)}: invalid JSON: {e}")
            continue
        if not isinstance(entry, dict) or not isinstance(entry.get("type"), str):  # pyright: ignore[reportUnknownMemberType]
            problems.append(f"{_display(file)}: missing string 'type'")
            continue
        entries.append(entry)  # pyright: ignore[reportUnknownArgumentType]
    if problems:
        raise PlanError(problems)
    return entries


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _bump_from_changes(
    changes: list[dict[str, Any]], current_version: str
) -> tuple[str, str]:
    if not changes:
        return current_version, "none"
    types = {c["type"] for c in changes}
    if "breaking" in types:
        bump = "major" if int(current_version.split(".")[0]) >= 1 else "minor"
    elif "feature" in types:
        bump = "minor"
    else:
        bump = "patch"
    return _apply_bump(current_version, bump), bump


def _apply_bump(version: str, bump: str) -> str:
    major, minor, patch = map(int, version.split("."))
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _describe_changes(changes: list[dict[str, Any]]) -> list[str]:
    counts = Counter(c["type"] for c in changes)
    return [f"{n} {t}" for t, n in sorted(counts.items())]


if __name__ == "__main__":
    sys.exit(main())
