# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from smithy_python.dependencies import SMITHY_CORE, Dependency, DependencySet
from smithy_python.exceptions import CodegenError
from smithy_python.files import GENERATED_HEADER, FileManifest
from smithy_python.symbols import ExternalModule, TypeReference
from smithy_python.writer import PythonWriter

_OWNERSHIP_MANIFEST = ".smithy-python-manifest.json"


def test_replacement_updates_the_file_and_its_requirements_together() -> None:
    files = FileManifest(DependencySet([SMITHY_CORE]))
    path = "src/demo/plugin.py"
    writer = files.python_module(path, "demo.plugin")
    writer.line("x = 1")
    before = files.render()
    conflict = Dependency("smithy-core", "==0", "runtime")
    with pytest.raises(CodegenError, match="Conflicting"):
        files._replace_text(path, "x = 2", dependencies=[conflict])
    assert files.render() == before
    writer.add_dependency(SMITHY_CORE)
    assert files.dependencies.for_source(path) == (SMITHY_CORE,)

    new = Dependency("other", ">=1", "runtime")
    files._replace_text(path, "x = 3", dependencies=[new])
    with pytest.raises(CodegenError, match=path):
        writer.line("x = ", TypeReference("Old", "old", dependencies=(SMITHY_CORE,)))
    assert files.dependencies.for_source(path) == (new,)
    assert files.render()[path] == "x = 3"
    assert "x = 1" in before[path]


def test_text_edits_keep_requirements_unless_explicitly_reset() -> None:
    files = FileManifest()
    path = "src/demo/plugin.py"
    writer = files.python_module(path, "demo.plugin")
    writer.line("x = 1")
    writer.add_dependency(SMITHY_CORE)
    files._replace_text(path, "# reformatted\nx=1\n")
    assert files.dependencies.for_source(path) == (SMITHY_CORE,)
    files._replace_text(path, "x = 1", dependencies=())
    assert files.dependencies.for_source(path) == ()

    files._replace_text(path, "x = 1", dependencies=[SMITHY_CORE])
    files._replace_text(path, "y = 2")
    assert files.dependencies.for_source(path) == (SMITHY_CORE,)
    files._replace_text(path, "z = 3", dependencies=())
    assert files.dependencies.for_source(path) == ()


def test_edits_respect_the_declared_package_without_an_initializer() -> None:
    files = FileManifest(package="acme.books")
    path = "src/acme/books/reader.py"
    shared = Dependency("acme-shared", ">=1")
    writer = files.python_module(path, "acme.books.reader")
    writer.line("book = ", TypeReference("Book", "..shared", dependencies=(shared,)))

    source = "# Header\n" + files.render()[path]
    files._replace_text(path, source)
    assert files.render()[path] == source
    assert files.dependencies.for_source(path) == (shared,)

    files._replace_text(path, "from acme.books.missing import Book")
    with pytest.raises(CodegenError, match=r"acme\.books\.missing\.Book"):
        files.render()


def test_standalone_manifest_has_no_wheel_boundary() -> None:
    files = FileManifest(package="books")
    path = "src/books/reader.py"
    files.text_file("tests/util.py", "X = 1")
    files.text_file(path, "")
    source = "from tests.util import X"
    files._replace_text(path, source)
    assert files.render()[path] == source

    files._remove("tests/util.py")
    with pytest.raises(CodegenError, match=r"tests\.util\.X"):
        files.render()


def test_replacing_deferred_module_never_calls_original() -> None:
    def original() -> str:
        raise AssertionError("Replaced content should never be rendered")

    files = FileManifest(package="books")
    path = "src/books/models.py"
    files.text_file(path, original)
    files.text_file("src/books/reader.py", "from .models import Book")
    files._replace_text(path, "Book = 1")
    assert files.render()[path] == "Book = 1"


def test_checks_use_the_rendered_text_of_deferred_modules() -> None:
    files = FileManifest(package="books")
    contents = iter(["Book = 1", "Other = 2"])
    path = "src/books/models.py"
    files.text_file(path, lambda: next(contents))
    files.text_file("src/books/reader.py", "")
    files._replace_text("src/books/reader.py", "from .models import Book")

    first = files.render()
    with pytest.raises(CodegenError, match=r"books\.models\.Book"):
        files.render()
    assert first[path] == "Book = 1"


