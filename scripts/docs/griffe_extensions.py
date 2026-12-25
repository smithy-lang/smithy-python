# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Griffe extensions that adapt our source code for the API reference.

mkdocstrings reads ``:param:`` fields, but treats the rest of a docstring as
Markdown. ``RstRoles`` turns roles such as ``:py:class:`` into links and
code-block directives into fences. ``QuietAttributes`` drops details of
attributes that don't help a reader.
"""

import json
import re
import textwrap
from pathlib import Path
from typing import Any

from griffe import Attribute, Class, Extension, Module, Object

_ROLE = re.compile(r":(?:py:)?(?:class|meth|func|mod|attr|data|exc|var):`([^`]+)`")
_CODE = re.compile(
    r"^(?P<indent>[ ]*)\.\. code-block:: (?P<lang>\w+)\n\n?"
    r"(?P<body>(?:(?P=indent)[ ]+.*\n?|[ ]*\n)+)",
    re.MULTILINE,
)
_SEEALSO = re.compile(r"\.\. seealso:: ")


class RstRoles(Extension):
    """Rewrite reStructuredText markup in docstrings."""

    def __init__(self, documented: str) -> None:
        """:param documented: A JSON file of the names each module's page documents."""
        super().__init__()
        self._modules: dict[str, list[str]] = {}
        self._names: dict[str, list[str]] = {}
        for module, names in json.loads(Path(documented).read_text()).items():
            self._modules[module] = list(names)
            for name in names:
                self._names.setdefault(name, []).append(module)

    def on_package(self, *, pkg: Module, **kwargs: Any) -> None:
        """Rewrite the docstring of a package, which on_object doesn't visit."""
        self.on_object(obj=pkg)

    def on_object(self, *, obj: Object, **kwargs: Any) -> None:
        """Rewrite the object's docstring."""
        if obj.docstring is None:
            return
        text = _CODE.sub(_fence, obj.docstring.value)
        text = _SEEALSO.sub("See also: ", text)
        module = obj.module.path
        obj.docstring.value = _ROLE.sub(lambda m: self._link(m[1], module), text)

    def _link(self, target: str, module: str) -> str:
        """A link to a public object, or its name as code if it isn't one."""
        label = target.lstrip("~.")
        if target.startswith("~"):
            label = label.rpartition(".")[2]
        path = self._resolve(target.lstrip("~."), module)
        return f"[`{label}`][{path}]" if path else f"`{label}`"

    def _resolve(self, target: str, module: str) -> str | None:
        if target in self._modules:
            return target if self._modules[target] else None
        # Split "a.b.Class.member" at the class, which starts with a capital.
        match = re.match(r"(?:(.+?)\.)?([A-Z]\w*)((?:\.\w+)*)$", target)
        if match is None:
            qualifier, _, name = target.rpartition(".")
            member = ""
        else:
            qualifier, name, member = match[1] or "", match[2], match[3]
        candidates = [
            m
            for m in self._names.get(name, [])
            if not qualifier or m == qualifier or m.endswith(f".{qualifier}")
        ]
        if module in candidates:
            candidates = [module]
        root = module.partition(".")[0]
        if len(candidates) > 1:
            local = [m for m in candidates if m.partition(".")[0] == root]
            candidates = local or candidates
        return f"{candidates[0]}.{name}{member}" if len(candidates) == 1 else None


class QuietAttributes(Extension):
    """Hide where attributes are set, and values that only repeat a parameter."""

    _LABELS = ("class-attribute", "instance-attribute", "module-attribute")

    def on_object(self, *, obj: Object, **kwargs: Any) -> None:
        """Adapt the object if it's an attribute."""
        if not isinstance(obj, Attribute):
            return
        if isinstance(obj.parent, Class) and _set_in_method(obj, obj.parent):
            obj.value = None
        obj.labels.difference_update(self._LABELS)


def _set_in_method(attribute: Attribute, cls: Class) -> bool:
    line = attribute.lineno
    return line is not None and any(
        method.lineno is not None
        and method.endlineno is not None
        and method.lineno <= line <= method.endlineno
        for method in cls.functions.values()
        if not method.is_alias
    )


def _fence(match: re.Match[str]) -> str:
    indent = match["indent"]
    body = textwrap.dedent(match["body"]).strip("\n")
    block = f"```{match['lang']}\n{body}\n```"
    return textwrap.indent(block, indent) + "\n\n"
