# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Check consumers of edited modules without importing the generated package."""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from importlib.util import resolve_name

from .exceptions import CodegenError


@dataclass(slots=True)
class Module:
    """Runtime names that generated code uses without a direct import."""

    name: str
    type_only: bool = False
    lazy_exports: dict[str, str] = field(default_factory=dict[str, str])
    required: set[tuple[str, str]] = field(default_factory=set[tuple[str, str]])
    provides: set[str] = field(default_factory=set[str])
    rewritten: bool = False

    def replaced(self, original: Callable[[], str], content: str) -> Module:
        """Detach writer state and distinguish formatting from a rewrite."""
        if not (self.required or self.provides or self.lazy_exports):
            return Module(self.name, type_only=self.type_only, rewritten=True)
        try:
            before = original()
            same = content == before or ast.dump(ast.parse(before)) == ast.dump(
                ast.parse(content)
            )
        except (CodegenError, SyntaxError, ValueError):
            # Rendering reports invalid replacement syntax with the file path.
            same = False
        if not same:
            return Module(self.name, type_only=self.type_only, rewritten=True)
        return replace(
            self,
            lazy_exports=self.lazy_exports.copy(),
            required=self.required.copy(),
            provides=self.provides.copy(),
        )


def module_name(path: str) -> str:
    """Infer the import name of a handwritten file in the generated layout."""
    stem = path.removeprefix("src/").rsplit(".", 1)[0]
    return stem.removesuffix("/__init__").replace("/", ".")


def check(
    files: Mapping[str, str],
    modules: Mapping[str, Module],
    edited: Mapping[str, str],
    *,
    package: str | None = None,
    wheel_package: str | None = None,
) -> None:
    """Check consumers of changed targets and local imports in edited modules."""
    targets = set(edited.values())
    paths = {(m.name, path.endswith(".pyi")): path for path, m in modules.items()}
    names = {m.name for m in modules.values()}
    # Hatch includes src/<first component> even for a dotted import name.
    wheel = f"src/{wheel_package.partition('.')[0]}/" if wheel_package else None
    packages = {m.name for path, m in modules.items() if path.endswith("/__init__.py")}
    # A standalone namespace package can lack both an initializer and a wheel.
    if package:
        packages.add(package)
    if wheel_package:
        packages.add(wheel_package)
    prefixes = tuple(f"{root}." for root in packages)
    facts = {
        path: _read(path, files[path], module, edited=path in edited)
        for path, module in modules.items()
    }

    def find(source: str, name: str, typing: bool) -> str | None:
        # Tests see the source tree. Installed runtime modules see only the wheel.
        path = paths.get((name, typing)) or paths.get((name, False))
        if path and wheel and source.startswith(wheel) and not path.startswith(wheel):
            return None
        return path

    consumers: list[tuple[str, _Reference]] = []
    reexports: dict[str, set[str]] = {}
    for path, module in modules.items():
        parent = module.name
        if not path.endswith(("/__init__.py", "/__init__.pyi")):
            parent = parent.rpartition(".")[0]
        for ref in facts[path].references:
            try:
                target = resolve_name(ref.module, parent)
            except (ImportError, ValueError) as error:
                if path not in edited or ref.optional:
                    continue
                raise CodegenError(
                    f"Invalid relative import {ref.module!r} in {path}"
                ) from error
            if (
                path in edited
                and ref.module.startswith(".")
                and parent not in packages
                and not parent.startswith(prefixes)
            ):
                # Standalone manifests may have no __init__ or package metadata.
                names.add(target)
            if ref.star:
                reexports.setdefault(target, set()).add(module.name)
                for scope in ref.star:
                    typing = scope is facts[path].typed
                    if provider := find(path, target, typing):
                        scope.stars.add(provider)
                    elif (
                        target not in names
                        and target not in targets
                        and not target.startswith(prefixes)
                    ):
                        # The exports of an external distribution are unknown.
                        scope.external_star = True
            if not ref.optional:
                consumers.append((path, replace(ref, module=target)))

    # A star import can forward a changed name through an untouched module.
    pending = list(targets)
    while pending:
        for name in reexports.get(pending.pop(), ()):
            if name not in targets:
                targets.add(name)
                pending.append(name)

    errors: dict[tuple[str, str], set[str]] = {}
    for source, ref in consumers:
        child = f"{ref.module}.{ref.name}" if ref.name else ref.module
        # Relative and absolute spellings can both refer to sibling distributions.
        local = (
            ref.module in names
            or child in names
            or ref.module.startswith(prefixes)
            or (ref.name is not None and ref.module in packages)
        )
        if (
            ref.module not in targets
            and child not in targets
            and not (source in edited and local)
        ):
            continue
        target = find(source, ref.module, ref.typing)
        label = ref.module
        if ref.name:
            label = f"{label}.{ref.name}"
            # Generated dispatch and lazy lookups need evidence. Only direct
            # imports can fall back to submodules or unknown dynamic exports.
            direct = not ref.declared and not ref.lazy
            if (
                target
                and target != source
                and _provides(
                    facts,
                    target,
                    ref.name,
                    typing=ref.typing,
                    allow_dynamic=direct and label not in targets,
                )
            ):
                continue
            if direct and find(source, label, ref.typing):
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
    declared: bool = False
    star: tuple[_Scope, ...] = ()
    optional: bool = False


