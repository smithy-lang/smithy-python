# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false

import ast
import json
import re
import tomllib
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

import pytest
from smithy_python import _client_emitter, aws
from smithy_python._types_plan import TypesPlan
from smithy_python.clients import ClientGenerator
from smithy_python.dependencies import HATCHLING, SMITHY_HTTP, Dependency, DependencySet
from smithy_python.exceptions import CodegenError
from smithy_python.files import FileManifest, GeneratedFiles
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


class _Pinned(Dependency):
    def __init__(self, extras: tuple[str, ...] = ()) -> None:
        super().__init__("example-lib", "==1", "runtime", extras)


def test_two_modules_can_share_a_dependency_with_a_custom_constructor() -> None:
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    context = generator.context()
    pinned = _Pinned()
    ref = TypeReference("Value", "example_lib", dependencies=(pinned,))
    for name in ("one", "two"):
        writer = context.files.python_module(
            f"src/example/{name}.py", f"example.{name}"
        )
        writer.line("value: ", ref)
    generator.generate(context)

    project = tomllib.loads(context.files.render()["pyproject.toml"])["project"]
    assert project["dependencies"].count("example-lib==1") == 1
    assert pinned in context.dependencies


def test_custom_dependency_merges_extras_within_and_across_sources() -> None:
    dependencies = DependencySet([_Pinned(), _Pinned(("http",))])
    dependencies.add_all([_Pinned(("json",))], source="client.py")
    assert dependencies.for_source(None) == (
        Dependency("example-lib", "==1", "runtime", ("http",)),
    )
    assert tuple(dependencies) == (
        Dependency("example-lib", "==1", "runtime", ("http", "json")),
    )


def test_add_all_observes_package_and_file_requests() -> None:
    sources: dict[str, set[str | None]] = {}

    class Observed(DependencySet):
        def add_all(
            self, dependencies: Iterable[Dependency], *, source: str | None = None
        ) -> None:
            batch = tuple(dependencies)
            super().add_all(batch, source=source)
            for dependency in batch:
                sources.setdefault(dependency.package, set()).add(source)

    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    context = generator.context(Observed())
    context.dependencies.add(Dependency("sphinx", ">=8", "docs"))
    generator.generate(context)

    assert sources["sphinx"] == {None}
    assert sources["hatchling"] == {"pyproject.toml"}
    assert "src/example/models.py" in sources["smithy-core"]
    assert sources.keys() == {dep.package for dep in context.dependencies}


def test_separate_dependency_sets_isolate_packages_with_the_same_paths() -> None:
    seed = (Dependency("shared", ">=1", "runtime"),)
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    first = generator.context(DependencySet(seed))
    second = generator.context(DependencySet(seed))
    generator.generate(first)
    generator.generate(second)
    extra = replace(SMITHY_HTTP, extras=("awscrt",))
    path = "src/example/config.py"
    second.files.python_module(path, "example.config").add_dependency(extra)

    # Render the first package only after the second has finished registering files.
    for context, needs_crt in ((first, False), (second, True)):
        project = tomllib.loads(context.files.render()["pyproject.toml"])["project"]
        assert "shared>=1" in project["dependencies"]
        assert any("awscrt" in req for req in project["dependencies"]) == needs_crt
        assert (
            any("awscrt" in dep.extras for dep in context.dependencies.for_source(path))
            == needs_crt
        )


def test_client_metadata_includes_dependencies_from_root_exports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    context = generator.context()
    root = context.files.python_module("src/example/__init__.py", "example")
    write_exports = _client_emitter._write_exports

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

    files._remove(path)  # pyright: ignore[reportPrivateUsage]
    assert dependencies.for_source(path) == ()
    assert files.render() == before


@pytest.fixture
def client_files() -> FileManifest:
    generator = ClientGenerator.from_model(_MODEL, ClientSettings("example", "1", None))
    context = generator.context()
    generator.generate(context)
    return context.files


@pytest.mark.parametrize(
    ("path", "extra"),
    [("src/example/config.py", "urllib3"), ("src/example/aio/config.py", "aiohttp")],
)
@pytest.mark.parametrize("edit", ["# Copyright\n{}", "{}\nBUILD_TAG = 'prod'\n"])
def test_config_text_edit_preserves_transport_extras(
    client_files: FileManifest, path: str, extra: str, edit: str
) -> None:
    before = client_files.render()
    assert extra in before["pyproject.toml"]
    client_files._replace_text(path, edit.format(before[path]))  # pyright: ignore[reportPrivateUsage]
    assert client_files.render()["pyproject.toml"] == before["pyproject.toml"]


