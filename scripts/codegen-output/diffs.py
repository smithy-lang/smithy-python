# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The protocol-test projections, their Python output, and its diff from Java's.

The protocol-test Smithy build runs the Python generator on each projection's
model. make generate-protocol-tests copies the output to codegen-output.
make codegen-java-python-diff also builds the Java generator's output into
codegen-output-java, which git ignores. codegen-output-diff keeps the unified
diff hunks, from Java to Python, of each file that differs between the two.
"""

import argparse
import difflib
import hashlib
import json
import shutil
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NamedTuple

_ROOT = Path(__file__).resolve().parents[2]
_BUILD = _ROOT / "codegen/protocol-test"
JAVA = _ROOT / "codegen-output-java"
OUTPUT = _ROOT / "codegen-output"
_DIFFS = _ROOT / "codegen-output-diff"
_ARTIFACTS = {"run::python-client": "client", "run::python-types": "types"}
_NO_NEWLINE = "\\ No newline at end of file\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "manifests",
        help="Update the manifests of codegen-output to its formatted files.",
    )
    commands.add_parser(
        "diff", help="Update codegen-output-diff from codegen-output-java."
    )
    command = parser.parse_args().command
    if command == "manifests":
        _refresh_manifests(OUTPUT)
    else:
        _write_diffs()


class Projection(NamedTuple):
    """A projection of the protocol-test build, as the Python generator runs it."""

    name: str
    artifact: str
    service: str
    package: str
    version: str

    @property
    def model(self) -> Path:
        """The JSON AST the Smithy build assembled for the projection."""
        return (
            _BUILD
            / "build/smithyprojections/protocol-test"
            / self.name
            / "model/model.json"
        )

    @property
    def output(self) -> Path:
        return OUTPUT / self.name


def projections() -> dict[str, Projection]:
    """The projections of the protocol-test build, by name."""
    build: dict[str, Any] = json.loads((_BUILD / "smithy-build.json").read_text())
    result: dict[str, Projection] = {}
    for name, projection in build["projections"].items():
        ((plugin, settings),) = (
            (plugin, settings)
            for plugin, settings in projection["plugins"].items()
            if plugin in _ARTIFACTS
        )
        command: list[str] = settings["command"]
        result[name] = Projection(
            name=name,
            artifact=_ARTIFACTS[plugin],
            service=_option(command, "--service"),
            package=_option(command, "--package"),
            version=_option(command, "--package-version"),
        )
    return result


def diffs(java: dict[str, bytes], python: dict[str, bytes]) -> dict[str, str]:
    """The unified diff hunks for each path whose content differs between the trees."""
    result: dict[str, str] = {}
    for path in sorted(java.keys() | python.keys()):
        before, after = java.get(path), python.get(path)
        if before == after:
            continue
        lines = difflib.unified_diff(_lines(before), _lines(after))
        # The diff file's path names the file, so the ---/+++ header is left out.
        next(lines, None)
        next(lines, None)
        result[path] = "".join(_mark_missing_newlines(lines))
    return result


def _option(command: list[str], flag: str) -> str:
    return command[command.index(flag) + 1]


def _write_diffs() -> None:
    expected = diffs(_files(JAVA), _files(OUTPUT))
    if _DIFFS.exists():
        shutil.rmtree(_DIFFS)
    for path, content in expected.items():
        target = _DIFFS / f"{path}.diff"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    sys.stdout.write(f"Wrote {len(expected)} diff file(s) to {_DIFFS.name}.\n")


def _lines(content: bytes | None) -> list[str]:
    return [] if content is None else content.decode().splitlines(keepends=True)


def _mark_missing_newlines(lines: Iterator[str]) -> Iterator[str]:
    for line in lines:
        if line.endswith("\n"):
            yield line
        else:
            yield line + "\n" + _NO_NEWLINE


def _files(root: Path) -> dict[str, bytes]:
    if not root.exists():
        return {}
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
        and not any(
            part.startswith(".") or part == "__pycache__"
            for part in path.relative_to(root).parts[:-1]
        )
        and path.suffix != ".pyc"
    }


def _refresh_manifests(output: Path) -> None:
    # Ruff formats the output after generation, which changes the file hashes.
    for projection in sorted(output.iterdir()):
        manifest = projection / ".smithy-python-manifest.json"
        if not manifest.exists():
            continue
        files = {
            path: hashlib.sha256(content).hexdigest()
            for path, content in _files(projection).items()
            if path != manifest.name
        }
        manifest.write_text(
            json.dumps({"version": 1, "files": files}, indent=2, sort_keys=True) + "\n"
        )


if __name__ == "__main__":
    main()