def test_replaced_writer_cannot_modify_retained_references() -> None:
    files = FileManifest()
    path = "src/demo/__init__.py"
    writer = files.python_module(path, "demo")
    links = writer._links
    links.lazy_exports["Config"] = ".config"
    files.text_file("src/demo/config.py", "class Config: ...")
    files._replace_text(path, "# New header\n" + files.render()[path])

    with pytest.raises(CodegenError, match=path):
        writer.line("LATE = True")
    with pytest.raises(CodegenError, match=path):
        writer._links.lazy_exports["Late"] = ".late"
    links.lazy_exports["Late"] = ".late"
    assert path in files.render()


def test_removed_writer_stays_detached_after_path_reuse() -> None:
    files = FileManifest()
    path = "src/demo/plugin.py"
    writer = files.python_module(path, "demo.plugin")
    files._remove(path)
    files.text_file(path, "x = 1")
    with pytest.raises(CodegenError, match=path):
        writer.add_dependency(SMITHY_CORE)
    with pytest.raises(CodegenError, match=path):
        writer.final_line("x = 2")
    with pytest.raises(CodegenError, match=path):
        writer.inline_import(SMITHY_CORE.module("smithy_core.schemas").symbol("Schema"))
    with pytest.raises(CodegenError, match=path):
        writer.inline_import(TypeReference("Invalid"))
    assert not files.dependencies
    files._remove(path)
    assert not files.render()


def test_shared_set_rejects_edits_only_for_paths_in_both_manifests() -> None:
    shared = DependencySet()
    first, second = FileManifest(shared), FileManifest(shared)
    path = "src/demo/config.py"
    writer = first.python_module(path, "demo.config")
    writer.add_dependency(SMITHY_CORE)
    transport = Dependency("http", "==1", "runtime", ("aiohttp",))
    second.text_file(path, "x = 1", dependencies=[transport])
    before = second.render()
    with pytest.raises(CodegenError, match="separate DependencySet"):
        first._remove(path)
    with pytest.raises(CodegenError, match="separate DependencySet"):
        second._replace_text(path, "x = 2", dependencies=())
    writer.line("x = 3")
    assert "x = 3" in first.render()[path]
    assert second.render() == before
    assert shared.for_source(path) == (transport, SMITHY_CORE)

    first.text_file("other.py", "y = 1", dependencies=[SMITHY_CORE])
    first._remove("other.py")
    assert not shared.for_source("other.py")


def test_new_modules_are_checked_after_an_edit() -> None:
    files = FileManifest()
    files.text_file("src/demo/__init__.py", "")
    files.text_file("src/demo/old.py", "")
    files._remove("src/demo/old.py")
    writer = files.python_module("src/demo/plugin.py", "demo.plugin")
    writer.line("from .missing import Config")
    with pytest.raises(CodegenError, match=r"demo\.missing\.Config"):
        files.render()
    files.text_file("src/demo/missing.py", "class Config: ...")
    assert "src/demo/plugin.py" in files.render()
    files.text_file("src/demo/added.py", "return 42")
    with pytest.raises(CodegenError, match=r"added\.py"):
        files.render()


def test_edits_can_redirect_all_consumers_before_rendering() -> None:
    files = FileManifest()
    path = "src/example/plugin.py"
    files.text_file(path, "class Hook: ...")
    module = files.python_module("src/example/aio/client.py", "example.aio.client")
    module.alias("example.plugin", "Hook", "custom_hook")
    module.final_line("hook = ", TypeReference("Hook", "example.plugin"))
    files.text_file("tests/test_client.py", "from example import plugin")
    files._remove(path)
    with pytest.raises(CodegenError) as error:
        files.render()
    assert "src/example/aio/client.py" in str(error.value)
    assert "example.plugin.Hook" in str(error.value)
    assert "tests/test_client.py" in str(error.value)

    files._replace_text("src/example/aio/client.py", "from .new import Hook")
    files._remove("tests/test_client.py")
    with pytest.raises(CodegenError, match=r"example\.aio\.new\.Hook"):
        files.render()
    files.text_file("src/example/aio/new.py", "class Hook: ...")
    assert path not in files.render()


