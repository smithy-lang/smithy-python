# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Record how the Python generator's output differs from the Java generator's.

The protocol-test Smithy build runs both generators on each projection's model.
make generate-protocol-tests copies their output to codegen-output and
codegen-output-python. codegen-output-py keeps a unified diff for each file
that differs between the two.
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
JAVA = _ROOT / "codegen-output"
OUTPUT = _ROOT / "codegen-output-python"
_DIFFS = _ROOT / "codegen-output-py"
_ARTIFACTS = {"python-client-codegen": "client", "python-type-codegen": "types"}
_NO_NEWLINE = "\\ No newline at end of file\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Check the diffs without updating them."
    )
    args = parser.parse_args()

    if not args.check:
        _refresh_manifests(OUTPUT)
    expected = diffs(_files(JAVA), _files(OUTPUT))
    actual = {
        path.removesuffix(".diff"): content.decode()
        for path, content in _files(_DIFFS).items()
    }
    changed = sorted(
        path
        for path in expected.keys() | actual.keys()
        if expected.get(path) != actual.get(path)
    )
    if args.check:
        if changed:
            sys.stderr.write(
                "codegen-output-py differs from the generated output:\n"
                + "\n".join(changed)
                + "\nRun make generate-protocol-tests to update the diffs.\n"
            )
            raise SystemExit(1)
        sys.stdout.write("codegen-output-py is up to date.\n")
    elif changed:
        if _DIFFS.exists():
            shutil.rmtree(_DIFFS)
        for path, content in expected.items():
            target = _DIFFS / f"{path}.diff"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        sys.stdout.write(f"Updated {len(changed)} diff file(s).\n")
    else:
        sys.stdout.write("codegen-output-py is up to date; no files changed.\n")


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
        result[name] = Projection(
            name=name,
            artifact=_ARTIFACTS[plugin],
            service=settings["service"],
            package=settings["module"],
            version=settings["moduleVersion"],
        )
    return result


def diffs(java: dict[str, bytes], python: dict[str, bytes]) -> dict[str, str]:
    """A unified diff for each path whose content differs between the trees."""
    result: dict[str, str] = {}
    for path in sorted(java.keys() | python.keys()):
        before, after = java.get(path), python.get(path)
        if before == after:
            continue
        lines = difflib.unified_diff(
            _lines(before),
            _lines(after),
            fromfile=f"a/{path}" if before is not None else "/dev/null",
            tofile=f"b/{path}" if after is not None else "/dev/null",
        )
        result[path] = "".join(_mark_missing_newlines(lines))
    return result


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
