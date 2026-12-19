# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import tomllib
from dataclasses import replace
from pathlib import Path

import pytest
from smithy_python import _client_emitter
from smithy_python._types_plan import TypesPlan
from smithy_python.clients import ClientGenerator
from smithy_python.dependencies import HATCHLING, SMITHY_HTTP, Dependency, DependencySet
from smithy_python.exceptions import CodegenError
from smithy_python.generation import ClientSettings, TypesSettings
from smithy_python.model import load_model
from smithy_python.symbols import TypeReference
from smithy_python.types import TypesGenerator
from smithy_python.writer import PythonWriter

_MODEL = load_model(
    {
        "smithy": "2.0",
        "shapes": {
            "example#Demo": {
                "type": "service",
                "traits": {
                    "smithy.protocols#rpcv2Cbor": {},
                    "smithy.api#documentation": "About the service.",
                },
            },
        },
    }
)


def test_client_metadata_includes_dependencies_from_root_exports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    context = generator.context()
    root = context.files.python_module("src/example/__init__.py", "example")
    write_exports = _client_emitter._write_exports  # pyright: ignore[reportPrivateUsage]

    def export_version(writer: PythonWriter, exports: dict[str, str]) -> None:
        write_exports(writer, exports)
        if writer is root:
            dependency = Dependency("example-sdk", ">=1", "runtime")
            version = TypeReference(
                "version", "example_sdk", dependencies=(dependency,)
            )
            writer.line("sdk_version = ", version)

    monkeypatch.setattr(_client_emitter, "_write_exports", export_version)
    generator.generate(context)
    files = context.files.render()

    assert "from example_sdk import version" in files["src/example/__init__.py"]
    project = tomllib.loads(files["pyproject.toml"])["project"]
    assert "example-sdk>=1" in project["dependencies"]


def test_config_modules_request_their_own_transport_and_share_the_codec() -> None:
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    context = generator.context()
    generator.generate(context)
    requirements = context.dependencies.for_source

    sync = replace(SMITHY_HTTP, extras=("cbor", "urllib3"))
    aio = replace(SMITHY_HTTP, extras=("aiohttp", "cbor"))
    assert sync in requirements("src/example/config.py")
    assert aio in requirements("src/example/aio/config.py")
    assert requirements("pyproject.toml") == (HATCHLING,)
    assert requirements(None) == ()


def test_client_metadata_tracks_late_references_per_snapshot(tmp_path: Path) -> None:
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    dependencies = DependencySet()
    context = generator.context(dependencies)
    generator.generate(context)
    files = context.files
    before = files.render()
    assert (
        "awscrt"
        in tomllib.loads(before["pyproject.toml"])["project"]["optional-dependencies"]
    )

    path = "src/example/transport.py"
    writer = files.python_module(path, "example.transport")
    crt = replace(SMITHY_HTTP, extras=("awscrt",))
    transport = TypeReference(
        "AWSCRTHTTPClient", "smithy_http.aio.crt", dependencies=(crt,)
    )
    writer.final_line("clients: ", TypeReference("list", "builtins", (transport,)))
    assert dependencies.for_source(path) == (crt,)
    after = files.render()
    project = tomllib.loads(after["pyproject.toml"])["project"]
    assert "optional-dependencies" not in project
    assert (
        f"smithy-http[aiohttp, awscrt, cbor, urllib3]{crt.specifier}"
        in project["dependencies"]
    )
    assert "from smithy_http.aio.crt import AWSCRTHTTPClient" in after[path]
    assert files.render() == after

    before.write_to(tmp_path)
    assert not (tmp_path / path).exists()
    assert (tmp_path / "pyproject.toml").read_text() == before["pyproject.toml"]


def test_claimed_project_file_does_not_register_the_build_backend() -> None:
    plan = TypesPlan.from_model(_MODEL, TypesSettings("example", "1", None))
    context = plan.context()
    context.files.text_file("pyproject.toml", "")
    with pytest.raises(CodegenError, match="already claimed"):
        TypesGenerator().generate(context)
    assert HATCHLING not in context.dependencies


def test_types_metadata_includes_late_package_and_text_file_requirements() -> None:
    plan = TypesPlan.from_model(_MODEL, TypesSettings("example", "1", None))
    context = plan.context()
    TypesGenerator().generate(context)
    with pytest.raises(CodegenError, match="already claimed"):
        context.files.text_file("pyproject.toml", "")
    context.dependencies.add(Dependency("builder", ">=1", "build"))
    context.dependencies.add(Dependency("sphinx", ">=8", "docs"))
    context.files.text_file(
        "tests/test_extra.py",
        "import pytest\n",
        dependencies=(Dependency("pytest", ">=9", "test"),),
    )
    project = tomllib.loads(context.files.render()["pyproject.toml"])
    assert project["build-system"]["requires"] == ["builder>=1", HATCHLING.package]
    assert project["dependency-groups"] == {
        "test": ["pytest>=9"],
        "docs": ["sphinx>=8"],
    }
    assert not any(
        req.startswith("smithy-http") for req in project["project"]["dependencies"]
    )


def test_types_readme_uses_service_documentation_only_when_scoped() -> None:
    settings = TypesSettings("example-types", "1", None)
    unscoped = TypesPlan.from_model(_MODEL, settings).render()
    scoped = TypesPlan.from_model(_MODEL, settings, service_id="example#Demo").render()

    header = (
        "<!-- Code generated by smithy-python-codegen DO NOT EDIT. -->\n\n"
        "## Example-types Client\n\n"
    )
    assert unscoped["README.md"] == header + "Python types for example-types\n"
    assert scoped["README.md"] == (
        header + "Python types for Demo\n\n### Documentation\n\nAbout the service.\n"
    )
    assert unscoped["src/example_types/__init__.py"] == (
        "# Code generated by smithy-python-codegen DO NOT EDIT.\n\n"
        "__version__: str = '1'\n"
    )
