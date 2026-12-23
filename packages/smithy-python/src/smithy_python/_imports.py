# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Values shared by dependency collection, symbol providers and Python writers."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

type DependencyGroup = Literal["runtime", "build", "test", "docs"]

GROUP_ORDER: dict[DependencyGroup, int] = {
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
    group: DependencyGroup = "runtime"
    extras: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.package or self.package.strip() != self.package:
            raise ValueError("Dependency package must be a non-empty trimmed string")
        if self.group not in GROUP_ORDER:
            raise ValueError(f"Unknown dependency group: {self.group!r}")
        if any(not extra or extra.strip() != extra for extra in self.extras):
            raise ValueError("Dependency extras must be non-empty trimmed strings")
        object.__setattr__(self, "extras", tuple(sorted(set(self.extras))))

    def module(self, path: str) -> ExternalModule:
        """Declare an absolute import path provided by this distribution.

        The writer records the requirement when it consumes a symbol. The
        generator does not load the target module or check its exports.
        """
        return ExternalModule(path, self)


@dataclass(frozen=True, slots=True)
class TypeReference:
    """A symbolic name, its public module, and ordered generic arguments.

    ``module=None`` denotes the None literal. ``nullable`` permits None in
    addition to this reference, and is used only for sparse collection entries.
    ``type_checking`` imports the name only under ``if TYPE_CHECKING:``, for a
    reference used in annotations alone. Dependencies are recorded when a writer
    consumes the reference. No imports or annotation rendering are performed here.
    """

    name: str
    module: str | None = None
    arguments: tuple[TypeReference, ...] = ()
    nullable: bool = False
    dependencies: tuple[Dependency, ...] = ()
    type_checking: bool = False

    def __format__(self, format_spec: str) -> str:
        raise TypeError(
            f"Cannot format symbol {self.name!r} as text. "
            'Pass it separately to writer.line("value = ", symbol) '
            "so the writer can resolve its name and imports."
        )


@dataclass(frozen=True, slots=True)
class ExternalModule:
    """An import path paired with the distribution that provides it.

    Several modules may share a dependency. Only writing a symbol records it.
    """

    module: str
    dependency: Dependency

    def __post_init__(self) -> None:
        if not is_module(self.module):
            raise ValueError("An external module requires an absolute import path")

    def __format__(self, format_spec: str) -> str:
        raise TypeError(
            f"Cannot format module {self.module!r} as text. "
            'Pass module.symbol("name") separately to writer.line().'
        )

    def symbol(
        self,
        name: str,
        *,
        arguments: tuple[TypeReference, ...] = (),
        nullable: bool = False,
        type_checking: bool = False,
    ) -> TypeReference:
        """Return a reference that requests this module's dependency when used."""
        return TypeReference(
            name,
            self.module,
            arguments=arguments,
            nullable=nullable,
            dependencies=(self.dependency,),
            type_checking=type_checking,
        )


# Union of Python 3.12-3.15 hard keywords, independent of the host interpreter.
# Soft keywords (match, case, type, lazy, _) remain ordinary identifiers here.
# Update this when adding support for another Python version.
KEYWORDS = frozenset(
    "False None True and as assert async await break class continue def del "
    "elif else except finally for from global if import in is lambda nonlocal "
    "not or pass raise return try while with yield".split()
)


def is_module(name: str) -> bool:
    return all(
        part.isidentifier() and unicodedata.normalize("NFKC", part) not in KEYWORDS
        for part in name.split(".")
    )


def canonical_name(name: str) -> str:
    """Normalize a distribution or extra name (PEP 503 and PEP 685)."""
    return re.sub(r"[-_.]+", "-", name).lower()
