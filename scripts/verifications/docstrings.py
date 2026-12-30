#!/usr/bin/env python
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Ensures public classes, functions, methods and constants have docstrings.

Docstrings are the API reference customers read in their editor and in the
generated docs; an undocumented public symbol is a blank page there. Internal
symbols (underscore-prefixed, dunders, or anything in an underscore-prefixed
module) are exempt, since nobody outside the package reads them. Classes,
functions and methods are checked with ruff's pydocstyle rules. A method that
overrides a documented one is exempt, since editors and the generated docs show
the inherited docstring (`inspect.getdoc`) for it. Module-level
constants carry an attribute docstring (a string literal right after the
assignment), which no ruff rule checks, so that part is an AST pass.

Docstrings use Google style sections and Markdown, which the API reference renders.
An AST pass flags the reStructuredText markup that it would show as plain text:
field lists such as `:param:`, roles such as `:class:`, directives, and double
backtick literals.
"""

import ast
import importlib
import inspect
import re
import sys
from pathlib import Path

from _common import ROOT, Finding, main, packages, run, runtime_modules

_SELECT = "D101,D102,D103,D106"
_CONSTANT = re.compile(r"^[A-Z][A-Z0-9_]*$")
_LOCATION = re.compile(r"^(?P<path>[^:]+):(?P<line>\d+):\d+: (?P<code>D\d+) ")
_RST = {
    "field list; use an Args, Returns, or Raises section": re.compile(
        r"^\s*:(?:param|parameter|arg|argument|key|keyword|type|returns?|rtype|"
        r"raises?|except|exception|yields?|ytype|ivar|cvar|var|vartype)\b[^:\n]*:",
        re.MULTILINE,
    ),
    # Any role, such as :class: or :rfc:, with or without a domain such as :py:.
    "role; use a Markdown link or code": re.compile(r":(?:\w+:)?[\w-]+:`"),
    "directive; use Markdown": re.compile(r"^\s*\.\. ?[\w-]+::", re.MULTILINE),
    # Markdown keeps double backticks for code that contains a backtick.
    "double backtick literal; use single backticks": re.compile(
        r"(?<!`)``(?!`)[^`\n]+``(?!`)"
    ),
}


def check() -> list[Finding]:
    return [
        *(f for f in _ruff_findings() if not _inherits_docstring(f)),
        *_constant_findings(),
        *_markup_findings(),
    ]


def _ruff_findings() -> list[Finding]:
    ruff = str(Path(sys.executable).parent / "ruff")
    proc = run(
        [
            ruff,
            "check",
            "--config",
            str(ROOT / "pyproject.toml"),
            "--select",
            _SELECT,
            "--output-format",
            "concise",
            "--no-cache",
            *(str(p.src) for p in packages()),
        ]
    )
    return [
        Finding(line)
        for line in proc.stdout.splitlines()
        if line.startswith(("/", "packages/"))
    ]


def _inherits_docstring(finding: Finding) -> bool:
    """Whether a D102 method overrides one whose docstring editors and docs show."""
    match = _LOCATION.match(finding.message)
    if match is None or match["code"] != "D102":
        return False
    path = (ROOT / match["path"]).resolve()
    module = next((m for m in runtime_modules() if m.path.resolve() == path), None)
    if module is None:
        return False
    qualname = _method_qualname(module.tree, int(match["line"]))
    if qualname is None:
        return False
    for package in packages():
        if str(package.src) not in sys.path:
            sys.path.insert(0, str(package.src))
    try:
        obj: object = importlib.import_module(module.name)
        for part in qualname:
            obj = getattr(obj, part)
    except Exception:  # noqa: BLE001
        return False
    return inspect.getdoc(obj) is not None


def _method_qualname(tree: ast.Module, line: int) -> list[str] | None:
    def walk(body: list[ast.stmt], prefix: list[str]) -> list[str] | None:
        for node in body:
            if isinstance(node, ast.ClassDef):
                if (found := walk(node.body, [*prefix, node.name])) is not None:
                    return found
            elif (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.lineno == line
                and prefix
            ):
                return [*prefix, node.name]
        return None

    return walk(tree.body, [])


def _constant_findings() -> list[Finding]:
    findings: list[Finding] = []
    for module in runtime_modules():
        if not module.public:
            continue
        body = module.tree.body
        for index, node in enumerate(body):
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = node.targets[0]
            elif isinstance(node, ast.AnnAssign):
                target = node.target
            else:
                continue
            if not isinstance(target, ast.Name) or not _CONSTANT.match(target.id):
                continue
            following = body[index + 1] if index + 1 < len(body) else None
            documented = (
                isinstance(following, ast.Expr)
                and isinstance(following.value, ast.Constant)
                and isinstance(following.value.value, str)
            )
            if not documented:
                findings.append(
                    Finding(
                        f"public constant {target.id} has no docstring",
                        module.path,
                        node.lineno,
                    )
                )
    return findings


def _markup_findings() -> list[Finding]:
    """Docstrings that use reStructuredText instead of Google style and Markdown."""
    findings: list[Finding] = []
    for module in runtime_modules():
        for node in ast.walk(module.tree):
            if not (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                continue
            text = node.value.value
            for kind, pattern in _RST.items():
                for match in pattern.finditer(text):
                    line = node.lineno + text.count("\n", 0, match.start())
                    findings.append(
                        Finding(
                            f"docstring uses a reStructuredText {kind}",
                            module.path,
                            line,
                        )
                    )
    return findings


if __name__ == "__main__":
    main("docstrings", check)
