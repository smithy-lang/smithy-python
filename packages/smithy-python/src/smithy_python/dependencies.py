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


type _Key = tuple[str, DependencyGroup]
type _Requests = dict[str | None, Dependency]


class DependencySet(Collection[Dependency]):
    """Requirements by package and group, retaining each source's extras.

    Iteration merges matching requests. A source is an output-relative file
    path, or ``None`` for a package-wide request.

    Use a fresh set for each package. To observe or validate requests from
    both callers and writers, override ``add_all``. Writers call it directly
    so a whole line or file can be checked before recording any changes.
    """

    def __init__(self, dependencies: Iterable[Dependency] = ()) -> None:
        self._requests: dict[_Key, _Requests] = {}
        self._claims: dict[str, int] = {}
        for dependency in dependencies:
            self.add(dependency)

    def __contains__(self, value: object) -> bool:
        if not isinstance(value, Dependency):
            return False
        requests = self._requests.get((value.package, value.group))
        return requests is not None and _merge(requests.values()) == value

    def __iter__(self) -> Iterator[Dependency]:
        values = (_merge(requests.values()) for requests in self._requests.values())
        return iter(sorted(values, key=_order))

    def __len__(self) -> int:
        return len(self._requests)

    def add(self, dependency: Dependency) -> None:
        """Submit a single package-wide request to ``add_all``."""
        self.add_all((dependency,))

    def add_all(
        self, dependencies: Iterable[Dependency], *, source: str | None = None
    ) -> None:
        """Record one source's requirements together or reject the entire batch.

        File writers supply their own path. Use ``None`` for requirements
        that apply to the package independently of any file.
        """
        # A rejected line or file must not leave a partial set of requirements.
        pending: dict[_Key, Dependency] = {}
        for dependency in tuple(dependencies):
            key = (dependency.package, dependency.group)
            requests = self._requests.get(key, {})
            # All accepted requests for this key agree on the specifier.
            if requests:
                origin, previous = next(iter(requests.items()))
            else:
                origin, previous = source, pending.get(key)
            if previous is not None and previous.specifier != dependency.specifier:
                raise _exceptions.CodegenError(
                    f"Conflicting {dependency.group} dependency specifiers for "
                    f"{dependency.package!r}: {previous.specifier!r} from "
                    f"{origin or 'package request'} and {dependency.specifier!r} "
                    f"from {source or 'package request'}"
                )
            existing = pending.get(key) or requests.get(source)
            pending[key] = (
                dependency if existing is None else _merge((existing, dependency))
            )
        for key, dependency in pending.items():
            self._requests.setdefault(key, {})[source] = dependency

    def for_group(self, group: DependencyGroup) -> tuple[Dependency, ...]:
        """Return one dependency group in deterministic package order."""
        values = (
            _merge(requests.values())
            for (_, scope), requests in self._requests.items()
            if scope == group
        )
        return tuple(sorted(values, key=_order))

    def for_source(self, source: str | None) -> tuple[Dependency, ...]:
        """Return requests recorded for one file, or package requests for ``None``."""
        values = (
            requests[source]
            for requests in self._requests.values()
            if source in requests
        )
        return tuple(sorted(values, key=_order))

    def _claim_source(self, source: str) -> None:
        """Count manifests that contribute to a path in this set."""
        self._claims[source] = self._claims.get(source, 0) + 1

    def _replace_source(
        self, source: str, dependencies: Iterable[Dependency], *, remove: bool = False
    ) -> None:
        """Replace one file's requests atomically, dropping any it no longer needs."""
        # add_all merges requests by path. We cannot split a shared path's
        # requests back into the individual contributions of each manifest.
        if self._claims.get(source, 0) > 1:
            raise _exceptions.CodegenError(
                f"Cannot edit {source!r} in a DependencySet shared by multiple "
                "manifests. Use a separate DependencySet for each package."
            )
        batch = tuple(dependencies)
        previous = self._requests
        remaining: dict[_Key, _Requests] = {}
        for key, requests in previous.items():
            others = requests.copy()
            others.pop(source, None)
            if others:
                remaining[key] = others

        # An override may reject the batch even after calling super().add_all().
        self._requests = remaining
        try:
            self.add_all(batch, source=source)
        except BaseException:
            self._requests = previous
            raise
        if remove:
            self._claims.pop(source, None)


def _order(dependency: Dependency) -> tuple[int, str]:
    return _GROUP_ORDER[dependency.group], dependency.package


def _merge(requests: Iterable[Dependency]) -> Dependency:
    remaining = iter(requests)
    first = next(remaining)
    extras = set(first.extras)
    for request in remaining:
        extras.update(request.extras)
    if len(extras) == len(first.extras):
        return first
    # A subclass may supply its own version or group through a narrower constructor.
    return Dependency(first.package, first.specifier, first.group, tuple(extras))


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
