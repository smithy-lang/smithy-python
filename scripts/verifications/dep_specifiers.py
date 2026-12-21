#!/usr/bin/env python
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Ensures every dependency specifier in the repo agrees, and in-repo ones track sibling versions.

uv.lock resolves one version for the whole workspace, so diverging specifiers for
the same dependency go unnoticed here, but a customer installing a subset of our
packages gets whatever range happens to apply, and two packages may be
uninstallable together. Dev groups, build requirements and generated clients
diverging from each other means different parts of the repo are tested against
different assumptions. In-repo dependencies of shipped packages must also be
bounded and satisfied by the sibling's current version, or a release can float
onto a sibling version that lacks the code it needs. The Python generator's
pins must name a version of each sibling's current minor that the sibling has
reached, or generated packages require a runtime the repo no longer has. They
trail the sibling's patch version until the generator next releases.
"""

import ast
import tomllib
from collections.abc import Iterator
from pathlib import Path

from _common import ROOT, Finding, main, package_by_dist, packages, run
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version

_GENERATOR = ROOT / "packages/smithy-python/src/smithy_python"


def check() -> list[Finding]:
    findings = _in_repo_bounds() + _generator_pins()
    specs: dict[str, dict[str, list[str]]] = {}
    for pyproject, where, req in [*_declarations(), *_generator_declarations()]:
        specs.setdefault(canonicalize_name(req.name), {}).setdefault(
            str(req.specifier) or "(any)", []
        ).append(f"{pyproject.parent.relative_to(ROOT).as_posix() or '.'} {where}")
    for name, variants in sorted(specs.items()):
        if len(variants) > 1:
            listed = "; ".join(
                f"{s} ({', '.join(users)})" for s, users in sorted(variants.items())
            )
            findings.append(Finding(f"{name} has {len(variants)} specifiers: {listed}"))
    return findings


def _in_repo_bounds() -> list[Finding]:
    findings: list[Finding] = []
    siblings = package_by_dist()
    for package in packages():
        reqs = [("dependencies", r) for r in package.dependencies] + [
            (f"extra {extra}", r) for extra, rs in package.extras.items() for r in rs
        ]
        for where, req in reqs:
            name = canonicalize_name(req.name)
            sibling = siblings.get(name)
            if sibling is None:
                continue
            version = sibling.current_version
            pyproject = package.dir / "pyproject.toml"
            if not req.specifier:
                findings.append(
                    Finding(
                        f"{package.dist} {where}: in-repo {name} is unbounded",
                        pyproject,
                    )
                )
            elif version is not None and not SpecifierSet(str(req.specifier)).contains(
                version, prereleases=True
            ):
                findings.append(
                    Finding(
                        f"{package.dist} {where}: in-repo {name}{req.specifier} excludes "
                        f"its current version {version}",
                        pyproject,
                    )
                )
    return findings


def _generator_pins() -> list[Finding]:
    findings: list[Finding] = []
    siblings = package_by_dist()
    for path, _, req in _generator_declarations():
        sibling = siblings.get(canonicalize_name(req.name))
        if sibling is None or sibling.current_version is None:
            continue
        version = sibling.current_version
        pins = list(req.specifier)
        if len(pins) != 1 or not _tracks(pins[0].operator, pins[0].version, version):
            findings.append(
                Finding(
                    f"generator pin {req.name}{req.specifier} must be "
                    f"~={version.major}.{version.minor}.<patch up to {version.micro}>, "
                    f"a version of the current minor of {sibling.dist} {version}",
                    path,
                )
            )
    return findings


def _tracks(operator: str, pinned: str, current: Version) -> bool:
    pin = Version(pinned)
    return (
        operator == "~="
        and len(pin.release) == 3
        and pin.release[:2] == current.release[:2]
        and pin <= current
    )


def _generator_declarations() -> Iterator[tuple[Path, str, Requirement]]:
    """The Dependency(package=..., specifier=...) literals of the Python generator."""
    for path in sorted(_GENERATOR.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "Dependency"
            ):
                continue
            literals = {
                keyword.arg: keyword.value.value
                for keyword in node.keywords
                if isinstance(keyword.value, ast.Constant)
                and isinstance(keyword.value.value, str)
            }
            if "package" in literals and "specifier" in literals:
                yield (
                    path,
                    "generator pin",
                    Requirement(literals["package"] + literals["specifier"]),
                )


def _declarations() -> Iterator[tuple[Path, str, Requirement]]:
    """Every requirement in every tracked pyproject.toml, with where it is declared."""
    tracked = run(["git", "ls-files", "*pyproject.toml"]).stdout.split()
    for rel in tracked:
        pyproject = ROOT / rel
        data = tomllib.loads(pyproject.read_text())
        project = data.get("project", {})
        sources = [("build-system", data.get("build-system", {}).get("requires", []))]
        sources.append(("dependencies", project.get("dependencies", [])))
        sources += [
            (f"extra {name}", reqs)
            for name, reqs in project.get("optional-dependencies", {}).items()
        ]
        sources += [
            (f"group {name}", reqs)
            for name, reqs in data.get("dependency-groups", {}).items()
        ]
        for where, reqs in sources:
            for req in reqs:
                # Group entries may be {include-group = ...} tables, not requirements.
                if isinstance(req, str):
                    yield pyproject, where, Requirement(req)


if __name__ == "__main__":
    main("dependency specifiers", check)
