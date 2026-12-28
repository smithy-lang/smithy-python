#!/usr/bin/env python
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Builds the documentation site with Zensical.

    build_docs.py                  # Build into site/
    build_docs.py --generate-only  # Write the project without building it
    build_docs.py --serve          # Preview it, and reload on changes

Zensical builds one directory, so this assembles a project in build/docs/ from:

    docs/                 The hand-written pages
    designs/              The design documents, copied to designs/
    packages/*            A page per public module, plus each package's changelog
    zensical.template.toml, beside this script
    overrides/            The landing page's template, also beside this script

The public modules and names come from the scripts/api-snapshot files, which CI
keeps current, so a new public module gets a page without any change here. A name
that a module re-exports from a private one is documented on the public page. If it
has its own public page, the re-exporting page links to it.
"""

import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
import threading
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(__file__).with_name("zensical.template.toml")
OVERRIDES = Path(__file__).with_name("overrides")
EXTENSIONS = Path(__file__).with_name("griffe_extensions.py")
SNAPSHOT = ROOT / "scripts" / "api-snapshot"
PROJECT = ROOT / "build" / "docs"
PAGES = PROJECT / "docs"
# The names each page documents, for griffe_extensions.py to link to.
DOCUMENTED = PROJECT / "documented.json"
SITE = ROOT / "site"
# The zensical command installed alongside this Python.
ZENSICAL = Path(sys.executable).with_name("zensical")
REPO_URL = "https://github.com/smithy-lang/smithy-python/blob/develop"

# The packages in reading order, under the sidebar's headings, with what each holds.
PACKAGE_GROUPS = {
    "Code generation": {"smithy-python": "Code generator for clients and types"},
    "Runtime": {
        "smithy-core": "Core interfaces, retries, auth, and interceptors",
        "smithy-http": "HTTP clients, bindings, and protocols",
    },
    "Formats": {
        "smithy-json": "JSON serialization",
        "smithy-cbor": "CBOR serialization",
        "smithy-xml": "XML serialization",
    },
    "AWS": {
        "smithy-aws-core": "AWS credentials, config, endpoints, and protocols",
        "smithy-aws-event-stream": "Amazon Event Stream support",
        "smithy-aws-checksums": "Native checksum algorithms",
        "aws-sdk-signers": "Standalone AWS request signers",
    },
    "Testing": {"smithy-test": "Test helpers for generated clients"},
}

type Nav = list[str | dict[str, "str | Nav"]]


@dataclass(frozen=True)
class Module:
    """A public module and the names it defines."""

    name: str
    names: tuple[str, ...]
    """The names its page documents, in source order."""

    exports: tuple[str, ...]
    """The full paths of names it re-exports from other public modules."""

    summary: str

    @property
    def label(self) -> str:
        """The module's name within its package."""
        return self.name.partition(".")[2] or self.name


@dataclass(frozen=True)
class Package:
    """A distribution under packages/ and its public modules."""

    name: str
    version: str
    description: str
    modules: tuple[Module, ...]

    @property
    def url(self) -> str:
        """The package's directory under docs/."""
        return f"reference/{self.name}"


def main() -> int:
    """Run the command and return its exit code."""
    parser = argparse.ArgumentParser(description="Build the documentation site.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generate-only", action="store_true")
    mode.add_argument("--serve", action="store_true")
    parser.add_argument(
        "--site-url", default="", help="the address the site will be served from"
    )
    args = parser.parse_args()

    shutil.rmtree(PROJECT, ignore_errors=True)
    generate(args.site_url)
    if args.generate_only:
        return 0
    if args.serve:
        threading.Thread(target=_regenerate_on_change, daemon=True).start()
        # Not the default port, which the docs' example server uses.
        return subprocess.call(
            [ZENSICAL, "serve", "--dev-addr", "localhost:8080"], cwd=PROJECT
        )

    # --clean: the cache doesn't notice changes to the Python sources.
    code = subprocess.call([ZENSICAL, "build", "--clean", "--strict"], cwd=PROJECT)
    if code == 0:
        shutil.rmtree(SITE, ignore_errors=True)
        shutil.move(PROJECT / "site", SITE)
    return code


def generate(site_url: str = "") -> None:
    """Write the Zensical project, leaving files that haven't changed alone."""
    for source in sorted((ROOT / "docs").rglob("*")):
        if source.is_file() and source.name != ".DS_Store":
            _write(PAGES / source.relative_to(ROOT / "docs"), source.read_bytes())
    for source in sorted((ROOT / "designs").rglob("*.md")):
        _write(PAGES / source.relative_to(ROOT), source.read_bytes())

    api = json.loads((SNAPSHOT / "api.json").read_text())
    for module, names in json.loads((SNAPSHOT / "api-rex.json").read_text()).items():
        exports = {n: kind for n, kind in names.items() if kind != "rex-module"}
        api[module] = api.get(module, {}) | exports
    groups = {
        title: [_load_package(*package, api) for package in packages.items()]
        for title, packages in PACKAGE_GROUPS.items()
    }
    documented = {name for names in PACKAGE_GROUPS.values() for name in names}
    if missing := {p.name for p in (ROOT / "packages").iterdir()} - documented:
        raise SystemExit(f"Add to PACKAGE_GROUPS: {', '.join(sorted(missing))}")

    packages = [package for group in groups.values() for package in group]
    known = {module.name for package in packages for module in package.modules}
    names = {m.name: m.names for package in packages for m in package.modules}
    _write(DOCUMENTED, json.dumps(names))
    for package in packages:
        _write_package(package, known)
    _write(PAGES / "reference/index.md", _reference_index(groups))
    _write(PROJECT / "zensical.toml", _config(groups, site_url))


def _load_package(
    name: str, description: str, api: dict[str, dict[str, str]]
) -> Package:
    root = ROOT / "packages" / name
    import_name = name.replace("-", "_")
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    init = (root / "src" / import_name / "__init__.py").read_text()
    version = project.get("version") or re.search(
        r'^__version__\b.*?= "(.+?)"', init, re.MULTILINE
    )
    modules = [
        _load_module(root / "src", module, api)
        for module, names in sorted(api.items())
        if names and module.partition(".")[0] == import_name
    ]
    return Package(
        name=name,
        version=version if isinstance(version, str) else version[1] if version else "",
        description=description,
        modules=tuple(m for m in modules if m.names or m.exports),
    )


def _load_module(src: Path, name: str, api: dict[str, dict[str, str]]) -> Module:
    """Read a module's summary, and sort its public names by where they're defined."""
    tree = _parse(src, name)
    docstring = ast.get_docstring(tree) or ""
    summary = " ".join(docstring.partition("\n\n")[0].split())
    exported = _all(tree)
    documented: list[str] = []
    exports: list[str] = []
    for public in _source_order(tree, set(api[name])):
        is_export = api[name][public].startswith("rex-")
        if is_export and public not in exported:
            continue
        home = _public_home(src, name, public, api) if is_export else None
        if home:
            exports.append(home)
        else:
            documented.append(public)
    return Module(
        name=name,
        names=tuple(documented),
        exports=tuple(exports),
        summary=re.sub(r":[\w:]+:`~?\.?([^`]+)`", r"`\1`", summary),
    )


def _parse(src: Path, module: str) -> ast.Module:
    path = src / module.replace(".", "/")
    path = path / "__init__.py" if path.is_dir() else path.with_suffix(".py")
    return ast.parse(path.read_text()) if path.is_file() else ast.Module([], [])


def _all(tree: ast.Module) -> set[str]:
    """The names in a module's __all__."""
    for node in tree.body:
        match node:
            case (
                ast.Assign(targets=[ast.Name("__all__")], value=value)
                | ast.AnnAssign(target=ast.Name("__all__"), value=ast.expr() as value)
            ):
                return set(ast.literal_eval(value))
            case _:
                pass
    return set()


def _source_order(tree: ast.Module, names: set[str]) -> list[str]:
    order: dict[str, None] = {}
    for node in ast.walk(tree):
        match node:
            case ast.ClassDef() | ast.FunctionDef() | ast.AsyncFunctionDef():
                order.setdefault(node.name)
            case ast.Name(ctx=ast.Store()):
                order.setdefault(node.id)
            case _:
                pass
    return [*(n for n in order if n in names), *sorted(names - order.keys())]


def _public_home(
    src: Path, module: str, name: str, api: dict[str, dict[str, str]]
) -> str | None:
    """The full path of the public definition a re-export refers to, if it has one."""
    is_package = (src / module.replace(".", "/")).is_dir()
    for node in ast.walk(_parse(src, module)):
        if not isinstance(node, ast.ImportFrom):
            continue
        for alias in node.names:
            if (alias.asname or alias.name) != name:
                continue
            parts = module.split(".") if node.level else []
            up = node.level - is_package
            origin = ".".join([*parts[: len(parts) - up], *filter(None, [node.module])])
            kind = api.get(origin, {}).get(alias.name)
            if kind and not kind.startswith("rex-"):
                return f"{origin}.{alias.name}"
            origin_src = ROOT / "packages" / origin.partition(".")[0].replace("_", "-")
            return _public_home(origin_src / "src", origin, alias.name, api)
    return None


def _write_package(package: Package, known: set[str]) -> None:
    lines = [
        f"# {package.name}",
        "",
        f"{package.description}.",
        "",
        f'=== "uv"\n\n    ```bash\n    uv add {package.name}\n    ```\n',
        f'=== "pip"\n\n    ```bash\n    pip install {package.name}\n    ```',
        "",
        f"Version {package.version} · [Changelog](changelog.md) · "
        f"[PyPI](https://pypi.org/project/{package.name}/) · "
        f"[Source]({REPO_URL}/packages/{package.name})",
        "",
        "## Modules",
        "",
        "| Module | Contents |",
        "| --- | --- |",
    ]
    for module in package.modules:
        contents = module.summary or _name_list(module)
        lines.append(f"| [`{module.label}`]({module.name}.md) | {contents} |")
        _write(PAGES / package.url / f"{module.name}.md", _module_page(module, known))
    _write(PAGES / package.url / "index.md", "\n".join(lines) + "\n")

    changelog = (ROOT / "packages" / package.name / "CHANGELOG.md").read_text()
    changelog = re.sub(r"\A# .*", f"# {package.name} changelog", changelog)
    _write(PAGES / package.url / "changelog.md", changelog)


def _name_list(module: Module, limit: int = 4) -> str:
    exports = [path.rpartition(".")[2] for path in module.exports]
    names = [f"`{name}`" for name in (*module.names, *exports)]
    more = len(names) - limit
    return ", ".join(names[:limit]) + (f", and {more} more" if more > 0 else "")


def _module_page(module: Module, known: set[str]) -> str:
    package, _, rest = module.name.partition(".")
    lines = ["---", f"title: {module.label}", "---", "", f"# `{module.name}`", ""]
    if rest.startswith("aio."):
        twin, mode = f"{package}.{rest.removeprefix('aio.')}", "sync"
    else:
        twin, mode = f"{package}.aio.{rest}", "async"
    if rest and twin in known:
        lines += [
            f"For the {mode} version, see [`{twin}`]({twin}.md).",
            "{ .module-twin }",
            "",
        ]
    members = ", ".join(module.names)
    lines += [f"::: {module.name}", "    options:", f"      members: [{members}]"]
    if module.exports:
        lines += ["", "## Also exported here", ""]
        lines += [f"- [`{e.rpartition('.')[2]}`][{e}]" for e in module.exports]
    return "\n".join(lines) + "\n"


def _reference_index(groups: dict[str, list[Package]]) -> str:
    lines = [
        "# API reference",
        "",
        "Look up every public class, function, and constant. Generated clients",
        "install the runtime packages they need.",
        "",
        "Modules under `aio` hold the async versions. Any module whose name starts",
        "with an underscore is private and may change without notice.",
    ]
    for title, packages in groups.items():
        lines += ["", f"## {title}", "", "| Package | Description |", "| --- | --- |"]
        lines += [
            f"| [`{p.name}`]({p.name}/index.md) | {p.description} |" for p in packages
        ]
    return "\n".join(lines) + "\n"


def _config(groups: dict[str, list[Package]], site_url: str) -> str:
    nav: Nav = ["reference/index.md"]
    for title, packages in groups.items():
        nav.append({title: [{p.name: _package_nav(p)} for p in packages]})
    values = {
        "$year": str(datetime.now(UTC).year),
        "$reference_nav": _toml(nav),
        # Left out without an address, so no page claims a canonical one.
        "$site_url": f"site_url = {json.dumps(site_url)}" if site_url else "",
        "$python_paths": json.dumps(
            [str(path) for path in sorted((ROOT / "packages").glob("*/src"))]
        ),
        "$griffe_roles": json.dumps(f"{EXTENSIONS}:RstRoles"),
        "$griffe_attributes": json.dumps(f"{EXTENSIONS}:QuietAttributes"),
        "$documented": json.dumps(str(DOCUMENTED)),
        "$overrides": json.dumps(str(OVERRIDES)),
        "$repo_root": json.dumps(str(ROOT)),
    }
    config = TEMPLATE.read_text()
    for name, value in values.items():
        config = config.replace(name, value)
    return config