def test_an_optional_import_can_survive_removal() -> None:
    files = FileManifest()
    files.text_file("src/demo/plugin.py", "def plugin(): ...")
    files.text_file(
        "src/demo/client.py",
        "try:\n    from .plugin import plugin\nexcept ImportError:\n    plugin = None",
    )
    files._remove("src/demo/plugin.py")
    assert "src/demo/client.py" in files.render()


def test_another_distribution_can_share_a_namespace() -> None:
    files = FileManifest()
    files.text_file("src/team/books/__init__.py", "")
    path = "src/team/books/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from team.common import Config")
    assert path in files.render()
    files._replace_text(path, "from team.books.missing import Config")
    with pytest.raises(CodegenError, match=r"team\.books\.missing\.Config"):
        files.render()


def test_type_checking_imports_can_use_stubs_and_runtime_imports_cannot() -> None:
    files = FileManifest()
    files.text_file("src/demo/types.pyi", "class Value: ...")
    files.text_file("src/demo/types.py", "class Value: ...")
    files.text_file(
        "src/demo/client.py",
        "from typing import TYPE_CHECKING as TC\nif TC:\n    from .types import Value",
    )
    files._remove("src/demo/types.py")
    assert "src/demo/types.pyi" in files.render()
    files._replace_text("src/demo/client.py", "from .types import Value")
    with pytest.raises(CodegenError, match=r"demo\.types\.Value"):
        files.render()


def test_invalid_module_replacement_cannot_be_published(tmp_path: Path) -> None:
    files = FileManifest()
    path = "src/demo/plugin.py"
    files.text_file(path, "x = 1")
    files._replace_text(path, "return 42")
    with pytest.raises(CodegenError, match=r"plugin\.py"):
        files.commit(tmp_path)
    assert not list(tmp_path.iterdir())


def test_file_dependencies_keep_their_own_extras_and_package_requests() -> None:
    shared = Dependency("shared", ">=1", "runtime", ("json",))
    sync = Dependency("shared", ">=1", "runtime", ("sync",))
    stub = Dependency("shared", ">=1", "runtime", ("types",))
    files = FileManifest(DependencySet([shared]))
    module = files.python_module("lib.py", "lib")
    module.line("x: ", TypeReference("X", "shared", dependencies=(sync, shared)))
    files.python_module("lib.pyi", "lib").add_dependency(stub)
    files.text_file("other.py", "import shared\n", dependencies=(sync,))

    dependencies = files.dependencies
    assert dependencies.for_source(None) == (shared,)
    assert dependencies.for_source("lib.py") == (
        Dependency("shared", ">=1", "runtime", ("json", "sync")),
    )
    assert dependencies.for_source("lib.pyi") == (stub,)
    assert dependencies.for_source("other.py") == (sync,)
    assert tuple(dependencies) == (
        Dependency("shared", ">=1", "runtime", ("json", "sync", "types")),
    )


def test_rejected_file_and_line_do_not_leave_dependencies() -> None:
    files = FileManifest()
    first = Dependency("shared", "==1", "runtime")
    conflict = Dependency("shared", "==2", "runtime")
    files.text_file("first.py", "", dependencies=(first,))
    with pytest.raises(CodegenError, match=r"first\.py.*second\.py"):
        files.text_file("second.py", "", dependencies=(SMITHY_CORE, conflict))
    writer = files.python_module("second.py", "second")
    with pytest.raises(CodegenError, match=r"first\.py.*second\.py"):
        writer.line(
            "x = ", TypeReference("x", "shared", dependencies=(SMITHY_CORE, conflict))
        )
    assert tuple(files.dependencies) == (first,)
    assert files.dependencies.for_source("second.py") == ()
    assert "import" not in files.render()["second.py"]


