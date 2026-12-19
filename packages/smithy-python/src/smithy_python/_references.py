# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Check consumers of edited modules without importing the generated package."""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from importlib.util import resolve_name

from .exceptions import CodegenError


@dataclass(slots=True)
class Module:
    """Runtime names that generated code uses without a direct import."""

    name: str
    type_only: bool = False
    lazy_exports: dict[str, str] = field(default_factory=dict[str, str])
    required: set[tuple[str, str]] = field(default_factory=set[tuple[str, str]])

    def replaced(self, original: Callable[[], str], content: str) -> Module:
        """Keep implicit uses across formatting changes, never across rewrites."""
        if self.lazy_exports or self.required:
            try:
                before = original()
                if content == before or ast.dump(ast.parse(before)) == ast.dump(
                    ast.parse(content)
                ):
                    return self
            except (SyntaxError, ValueError):
                # Rendering reports invalid replacement syntax with the file path.
                pass
        return Module(self.name, type_only=self.type_only)


def module_name(path: str) -> str:
    """Infer the import name of a handwritten file in the generated layout."""
    stem = path.removeprefix("src/").rsplit(".", 1)[0]
    return stem.removesuffix("/__init__").replace("/", ".")


def check(
    files: Mapping[str, str],
    modules: Mapping[str, Module],
    edited: Mapping[str, str],
) -> None:
    """Check only targets affected by edits, including modules restored later.

    Existing packages may import names provided dynamically or by other
    distributions. An unrelated edit must not make those imports errors.
    """
    targets = set(edited.values())
    paths = {(m.name, path.endswith(".pyi")): path for path, m in modules.items()}
    packages = {m.name for path, m in modules.items() if path.endswith("/__init__.py")}
    prefixes = tuple(f"{root}." for root in packages)
    bindings: dict[str, set[str]] = {}
    consumers: list[tuple[str, _Reference]] = []
    for path, module in modules.items():
        package = module.name
        if not path.endswith(("/__init__.py", "/__init__.pyi")):
            package = package.rpartition(".")[0]
        facts = _read(path, files[path], module, edited=path in edited)
        bindings[path] = facts.bindings
        for ref in facts.references:
            try:
                target = resolve_name(ref.module, package)
            except (ImportError, ValueError) as error:
                raise CodegenError(
                    f"Invalid relative import {ref.module!r} in {path}"
                ) from error
            # Include new local imports introduced by a replacement, while
            # allowing a namespace sibling to come from another distribution.
            local = path in edited and (
                ref.module.startswith(".")
                or target in packages
                or target.startswith(prefixes)
            )
            if (
                local
                or target in targets
                or (ref.name and f"{target}.{ref.name}" in targets)
            ):
                consumers.append(
                    (path, _Reference(target, ref.name, ref.typing, ref.lazy))
                )

    def find(module: str, typing: bool) -> str | None:
        # A stub may answer a type query, never a runtime import.
        return paths.get((module, typing)) or paths.get((module, False))

    errors: dict[tuple[str, str], set[str]] = {}
    for source, ref in consumers:
        target = find(ref.module, ref.typing)
        label = ref.module
        if ref.name:
            label = f"{label}.{ref.name}"
            if target and target != source and ref.name in bindings[target]:
                continue
            # "from pkg import child" can also import the child module.
            if not ref.lazy and find(label, ref.typing):
                continue
            # Dynamic model names are resolved at runtime. A generated facade
            # has an explicit export list and cannot supply arbitrary children.
            if (
                target
                and label not in targets
                and not modules[target].lazy_exports
                and "__getattr__" in bindings[target]
            ):
                continue
        elif target:
            continue
        kind = "lazy export" if ref.lazy else "import"
        errors.setdefault((source, kind), set()).add(label)
    if errors:
        lines = ["Unresolved references after package edits:"]
        for (source, kind), names in sorted(errors.items()):
            # One missing schema partition can affect thousands of exports.
            labels = ", ".join(sorted(names)[:5])
            if len(names) > 5:
                labels += f" and {len(names) - 5} more"
            lines.append(f"  {source} -> {kind} {labels}")
        raise CodegenError("\n".join(lines))


@dataclass(frozen=True, slots=True)
class _Reference:
    module: str
    name: str | None
    typing: bool
    lazy: bool = False