def _toml(value: "str | Nav | dict[str, str | Nav]") -> str:
    """Write a navigation entry as an inline TOML value."""
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return f"[{', '.join(map(_toml, value))}]"
    items = (f"{json.dumps(key)} = {_toml(item)}" for key, item in value.items())
    return f"{{ {', '.join(items)} }}"


def _package_nav(package: Package) -> Nav:
    """The package's modules, with those that share a subpackage grouped."""
    nav: Nav = [f"{package.url}/index.md"]
    grouped: dict[str, Nav] = {}
    for module in package.modules:
        page = f"{package.url}/{module.name}.md"
        head, _, tail = module.label.partition(".")
        siblings = [m for m in package.modules if m.label.split(".")[0] == head]
        if module.name == package.modules[0].name.partition(".")[0]:
            nav.append({module.name: page})
        elif len(siblings) == 1:
            nav.append({module.label: page})
        else:
            if head not in grouped:
                grouped[head] = []
                nav.append({head: grouped[head]})
            grouped[head].append({tail or head: page})
    nav.append({"Changelog": f"{package.url}/changelog.md"})
    return nav


def _write(path: Path, content: str | bytes) -> None:
    data = content.encode() if isinstance(content, str) else content
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _regenerate_on_change() -> None:
    """Regenerate the project when a hand-written source changes."""
    done = threading.Event()
    seen = _mtimes()
    while not done.wait(1):
        if (current := _mtimes()) != seen:
            seen = current
            generate()


def _mtimes() -> dict[Path, float]:
    sources = [*(ROOT / "docs").rglob("*"), *(ROOT / "designs").rglob("*"), TEMPLATE]
    return {path: path.stat().st_mtime for path in sources if path.is_file()}


if __name__ == "__main__":
    sys.exit(main())