def test_file_manifest_reuses_python_writer_and_records_dependencies(
    tmp_path: Path,
) -> None:
    dependencies = DependencySet()
    files = FileManifest(dependencies)
    writer = files.python_module("example/models.py", "example.models")
    assert writer is files.python_module("example/models.py", "example.models")
    writer.line(
        "value: ",
        TypeReference(
            "list",
            "builtins",
            (
                TypeReference(
                    "Document",
                    "smithy_core.documents",
                    dependencies=(SMITHY_CORE,),
                ),
            ),
        ),
    )
    files.text_file("example/py.typed", "")

    output = tmp_path / "output"
    files.commit(output)

    assert (
        output.joinpath("example/models.py").read_text(encoding="utf-8")
        == f"{GENERATED_HEADER}\n\nfrom smithy_core.documents import Document\n\n\n"
        "value: list[Document]\n"
    )
    assert output.joinpath("example/py.typed").read_text(encoding="utf-8") == ""
    assert tuple(dependencies) == (SMITHY_CORE,)
    ownership = json.loads(
        output.joinpath(_OWNERSHIP_MANIFEST).read_text(encoding="utf-8")
    )
    assert ownership["version"] == 1
    assert tuple(ownership["files"]) == ("example/models.py", "example/py.typed")
    assert all(len(digest) == 64 for digest in ownership["files"].values())


@pytest.mark.parametrize(
    "path",
    (
        "",
        "/models.py",
        "bad\0path",
        "example//models.py",
        "./models.py",
        "../models.py",
        "a\\b",
        "D:/outside/models.py",
        "D:outside/models.py",
        "nested/D:/outside/models.py",
    ),
)
def test_file_manifest_rejects_invalid_paths(path: str) -> None:
    files = FileManifest()
    with pytest.raises(CodegenError, match="Invalid generated path"):
        files.text_file(path, "")


def test_file_manifest_rejects_conflicting_claims(tmp_path: Path) -> None:
    files = FileManifest()
    files.python_module("models.py", "example.models")
    with pytest.raises(CodegenError, match="already uses module"):
        files.python_module("models.py", "other.models")
    with pytest.raises(CodegenError, match="already claimed"):
        files.text_file("models.py", "")
    with pytest.raises(CodegenError, match="reserved"):
        files.text_file(_OWNERSHIP_MANIFEST, "")
    with pytest.raises(CodegenError, match="reserved"):
        files.text_file(f"{_OWNERSHIP_MANIFEST}/nested", "")

    files.text_file("package", "")
    files.text_file("package/models.py", "")
    with pytest.raises(CodegenError, match="conflicts"):
        files.commit(tmp_path / "output")


def test_validation_failure_leaves_existing_output_untouched(tmp_path: Path) -> None:
    output = tmp_path / "output"
    output.mkdir()
    existing = output / "existing.py"
    existing.write_text("value = 'original'\n", encoding="utf-8")

    files = FileManifest()
    files.python_module("invalid.py", "invalid").line("if")
    with pytest.raises(CodegenError, match="not valid Python"):
        files.commit(output)

    assert existing.read_text(encoding="utf-8") == "value = 'original'\n"
    assert not output.joinpath("invalid.py").exists()
    assert not output.joinpath(_OWNERSHIP_MANIFEST).exists()


def test_unowned_current_file_is_not_overwritten(tmp_path: Path) -> None:
    output = tmp_path / "output"
    output.mkdir()
    existing = output / "current.txt"
    existing.write_text("user\n", encoding="utf-8")

    files = FileManifest()
    files.text_file("current.txt", "generated\n")
    with pytest.raises(CodegenError, match="not owned"):
        files.commit(output)

    assert existing.read_text(encoding="utf-8") == "user\n"
    assert not output.joinpath(_OWNERSHIP_MANIFEST).exists()


def test_owned_current_file_is_replaced_even_when_modified(tmp_path: Path) -> None:
    output = tmp_path / "output"
    first = FileManifest()
    first.text_file("current.txt", "first\n")
    first.commit(output)
    output.joinpath("current.txt").write_text("modified\n", encoding="utf-8")

    second = FileManifest()
    second.text_file("current.txt", "second\n")
    second.commit(output)

    assert output.joinpath("current.txt").read_text(encoding="utf-8") == "second\n"