@dataclass(slots=True)
class _Scope:
    """One view of a module, at runtime or during type checking."""

    bindings: set[str] = field(default_factory=set[str])
    stars: set[str] = field(default_factory=set[str])
    external_star: bool = False
    exports: set[str] | None = None

    def record(self, node: ast.stmt, *, typing: bool, conditional: bool) -> None:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                self.assign(target, node.value)
        elif isinstance(node, ast.AnnAssign):
            if typing or node.value is not None:
                self.assign(node.target, node.value)
        elif isinstance(node, ast.TypeAlias):
            self.bindings.add(node.name.id)
        elif isinstance(node, ast.Delete):
            for target in node.targets:
                self.bindings.difference_update(_names(target))
        elif isinstance(node, (ast.AugAssign, ast.Expr)):
            self.update_exports(node, conditional=conditional)

    def exported(self, name: str, *, allow_dynamic: bool) -> bool:
        if "__all__" not in self.bindings:
            return not name.startswith("_")
        return allow_dynamic if self.exports is None else name in self.exports

    def assign(self, target: ast.expr, value: ast.expr | None) -> None:
        self.bindings.update(_names(target))
        if isinstance(target, ast.Name) and target.id == "__all__":
            self.exports = _literal_exports(value)

    def update_exports(self, node: ast.stmt, *, conditional: bool) -> None:
        """Track simple changes to a literal __all__ without executing code."""
        match node:
            case ast.AugAssign(
                target=ast.Name(id="__all__"), op=ast.Add(), value=value
            ):
                method, args = "extend", [value]
            case ast.Expr(
                value=ast.Call(
                    func=ast.Attribute(value=ast.Name(id="__all__"), attr=method),
                    args=args,
                )
            ):
                pass
            case _:
                return
        if self.exports is None:
            return
        match method, args:
            # A conditional removal can leave the name available on another path.
            case (("clear" | "remove"), _) if conditional:
                return
            case (("sort" | "reverse"), _):
                return
            case "clear", []:
                self.exports.clear()
            case "remove", [ast.Constant(value=str(name))]:
                self.exports.discard(name)
            case "append", [ast.Constant(value=str(name))]:
                self.exports.add(name)
            case "extend", [values] if (names := _literal_exports(values)) is not None:
                self.exports.update(names)
            case _:
                self.exports = None