class _Facts:
    """Collect import statements and module bindings, skipping expression trees."""

    def __init__(self, *, stub: bool) -> None:
        self.stub = stub
        self.bindings: set[str] = set()
        self.references: list[_Reference] = []
        self._guards = {"TYPE_CHECKING"}

    def collect(
        self, body: Iterable[ast.stmt], *, typing: bool, top: bool = True
    ) -> None:
        for node in body:
            bind = top and (self.stub or not typing)
            if isinstance(node, ast.ImportFrom):
                module = "." * node.level + (node.module or "")
                for alias in node.names:
                    name = None if alias.name == "*" else alias.name
                    self.references.append(_Reference(module, name, typing))
                    if name == "TYPE_CHECKING" and module in (
                        "typing",
                        "typing_extensions",
                    ):
                        self._guards.add(alias.asname or name)
                    if bind and name:
                        self.bindings.add(alias.asname or name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.references.append(_Reference(alias.name, None, typing))
                    if bind:
                        self.bindings.add(alias.asname or alias.name.partition(".")[0])
            elif isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                if bind:
                    self.bindings.add(node.name)
                self.collect(node.body, typing=typing, top=False)
            elif isinstance(node, ast.If):
                guard = node.test
                negated = isinstance(guard, ast.UnaryOp) and isinstance(
                    guard.op, ast.Not
                )
                if negated and isinstance(guard, ast.UnaryOp):
                    guard = guard.operand
                checking = (
                    isinstance(guard, ast.Name) and guard.id in self._guards
                ) or (
                    isinstance(guard, ast.Attribute) and guard.attr == "TYPE_CHECKING"
                )
                self.collect(
                    node.body, typing=typing or (checking and not negated), top=top
                )
                self.collect(
                    node.orelse, typing=typing or (checking and negated), top=top
                )
            elif isinstance(node, (ast.Try, ast.TryStar)):
                if not any(_optional(handler.type) for handler in node.handlers):
                    self.collect(node.body, typing=typing, top=top)
                for handler in node.handlers:
                    self.collect(handler.body, typing=typing, top=top)
                self.collect(node.orelse, typing=typing, top=top)
                self.collect(node.finalbody, typing=typing, top=top)
            elif isinstance(node, ast.Match):
                for case in node.cases:
                    self.collect(case.body, typing=typing, top=top)
            elif isinstance(
                node, (ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)
            ):
                self.collect(node.body, typing=typing, top=top)
                if not isinstance(node, (ast.With, ast.AsyncWith)):
                    self.collect(node.orelse, typing=typing, top=top)
            elif bind and isinstance(node, ast.Assign):
                for target in node.targets:
                    self.bindings.update(_names(target))
            elif bind and isinstance(node, ast.AnnAssign):
                if self.stub or node.value is not None:
                    self.bindings.update(_names(node.target))
            elif bind and isinstance(node, ast.TypeAlias):
                self.bindings.add(node.name.id)
            elif bind and isinstance(node, ast.Delete):
                for target in node.targets:
                    self.bindings.difference_update(_names(target))


def _read(path: str, content: str, module: Module, *, edited: bool) -> _Facts:
    """Collect direct imports and the writer's implicit references together."""
    try:
        tree = ast.parse(content, filename=path)
        if edited:
            compile(tree, path, "exec", dont_inherit=True)
    except (SyntaxError, ValueError) as error:
        raise CodegenError(f"Invalid Python in {path!r}: {error}") from error
    facts = _Facts(stub=path.endswith(".pyi"))
    facts.collect(tree.body, typing=module.type_only)
    for target, name in module.required:
        facts.references.append(_Reference(target, name, False))
    for name, target in module.lazy_exports.items():
        facts.bindings.add(name)
        facts.references.append(_Reference(target, name, False, lazy=True))
    return facts


def _optional(error: ast.expr | None) -> bool:
    """An import with an explicit fallback is not a required module."""
    if isinstance(error, ast.Tuple):
        return any(_optional(item) for item in error.elts)
    return isinstance(error, ast.Name) and error.id in {
        "ImportError",
        "ModuleNotFoundError",
    }


def _names(target: ast.expr) -> Iterable[str]:
    if isinstance(target, ast.Name):
        yield target.id
    elif isinstance(target, (ast.Tuple, ast.List)):
        for item in target.elts:
            yield from _names(item)