def test_stale_owned_files_are_deleted_only_when_unmodified(tmp_path: Path) -> None:
    output = tmp_path / "output"
    first = FileManifest()
    first.text_file("delete.txt", "generated\n")
    first.text_file("retain.txt", "generated\n")
    first.commit(output)
    output.joinpath("retain.txt").write_text("modified\n", encoding="utf-8")
    output.joinpath("unowned.txt").write_text("unowned\n", encoding="utf-8")

    second = FileManifest()
    second.text_file("current.txt", "current\n")
    second.commit(output)

    assert not output.joinpath("delete.txt").exists()
    assert output.joinpath("retain.txt").read_text(encoding="utf-8") == "modified\n"
    assert output.joinpath("unowned.txt").read_text(encoding="utf-8") == "unowned\n"
    ownership = json.loads(
        output.joinpath(_OWNERSHIP_MANIFEST).read_text(encoding="utf-8")
    )
    assert tuple(ownership["files"]) == ("current.txt",)


def test_stale_owned_path_changed_to_directory_is_retained(tmp_path: Path) -> None:
    output = tmp_path / "output"
    first = FileManifest()
    first.text_file("stale", "generated\n")
    first.commit(output)
    output.joinpath("stale").unlink()
    output.joinpath("stale").mkdir()
    output.joinpath("stale/user.txt").write_text("user\n", encoding="utf-8")

    FileManifest().commit(output)

    assert output.joinpath("stale/user.txt").read_text(encoding="utf-8") == "user\n"


def test_stale_owned_path_with_symlinked_ancestor_is_retained(tmp_path: Path) -> None:
    output = tmp_path / "output"
    first = FileManifest()
    first.text_file("old/file.txt", "generated\n")
    first.commit(output)
    output.joinpath("old/file.txt").unlink()
    output.joinpath("old").rmdir()
    output.joinpath("current").mkdir()
    try:
        output.joinpath("old").symlink_to("current", target_is_directory=True)
    except OSError as error:
        pytest.skip(f"Cannot create symlinks: {error}")

    second = FileManifest()
    second.text_file("current/file.txt", "generated\n")
    second.commit(output)

    assert output.joinpath("current/file.txt").read_text() == "generated\n"


def test_without_previous_manifest_existing_files_are_not_deleted(
    tmp_path: Path,
) -> None:
    output = tmp_path / "output"
    output.mkdir()
    existing = output / "existing.txt"
    existing.write_text("existing\n", encoding="utf-8")

    FileManifest().commit(output)

    assert existing.read_text(encoding="utf-8") == "existing\n"


def test_symlink_that_escapes_output_is_rejected(tmp_path: Path) -> None:
    output = tmp_path / "output"
    outside = tmp_path / "outside"
    output.mkdir()
    outside.mkdir()
    try:
        output.joinpath("escape").symlink_to(outside, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"Cannot create symlinks: {error}")

    files = FileManifest()
    files.text_file("escape/generated.txt", "content\n")
    with pytest.raises(CodegenError, match="escapes"):
        files.commit(output)

    assert not outside.joinpath("generated.txt").exists()


def test_symlinked_destination_ancestor_is_rejected(tmp_path: Path) -> None:
    output = tmp_path / "output"
    output.mkdir()
    output.joinpath("real").mkdir()
    try:
        output.joinpath("alias").symlink_to("real", target_is_directory=True)
    except OSError as error:
        pytest.skip(f"Cannot create symlinks: {error}")

    files = FileManifest()
    files.text_file("alias/generated.txt", "content\n")
    with pytest.raises(CodegenError, match="symlinked ancestor"):
        files.commit(output)

    assert not output.joinpath("real/generated.txt").exists()


def test_invalid_previous_manifest_prevents_publication(tmp_path: Path) -> None:
    output = tmp_path / "output"
    output.mkdir()
    output.joinpath(_OWNERSHIP_MANIFEST).write_text("{}", encoding="utf-8")
    files = FileManifest()
    files.text_file("generated.txt", "content\n")

    with pytest.raises(CodegenError, match="Invalid output ownership manifest"):
        files.commit(output)

    assert not output.joinpath("generated.txt").exists()