def test_removed_config_reports_importers_before_publication(
    client_files: FileManifest, tmp_path: Path
) -> None:
    client_files._remove("src/example/config.py")  # pyright: ignore[reportPrivateUsage]

    with pytest.raises(CodegenError) as error:
        client_files.commit(tmp_path)
    message = str(error.value)
    assert "src/example/client.py" in message
    assert "src/example/__init__.py" in message
    assert "example.config" in message
    assert not list(tmp_path.iterdir())


def test_renamed_config_breaks_client_import(client_files: FileManifest) -> None:
    path = "src/example/config.py"
    renamed = re.sub(r"\bConfig\b", "RenamedConfig", client_files.render()[path])
    client_files._replace_text(path, renamed)  # pyright: ignore[reportPrivateUsage]

    with pytest.raises(CodegenError, match=r"src/example/client\.py.*\bConfig\b"):
        client_files.render()


@pytest.fixture
def operation_files() -> FileManifest:
    model = load_model(
        {
            "smithy": "2.0",
            "shapes": {
                "example#Demo": {
                    "type": "service",
                    "traits": {"smithy.protocols#rpcv2Cbor": {}},
                    "operations": [{"target": "example#Ping"}],
                },
                "example#Ping": {"type": "operation"},
            },
        }
    )
    generator = ClientGenerator.from_model(model, ClientSettings("example", "1", None))
    context = generator.context()
    generator.generate(context)
    return context.files


def test_operation_dispatch_needs_the_runtime_model_constant(
    operation_files: FileManifest,
) -> None:
    files = operation_files
    path = "src/example/models.py"
    original = files.render()[path]
    files._replace_text(path, "class ServiceError(Exception): ...")  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(CodegenError, match=r"client\.py.*example\.models\.PING"):
        files.render()

    files._replace_text(path, original)  # pyright: ignore[reportPrivateUsage]
    assert files.render()[path] == original


def test_restoring_generated_text_keeps_dispatch_and_lazy_exports(
    operation_files: FileManifest,
) -> None:
    files = operation_files
    original = files.render()
    for path in ("src/example/models.py", "src/example/__init__.py"):
        requirements = files.dependencies.for_source(path)
        files._remove(path)  # pyright: ignore[reportPrivateUsage]
        files.text_file(path, original[path], dependencies=requirements)
    assert files.render() == original

    files._remove("src/example/client.py")  # pyright: ignore[reportPrivateUsage]
    files.text_file("src/example/client.pyi", "class Demo: ...")
    with pytest.raises(CodegenError, match=r"__init__\.py.*lazy export.*Demo"):
        files.render()


@pytest.mark.parametrize("module", ["models", "client"])
def test_restoring_a_module_with_a_writer_preserves_dispatch_checks(
    operation_files: FileManifest, module: str
) -> None:
    files = operation_files
    original = files.render()
    path = f"src/example/{module}.py"
    requirements = files.dependencies.for_source(path)
    files._remove(path)
    writer = files.python_module(path, f"example.{module}", header=None)
    for requirement in requirements:
        writer.add_dependency(requirement)
    for line in original[path].splitlines():
        writer.line(line)
    assert files.render() == original

    files._replace_text("src/example/models.py", "class ServiceError(Exception): ...")
    with pytest.raises(
        CodegenError, match=r"src/example/client\.py.*example\.models\.PING"
    ):
        files.render()


def test_rewritten_client_checks_its_new_dispatch_name(
    operation_files: FileManifest,
) -> None:
    path = "src/example/client.py"
    source = operation_files.render()[path].replace("_models.PING", "_models.PONG")
    operation_files._replace_text(path, source)  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(CodegenError, match=r"client\.py.*example\.models\.PONG"):
        operation_files.render()


@pytest.mark.parametrize("edit", ["delete", "rename"])
def test_operation_dispatch_checks_registry_keys_after_client_edits(
    operation_files: FileManifest,
    edit: str,
) -> None:
    files = operation_files
    original = files.render()
    for path in ("src/example/client.py", "src/example/aio/client.py"):
        files._replace_text(path, original[path] + "\nBUILD_TAG = 'prod'\n")  # pyright: ignore[reportPrivateUsage]
    files.render()

    # Keep __getattr__ and __all__ intact, but break the actual dispatch table.
    path = "src/example/models.py"
    key = '_operation_data["PING"]'
    if edit == "delete":
        source = original[path] + f"\ndel {key}\n"
    else:
        source = original[path].replace(key, '_operation_data["PONG"]')
    files._replace_text(path, source)  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(CodegenError) as error:
        files.render()
    assert "src/example/client.py -> import example.models.PING" in str(error.value)
    assert "src/example/aio/client.py -> import example.models.PING" in str(error.value)