class _Facts:
    """Collect import statements and module bindings, skipping expression trees."""

    def __init__(self, *, stub: bool) -> None:
        self.runtime = _Scope()
        self.typed = self.runtime if stub else _Scope()
        self.references: list[_Reference] = []
        self._guards = {"TYPE_CHECKING"}
        self.facade = False

    def collect(self, body: Iterable[ast.stmt], *, typing: bool) -> None:
        # Walk the tree once. Ordinary statements update both views, even
        # after a TYPE_CHECKING branch has made their exports differ.
        self._collect(body, (self.typed,) if typing else (self.runtime, self.typed))

    def _collect(
        self,
        body: Iterable[ast.stmt],
        views: tuple[_Scope, ...],
        *,
        top: bool = True,
        conditional: bool = False,
    ) -> None:
        if not views:
            return
        typing = views[0] is self.typed
        scopes = views if top else ()
        for node in body:
            if isinstance(node, ast.ImportFrom):
                module = "." * node.level + (node.module or "")
                for alias in node.names:
                    name = None if alias.name == "*" else alias.name
                    self.references.append(
                        _Reference(
                            module, name, typing, star=scopes if name is None else ()
                        )
                    )
                    if name == "TYPE_CHECKING" and module in (
                        "typing",
                        "typing_extensions",
                    ):
                        self._guards.add(alias.asname or name)
                    if name:
                        for scope in scopes:
                            scope.bindings.add(alias.asname or name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.references.append(_Reference(alias.name, None, typing))
                    for scope in scopes:
                        scope.bindings.add(alias.asname or alias.name.partition(".")[0])
            elif isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                for scope in scopes:
                    scope.bindings.add(node.name)
                self._collect(node.body, views, top=False)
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
                if checking:
                    yes, no = (
                        (node.orelse, node.body)
                        if negated
                        else (node.body, node.orelse)
                    )
                    for view in views:
                        self._collect(
                            yes if view is self.typed else no,
                            (view,),
                            top=top,
                            conditional=conditional,
                        )
                else:
                    self._collect(node.body, views, top=top, conditional=True)
                    self._collect(node.orelse, views, top=top, conditional=True)
            elif isinstance(node, (ast.Try, ast.TryStar)):
                start = len(self.references)
                self._collect(node.body, views, top=top, conditional=True)
                if any(_optional(handler.type) for handler in node.handlers):
                    # The module can export names from a successful import even
                    # when the import itself is optional.
                    self.references[start:] = [
                        replace(ref, optional=True)
                        for ref in self.references[start:]
                        if ref.star
                    ]
                for handler in node.handlers:
                    self._collect(handler.body, views, top=top, conditional=True)
                self._collect(node.orelse, views, top=top, conditional=True)
                self._collect(node.finalbody, views, top=top, conditional=conditional)
            elif isinstance(node, ast.Match):
                for case in node.cases:
                    self._collect(case.body, views, top=top, conditional=True)
            elif isinstance(
                node, (ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)
            ):
                self._collect(node.body, views, top=top, conditional=True)
                if not isinstance(node, (ast.With, ast.AsyncWith)):
                    self._collect(node.orelse, views, top=top, conditional=True)
            else:
                for scope in scopes:
                    scope.record(
                        node, typing=scope is self.typed, conditional=conditional
                    )


def _literal_exports(value: ast.expr | None) -> set[str] | None:
    """A computed __all__ can export more names than its literal entries."""
    if isinstance(value, (ast.List, ast.Tuple)) and all(
        isinstance(item, ast.Constant) and isinstance(item.value, str)
        for item in value.elts
    ):
        return _strings(value.elts)
    return None


def _provides(
    facts: Mapping[str, _Facts],
    path: str,
    name: str,
    *,
    typing: bool,
    allow_dynamic: bool,
) -> bool:
    """Follow star re-exports, respecting literal __all__ and public names."""
    pending = [path]
    seen: set[str] = set()
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        info = facts[current]
        scope = info.typed if typing else info.runtime
        if name in scope.bindings:
            return True
        if allow_dynamic:
            if scope.external_star:
                return True
            if (
                not info.facade
                and "__getattr__" in scope.bindings
                and (current == path or "__all__" in scope.bindings)
            ):
                return True
        for provider in scope.stars:
            source = facts[provider].typed if typing else facts[provider].runtime
            if source.exported(name, allow_dynamic=allow_dynamic):
                pending.append(provider)
    return False


def _strings(values: Iterable[ast.expr | None]) -> set[str]:
    return {
        node.value
        for node in values
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


def _read(path: str, content: str, module: Module, *, edited: bool) -> _Facts:
    """Collect direct imports and the writer's implicit references together."""
    try:
        tree = ast.parse(content, filename=path)
        if edited:
            compile(tree, path, "exec", dont_inherit=True)
    except (SyntaxError, ValueError) as error:
        if not edited:
            # text_file also accepts templates that aren't Python on this host.
            return _Facts(stub=path.endswith(".pyi"))
        raise CodegenError(f"Invalid Python in {path!r}: {error}") from error
    facts = _Facts(stub=path.endswith(".pyi"))
    facts.collect(tree.body, typing=module.type_only)
    if module.rewritten:
        # Do not mutate the manifest while validating a snapshot.
        module = _rebuild(module.name, tree, facts.runtime.bindings)
    facts.facade = bool(module.lazy_exports)
    for scope in (facts.runtime, facts.typed):
        scope.bindings.update(module.provides, module.lazy_exports)
    for target, name in module.required:
        facts.references.append(_Reference(target, name, False, declared=True))
    for name, target in module.lazy_exports.items():
        facts.references.append(_Reference(target, name, False, lazy=True))
    return facts


def _rebuild(name: str, tree: ast.Module, bindings: set[str]) -> Module:
    """Recover the generator's implicit uses after a raw rewrite or restoration."""
    links = Module(name)
    if "__getattr__" in bindings:
        if "_registry" in bindings:
            _read_registry(tree, links)
        else:
            links.lazy_exports = _lazy_exports(tree)
    # The client passes operation constants to dispatch by module attribute.
    aliases: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for item in node.names:
                if item.name == "models":
                    prefix = "." * node.level + (
                        f"{node.module}." if node.module else ""
                    )
                    aliases[item.asname or item.name] = prefix + item.name
    if aliases:
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr
                in {"_select_input", "_invoke", "_prepare_call", "_build_input"}
            ):
                continue
            for arg in node.args[:2]:
                if isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name):
                    target = aliases.get(arg.value.id)
                    if target:
                        links.required.add((target, arg.attr))
    return links