def test_snapshot_publishes_the_inspected_files(tmp_path: Path) -> None:
    manifest = FileManifest()
    writer = manifest.python_module("demo/model.py", "demo.model")
    writer.line("value = 1")
    manifest.text_file("NOTICE", "Café\n")
    files = manifest.render()

    assert not list(tmp_path.iterdir())
    assert list(files) == ["NOTICE", "demo/model.py"]
    assert files["demo/model.py"] == f"{GENERATED_HEADER}\n\nvalue = 1\n"
    writer.line("value = 2")
    manifest.text_file("new.txt", "")
    assert manifest.render()["demo/model.py"] != files["demo/model.py"]

    for name in ("first", "second"):
        output = tmp_path / name
        files.write_to(output)
        assert not (output / "new.txt").exists()
        assert (output / _OWNERSHIP_MANIFEST).is_file()
        for path, content in files.items():
            assert (output / path).read_bytes() == content.encode()


def test_deferred_text_runs_once_per_snapshot(tmp_path: Path) -> None:
    files = FileManifest()
    calls: list[str] = []
    label = "first"

    def content() -> str:
        calls.append(label)
        return label

    files.text_file("version.txt", content, dependencies=(SMITHY_CORE,))
    with pytest.raises(CodegenError, match="already claimed"):
        files.text_file("version.txt", content)
    assert files.dependencies.for_source("version.txt") == (SMITHY_CORE,)
    assert not calls

    first = files.render()
    label = "second"
    second = files.render()
    assert second["version.txt"] == "second"
    assert first["version.txt"] == "first"
    first.write_to(tmp_path)
    assert (tmp_path / "version.txt").read_text() == "first"
    assert calls == ["first", "second"]

    label = "third"
    files.commit(tmp_path)
    assert (tmp_path / "version.txt").read_text() == "third"
    assert calls == ["first", "second", "third"]


def test_deferred_text_failure_leaves_output_untouched(tmp_path: Path) -> None:
    files = FileManifest()
    files.text_file("version.txt", "original")
    files.commit(tmp_path)

    def fail() -> str:
        raise ValueError("missing version")

    updated = FileManifest()
    updated.text_file("version.txt", fail)
    with pytest.raises(ValueError, match="missing version") as exc:
        updated.commit(tmp_path)
    assert exc.value.__notes__ == ["While rendering 'version.txt'"]
    assert (tmp_path / "version.txt").read_text() == "original"


def test_invalid_text_content_does_not_claim_the_path_or_dependencies() -> None:
    files = FileManifest()
    with pytest.raises(CodegenError, match=r"bad\.txt.*bytes"):
        files.text_file("bad.txt", cast(str, b"bytes"), dependencies=(SMITHY_CORE,))
    assert not files.dependencies
    files.text_file("bad.txt", "valid")


def test_deferred_text_requires_a_string_result() -> None:
    files = FileManifest()
    result = cast(str, None)
    files.text_file("bad.txt", lambda: result)
    with pytest.raises(CodegenError, match=r"bad\.txt.*str.*NoneType"):
        files.render()
    result = "valid"
    assert files.render()["bad.txt"] == "valid"


def test_snapshot_preserves_opaque_text_and_rejects_null_bytes() -> None:
    files = FileManifest()
    files.text_file("template.py", "if")
    assert files.render()["template.py"] == "if"
    files.text_file("bad.txt", "x\0y")
    with pytest.raises(CodegenError, match="null byte"):
        files.render()


_PYYAML = Dependency("PyYAML", ">=6", "runtime")
_YAML = ExternalModule("yaml", _PYYAML)


def test_each_file_owns_the_distribution_of_a_shared_import() -> None:
    files = FileManifest()
    load = _YAML.symbol("safe_load")
    for module in ("a", "b"):
        path = f"src/books/{module}.py"
        writer = files.python_module(path, f"books.{module}")
        writer.alias("yaml", "safe_load", "load_yaml")
        assert files.dependencies.for_source(path) == ()
        writer.line("read = ", load)
        writer.final_line("again = ", load)
        source = writer.render()
        assert source.count("from yaml import safe_load as load_yaml") == 1
        assert "read = load_yaml" in source
        assert files.dependencies.for_source(path) == (_PYYAML,)
    assert tuple(files.dependencies) == (_PYYAML,)