@pytest.mark.parametrize("name", ["PING", "PING_INPUT"])
def test_models_require_operation_and_shape_schemas(
    operation_files: FileManifest, name: str
) -> None:
    path = "src/example/_private/schemas.py"
    source = operation_files.render()[path].replace(f"{name}:", "RENAMED:")
    operation_files._replace_text(path, source)  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(
        CodegenError, match=rf"models\.py.*example\._private\.schemas\.{name}\b"
    ):
        operation_files.render()


@pytest.mark.parametrize(
    ("entry", "schema"),
    [('_operation_data["PING"] = (', "PING"), ('"PingInput":', "PING_INPUT")],
)
def test_model_lookups_can_be_redirected_with_their_schemas(
    operation_files: FileManifest, entry: str, schema: str
) -> None:
    files = operation_files
    original = files.render()
    models = "src/example/models.py"
    schemas = "src/example/_private/schemas.py"
    # Change only the lookup string, keeping the model or operation name.
    before, after = original[models].split(entry)
    lookup = before + entry + after.replace(f'"{schema}"', '"RENAMED"', 1)
    files._replace_text(models, lookup)  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(
        CodegenError, match=r"models\.py.*example\._private\.schemas\.RENAMED"
    ):
        files.render()

    redirected = re.sub(rf"\b{schema}\b", "RENAMED", original[schemas])
    files._replace_text(schemas, redirected)  # pyright: ignore[reportPrivateUsage]
    assert files.render()[models] == lookup


def test_standalone_models_require_unpartitioned_schema() -> None:
    model = load_model(
        {"smithy": "2.0", "shapes": {"demo#Book": {"type": "structure"}}}
    )
    context = TypesPlan.from_model(model, TypesSettings("demo", "1", None)).context()
    TypesGenerator().generate(context)
    files = context.files
    files._replace_text("src/demo/_private/schemas.py", "")  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(
        CodegenError, match=r"models\.py.*demo\._private\.schemas\.BOOK"
    ):
        files.render()


@pytest.mark.parametrize("edit_initializer", [False, True])
def test_stub_cannot_supply_a_lazy_client_export(
    client_files: FileManifest, edit_initializer: bool
) -> None:
    if edit_initializer:
        path = "src/example/__init__.py"
        source = client_files.render()[path] + "\nBUILD_TAG = 'prod'\n"
        client_files._replace_text(path, source)  # pyright: ignore[reportPrivateUsage]
    client_files._remove("src/example/client.py")  # pyright: ignore[reportPrivateUsage]
    stub = client_files.python_module("src/example/client.pyi", "example.client")
    stub.line("class Demo: ...")

    with pytest.raises(
        CodegenError, match=r"src/example/__init__\.py.*lazy export.*Demo"
    ):
        client_files.render()


def test_types_package_checks_schema_and_stub_partition_references() -> None:
    model = load_model(
        {
            "smithy": "2.0",
            "shapes": {
                f"demo#{name}": {"type": "structure"} for name in ("One", "Two")
            },
        }
    )
    settings = TypesSettings(
        "demo", "1", None, schema_partition_size=1, stub_partition_size=1
    )
    context = TypesPlan.from_model(model, settings).context()
    TypesGenerator().generate(context)
    files = context.files
    facade = "src/demo/_private/schemas.py"
    files._replace_text(facade, "# Header\n" + files.render()[facade])  # pyright: ignore[reportPrivateUsage]
    files._remove("src/demo/_private/schemas_0.py")  # pyright: ignore[reportPrivateUsage]
    files._remove("src/demo/_private/models_0.pyi")  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(CodegenError) as error:
        files.render()
    assert "schemas.py -> lazy export demo._private.schemas_0.ONE" in str(error.value)
    assert "models.pyi -> import demo._private.models_0.One" in str(error.value)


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


