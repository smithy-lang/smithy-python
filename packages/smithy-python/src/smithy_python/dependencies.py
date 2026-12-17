# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Dependency records shared by symbols, writers, and package generation."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator
from dataclasses import dataclass
from typing import Literal

from . import exceptions as _exceptions

__all__ = [
    "HATCHLING",
    "PYTEST",
    "PYTEST_ASYNCIO",
    "SMITHY_AWS_CORE",
    "SMITHY_CBOR",
    "SMITHY_CORE",
    "SMITHY_HTTP",
    "SMITHY_TEST",
    "Dependency",
    "DependencyGroup",
    "DependencySet",
]

type DependencyGroup = Literal["runtime", "build", "test", "docs"]

_GROUP_ORDER: dict[DependencyGroup, int] = {
    "runtime": 0,
    "build": 1,
    "test": 2,
    "docs": 3,
}


@dataclass(frozen=True, slots=True)
class Dependency:
    """A generated package requirement and the group that owns it."""

    package: str
    specifier: str
    group: DependencyGroup
    extras: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.package or self.package.strip() != self.package:
            raise ValueError("Dependency package must be a non-empty trimmed string")
        if self.group not in _GROUP_ORDER:
            raise ValueError(f"Unknown dependency group: {self.group!r}")
        if any(not extra or extra.strip() != extra for extra in self.extras):
            raise ValueError("Dependency extras must be non-empty trimmed strings")
        object.__setattr__(self, "extras", tuple(sorted(set(self.extras))))


class DependencySet(Collection[Dependency]):
    """Deterministic dependencies keyed by package and group."""

    def __init__(self, dependencies: Iterable[Dependency] = ()) -> None:
        self._dependencies: dict[tuple[str, DependencyGroup], Dependency] = {}
        for dependency in dependencies:
            self.add(dependency)

    def __contains__(self, value: object) -> bool:
        if not isinstance(value, Dependency):
            return False
        return self._dependencies.get((value.package, value.group)) == value

    def __iter__(self) -> Iterator[Dependency]:
        return iter(
            sorted(
                self._dependencies.values(),
                key=lambda dependency: (
                    _GROUP_ORDER[dependency.group],
                    dependency.package,
                ),
            )
        )

    def __len__(self) -> int:
        return len(self._dependencies)

    def add(self, dependency: Dependency) -> None:
        """Add a dependency, merging extras or rejecting version conflicts."""
        key = (dependency.package, dependency.group)
        previous = self._dependencies.get(key)
        if previous is None:
            self._dependencies[key] = dependency
            return
        if previous.specifier != dependency.specifier:
            raise _exceptions.CodegenError(
                f"Conflicting {dependency.group} dependency specifiers for "
                f"{dependency.package!r}: {previous.specifier!r} and "
                f"{dependency.specifier!r}"
            )
        extras = tuple(sorted(set(previous.extras) | set(dependency.extras)))
        if extras != previous.extras:
            self._dependencies[key] = Dependency(
                package=previous.package,
                specifier=previous.specifier,
                group=previous.group,
                extras=extras,
            )

    def for_group(self, group: DependencyGroup) -> tuple[Dependency, ...]:
        """Return one dependency group in deterministic package order."""
        return tuple(dependency for dependency in self if dependency.group == group)


SMITHY_CORE = Dependency(
    package="smithy-core",
    specifier="~=0.15.0",
    group="runtime",
)
"""Compatible smithy-core runtime for generated artifacts.

CAUTION: Keep each runtime specifier at its package's current minor version.
"""

SMITHY_HTTP = Dependency(
    package="smithy-http",
    specifier="~=0.12.0",
    group="runtime",
)
"""Compatible smithy-http runtime for generated HTTP clients."""

SMITHY_AWS_CORE = Dependency(
    package="smithy-aws-core",
    specifier="~=0.18.0",
    group="runtime",
)
"""Compatible smithy-aws-core runtime for AWS clients and event streams.

CAUTION: Keep the specifier at the package's current minor version.
"""

SMITHY_TEST = Dependency(
    package="smithy-test",
    specifier="~=0.7.0",
    group="test",
)
"""Endpoint test checks for generated client tests."""

SMITHY_CBOR = Dependency(
    package="smithy-cbor",
    specifier="~=0.7.0",
    group="test",
)
"""CBOR decoding for generated protocol tests that compare CBOR bodies."""

PYTEST = Dependency(
    package="pytest",
    specifier=">=9.0.3,<10.0.0",
    group="test",
)
"""Test runner for generated client tests."""

PYTEST_ASYNCIO = Dependency(
    package="pytest-asyncio",
    specifier=">=1.3.0,<2.0.0",
    group="test",
)
"""Async test support for generated client tests."""

HATCHLING = Dependency(
    package="hatchling",
    specifier="",
    group="build",
)
"""Build backend used by generated artifacts."""