@pytest.mark.parametrize("owner", ["none", "package", "other", "same", "explicit"])
def test_no_other_declaration_can_mask_a_missing_requirement(owner: str) -> None:
    files = FileManifest()
    writer = files.python_module("books/b.py", "books.b")
    if owner == "package":
        files.dependencies.add(_PYYAML)
    elif owner == "other":
        files.python_module("books/a.py", "books.a").line(
            "read = ", _YAML.symbol("safe_load")
        )
    elif owner == "same":
        writer.line("read = ", _YAML.symbol("safe_load"))
    elif owner == "explicit":
        writer.add_dependency(_PYYAML)
    before = writer.render()
    with pytest.raises(
        CodegenError, match=r"books/b\.py.*yaml\.safe_load.*dependency\.module"
    ):
        writer.line("read_again = ", TypeReference("safe_load", "yaml"))
    assert writer.render() == before


def test_check_nested_and_duplicate_symbols_before_committing_a_line() -> None:
    files = FileManifest()
    writer = files.python_module("books/types.pyi", "books.types")
    bare = TypeReference("Loader", "yaml", type_checking=True)
    bound = _YAML.symbol("Loader")
    with pytest.raises(CodegenError, match=r"yaml\.Loader"):
        writer.final_line("data: ", TypeReference("tuple", "builtins", (bare, bound)))
    assert not files.dependencies
    assert "Loader" not in writer.render()


def test_guarded_imports_preserve_the_requested_group_and_extras() -> None:
    files = FileManifest()
    writer = files.python_module(
        "books/client.py", "books.client", future_annotations=True
    )
    dep = Dependency("helper-lib", ">=2", "test", ("json",))
    helper = ExternalModule("helpers.types", dep)
    result = helper.symbol(
        "Result",
        arguments=(TypeReference("str", "builtins"),),
        nullable=True,
        type_checking=True,
    )
    writer.line("response: ", result)
    assert "if TYPE_CHECKING:\n    from helpers.types import Result" in writer.render()
    assert "response: Result[str] | None" in writer.render()
    assert files.dependencies.for_source("books/client.py") == (dep,)


def test_only_generated_modules_in_the_same_namespace_are_local() -> None:
    files = FileManifest(package="acme.books")
    writer = files.python_module("src/acme/books/a.py", "acme.books.a")
    writer.line("item: ", TypeReference("Item", "acme.books.models"))
    writer.line("other: ", TypeReference("Other", ".models"))
    writer.line("name = ", writer.import_module("json"), ".__name__")
    writer.line("path: ", TypeReference("Path", "pathlib"))
    for module in ("acme.bookstore", "acme.shared", "tests"):
        with pytest.raises(CodegenError, match="distribution requirement"):
            writer.line("item: ", TypeReference("Widget", module))
    with pytest.raises(CodegenError, match="standard library"):
        writer.import_module("yaml")
    assert not files.dependencies
    helper = ExternalModule("acme.shared", Dependency("acme-utils", "", "runtime"))
    writer.line("widget: ", helper.symbol("Widget"))
    assert "from acme.shared import Widget" in writer.render()
    assert files.dependencies.for_source("src/acme/books/a.py") == (helper.dependency,)
    assert "import yaml" not in writer.render()
    test = files.python_module("tests/test_a.py", "tests.test_a")
    test.line("api = ", TypeReference("books", "acme"))
    assert "from acme import books" in test.render()
    with pytest.raises(CodegenError, match=r"acme\.shared"):
        test.line("other = ", TypeReference("shared", "acme"))
    test.line("item: ", TypeReference("Item", "acme.books.models"))
    test.line("sample: ", TypeReference("Sample", "tests.helpers"))
    assert not files.dependencies.for_source("tests/test_a.py")