def _render_import_fixture(kind: str) -> GeneratedFiles:
    model = json.loads(
        (Path(__file__).parent / "model/fixtures/mini.json").read_bytes()
    )
    if kind == "types":
        settings = TypesSettings("acme.mini", "1", None)
        return TypesPlan.from_model(load_model(model), settings).render()

    xml = kind == "aws-xml"
    protocol = "aws.protocols#restXml" if xml else "smithy.protocols#rpcv2Cbor"
    shapes = model["shapes"]
    traits = shapes["example.mini#Mini"]["traits"]
    traits[protocol] = {}
    if xml:
        traits["aws.api#service"] = {"sdkId": "Mini"}
        traits["aws.auth#sigv4"] = {"name": "mini"}
    case = {
        "id": "GetThing",
        "protocol": protocol,
        "method": "POST",
        "uri": "/",
        "body": "<Item/>" if xml else "oA==",
        "bodyMediaType": "application/xml" if xml else "application/cbor",
    }
    shapes["example.mini#GetThing"]["traits"] = {"smithy.test#httpRequestTests": [case]}
    shapes["example.mini#Events"] = {
        "type": "union",
        "traits": {"smithy.api#streaming": {}},
        "members": {"item": {"target": "example.mini#Thing"}},
    }
    shapes["example.mini#GetThingOutput"]["members"] = {
        "events": {"target": "example.mini#Events"}
    }
    return ClientGenerator.from_model(
        load_model(model),
        ClientSettings("acme.mini", "1", None),
        protocols=aws.AWS_PROTOCOLS,
        integrations=aws.AWS_INTEGRATIONS if xml else (),
    ).render()


@pytest.mark.parametrize("kind", ["types", "cbor", "aws-xml"])
def test_builtin_writers_keep_external_imports_out_of_raw_lines(
    monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    # Only bound inline imports may appear in the body. Structured references
    # produce a separate import block, even when they use the same distribution.
    render = PythonWriter.render

    def check_imports(writer: PythonWriter) -> str:
        source = render(writer)
        inline = Counter(
            TypeReference(ref.name, ref.module) for ref in writer._inline_imports()
        )
        # Parse line() and final_line() together, including indented and split imports.
        body = "\n".join(writer._body(lambda _: "_"))
        imports = Counter[TypeReference]()
        for node in ast.walk(ast.parse(body)):
            if isinstance(node, ast.Import):
                imports.update(TypeReference("*", a.name) for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = "." * node.level + (node.module or "")
                imports.update(TypeReference(a.name, module) for a in node.names)
        # Every remaining import must be legal without a dependency of its own.
        for ref in imports - inline:
            assert ref.module and writer._source
            writer._check_reference(ref)
        return source

    monkeypatch.setattr(PythonWriter, "render", check_imports)
    generated = _render_import_fixture(kind)
    models = generated["src/acme/mini/models.py"]
    assert (
        "from ._private import schemas as _schemas\n"
        "from smithy_core._dynamic_models import ModelRegistry\n"
        "from smithy_core.exceptions import ModeledError\n"
    ) in models
    if kind == "types":
        return
    for path in ("src/acme/mini/config.py", "src/acme/mini/aio/config.py"):
        assert (
            "if TYPE_CHECKING:\n    from smithy_core.interceptors import Interceptor\n"
        ) in generated[path]
    assert "OutputEventStream" in generated["src/acme/mini/client.py"]
    if kind == "aws-xml":
        tests = generated["tests/test_restxml_protocol.py"]
        assert "AsyncStaticCredentialsResolver" in tests
        assert "xml_equal" in tests
    else:
        assert (
            "from smithy_cbor import loads"
            in generated["tests/test_rpcv2cbor_protocol.py"]
        )


def test_render_keeps_ordinary_nested_and_inline_references_separate() -> None:
    files = FileManifest(package="books")
    path = "src/books/reader.py"
    writer = files.python_module(path, "books.reader")
    provider = Dependency("widget-kit", ">=1").module("acme.widgets")
    widget = provider.symbol("Widget")
    load = provider.symbol("load")
    writer.line("if enabled:")
    with writer.indent():
        writer.inline_import(load)
    writer.final_line("items: ", TypeReference("list", "builtins", (widget,)))

    source = files.render()[path]
    assert source == files.render()[path]
    assert source.count("from acme.widgets import load") == 1
    assert "if enabled:\n    from acme.widgets import load" in source
    assert writer._inline_imports() == [load]
    assert writer._references()[0].arguments == (widget,)
    assert files.dependencies.for_source(path) == (provider.dependency,)


def test_lazy_facade_can_also_reexport_external_names(
    operation_files: FileManifest,
) -> None:
    path = "src/example/__init__.py"
    original = operation_files.render()[path]
    operation_files.text_file("tests/test_helper.py", "from example import helper")
    operation_files._replace_text(path, original + "\nfrom acme_helpers import *\n")
    assert path in operation_files.render()
    operation_files._replace_text(path, original)
    with pytest.raises(CodegenError, match=r"example\.helper"):
        operation_files.render()