def _read_registry(tree: ast.Module, links: Module) -> None:
    """Follow literal operation keys and schema names in the models registry."""
    operations: dict[str, str] = {}
    index: dict[str, str] = {}
    renames: dict[str, str] = {}
    for node in tree.body:
        match node:
            case ast.Assign(
                targets=[
                    ast.Subscript(
                        value=ast.Name(id="_operation_data"),
                        slice=ast.Constant(value=str(key)),
                    )
                ],
                value=ast.Tuple(elts=[ast.Constant(value=str(schema)), *_]),
            ):
                operations[key] = schema
            case ast.Delete(
                targets=[
                    ast.Subscript(
                        value=ast.Name(id="_operation_data"),
                        slice=ast.Constant(value=str(key)),
                    )
                ]
            ):
                operations.pop(key, None)
            case ast.Assign(
                targets=[ast.Name(id="_registry")], value=ast.Call() as call
            ):
                for arg in call.keywords:
                    if arg.arg == "index":
                        index = _string_map(arg.value)
                    elif arg.arg == "renames":
                        renames = _string_map(arg.value)
            case _:
                pass
    links.provides.update(operations)
    for name in (*operations.values(), *(index | renames).values()):
        links.required.add(("._private.schemas", name))


def _string_map(node: ast.expr) -> dict[str, str]:
    if not isinstance(node, ast.Dict):
        return {}
    return {
        key.value: value.value
        for key, value in zip(node.keys, node.values, strict=True)
        if isinstance(key, ast.Constant)
        and isinstance(key.value, str)
        and isinstance(value, ast.Constant)
        and isinstance(value.value, str)
    }


def _lazy_exports(tree: ast.Module) -> dict[str, str]:
    """Rebuild lazy links from a rewritten package or schema facade."""
    for node in tree.body:
        match node:
            case ast.Assign(
                targets=[ast.Name(id="_EXPORTS")], value=ast.Dict() as data
            ):
                return _string_map(data)
            case ast.AnnAssign(
                target=ast.Name(id="_PARTITION_NAMES"), value=ast.Tuple() as data
            ):
                width = len(str(len(data.elts) - 1))
                return {
                    name: f".schemas_{index:0{width}d}"
                    for index, group in enumerate(data.elts)
                    if isinstance(group, ast.Tuple)
                    for name in _strings(group.elts)
                }
            case _:
                pass
    return {}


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