@pytest.mark.parametrize("name,module", [("Widget", "..shared"), ("shared", "..")])
def test_relative_imports_of_a_sibling_package_require_a_dependency(
    name: str,
    module: str,
) -> None:
    files = FileManifest(package="acme.books")
    writer = files.python_module("src/acme/books/reader.py", "acme.books.reader")
    with pytest.raises(CodegenError, match=r"shared.*distribution requirement"):
        writer.line("item = ", TypeReference(name, module))
    assert "shared" not in writer.render()
    assert not files.dependencies


def test_relative_imports_respect_the_generated_package_boundary() -> None:
    files = FileManifest(package="acme.books")
    path = "src/acme/books/aio/reader.py"
    writer = files.python_module(path, "acme.books.aio.reader")
    writer.line("item: ", TypeReference("Item", "..models"))
    assert "from ..models import Item" in writer.render()
    assert not files.dependencies

    dep = Dependency("acme-utils", "", "runtime")
    writer.line("widget: ", TypeReference("Widget", "...shared", dependencies=(dep,)))
    assert "from ...shared import Widget" in writer.render()
    assert files.dependencies.for_source(path) == (dep,)


@pytest.mark.parametrize("filename", ["__init__.py", "__init__.pyi"])
def test_relative_imports_in_package_initializers(filename: str) -> None:
    files = FileManifest(package="acme.books")
    writer = files.python_module(f"src/acme/books/{filename}", "acme.books")
    writer.line("item: ", TypeReference("Item", ".models"))
    assert "from .models import Item" in writer.render()
    with pytest.raises(CodegenError, match=r"shared.*distribution requirement"):
        writer.line("widget: ", TypeReference("Widget", "..shared"))
    assert not files.dependencies


def test_relative_import_beyond_the_top_level_is_invalid() -> None:
    files = FileManifest(package="acme.books")
    writer = files.python_module("src/acme/books/reader.py", "acme.books.reader")
    with pytest.raises(CodegenError, match=r"\.\.\.bad"):
        writer.line("item: ", TypeReference("Item", "...bad"))


def test_runtime_namespace_named_tests_requires_sibling_dependencies() -> None:
    files = FileManifest(package="tests.books")
    writer = files.python_module("src/tests/books/reader.py", "tests.books.reader")
    with pytest.raises(CodegenError, match=r"tests\.shared.*distribution requirement"):
        writer.line("widget: ", TypeReference("Widget", "tests.shared"))


def test_source_requires_bound_symbols_even_without_a_dependency_collector() -> None:
    bare = TypeReference("safe_load", "yaml")
    snippet = PythonWriter("books.reader")
    snippet.line("read = ", bare)
    assert "from yaml import safe_load" in snippet.render()

    writer = PythonWriter("books.reader", source="books/reader.py")
    with pytest.raises(
        CodegenError, match=r"yaml\.safe_load.*distribution requirement"
    ):
        writer.line("read = ", bare)
    writer.line("read = ", _YAML.symbol("safe_load"))
    assert writer.render() == snippet.render()


@pytest.mark.parametrize(
    "module", ["", ".", ".internal", "bad-name", "foo..bar", "foo.class"]
)
def test_external_module_requires_an_absolute_path(module: str) -> None:
    with pytest.raises(ValueError, match="absolute import path"):
        ExternalModule(module, _PYYAML)


@pytest.mark.parametrize("filename", ["__init__.py", "__init__.pyi"])
@pytest.mark.parametrize("nested", [False, True])
def test_absolute_imports_from_package_initializers(
    filename: str, nested: bool
) -> None:
    files = FileManifest(package="acme.books")
    module = "acme.books.aio" if nested else "acme.books"
    path = f"src/{module.replace('.', '/')}/{filename}"
    writer = files.python_module(path, module)
    writer.line("item: ", TypeReference("Book", "acme.books.models"))
    writer.line("helper: ", TypeReference("Helper", f"{module}.helpers"))
    source = writer.render()
    expected = "..models" if nested else ".models"
    assert f"from {expected} import Book" in source
    assert "from .helpers import Helper" in source
    assert not files.dependencies
