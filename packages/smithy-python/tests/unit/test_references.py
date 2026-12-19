# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false

from pathlib import Path

import pytest
from smithy_python._types_plan import TypesPlan
from smithy_python.exceptions import CodegenError
from smithy_python.files import FileManifest
from smithy_python.generation import TypesSettings
from smithy_python.model import load_model
from smithy_python.types import TypesGenerator


@pytest.mark.parametrize("package", ["demo", "team.books"])
@pytest.mark.parametrize("outside", ["src/helpers/util.py", "tests/util.py"])
def test_runtime_imports_must_be_shipped_with_the_wheel(
    package: str, outside: str, tmp_path: Path
) -> None:
    model = load_model(
        {"smithy": "2.0", "shapes": {"demo#Book": {"type": "structure"}}}
    )
    context = TypesPlan.from_model(model, TypesSettings(package, "1", None)).context()
    TypesGenerator().generate(context)
    files = context.files
    directory = "src/" + package.replace(".", "/")
    path = f"{directory}/__init__.py"
    module = "tests.util" if outside.startswith("tests/") else "helpers.util"
    files.text_file(outside, "TAG = 42")
    files._replace_text(path, f"from {module} import TAG")
    with pytest.raises(CodegenError, match=rf"__init__\.py.*{module}\.TAG"):
        files.commit(tmp_path)
    assert not list(tmp_path.iterdir())

    files.text_file(f"{directory}/util.py", "TAG = 42")
    files._replace_text(path, "from .util import TAG")
    assert path in files.render()


def test_relative_imports_can_cross_a_namespace_distribution_boundary() -> None:
    files = FileManifest()
    files.text_file("src/team/books/__init__.py", "")
    path = "src/team/books/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from ..common import Config")
    assert path in files.render()
    files._replace_text(path, "from .missing import Config")
    with pytest.raises(CodegenError, match=r"team\.books\.missing\.Config"):
        files.render()


@pytest.mark.parametrize(
    "template", ["print 'legacy'", "from ...external import Thing"]
)
def test_unrelated_edits_leave_opaque_text_alone(template: str) -> None:
    files = FileManifest()
    path = "src/demo/template.py"
    files.text_file(path, template)
    files.text_file("src/demo/unused.py", "")
    files._remove("src/demo/unused.py")
    assert files.render()[path] == template
    files._replace_text(path, template)
    with pytest.raises(CodegenError, match=r"template\.py"):
        files.render()


def test_local_star_reexports_respect_all_and_cycles() -> None:
    files = FileManifest()
    files.text_file("src/demo/client.py", "from .config import Config")
    files.text_file("src/demo/config.py", "from .impl import *")
    files.text_file("src/demo/impl.py", "")
    files._replace_text("src/demo/impl.py", "class Config: ...")
    assert "src/demo/client.py" in files.render()

    for source in ("__all__ = []\nclass Config: ...", "from .config import *"):
        files._replace_text("src/demo/impl.py", source)
        with pytest.raises(CodegenError, match=r"demo\.config\.Config"):
            files.render()


def test_replacement_can_repair_an_unfinished_writer() -> None:
    files = FileManifest()
    path = "src/demo/plugin.py"
    files.python_module(path, "demo.plugin").line("if")
    files._replace_text(path, "value = 1")
    assert files.render()[path] == "value = 1"


@pytest.mark.parametrize("provider", ["json", "..common"])
def test_external_star_reexports_are_opaque(provider: str) -> None:
    files = FileManifest()
    files.text_file("src/team/books/__init__.py", "")
    files.text_file("src/team/books/compat.py", f"from {provider} import *")
    path = "src/team/books/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from .compat import loads")
    assert path in files.render()


def test_star_reexport_of_lazy_models_uses_computed_exports() -> None:
    model = load_model(
        {"smithy": "2.0", "shapes": {"demo#Book": {"type": "structure"}}}
    )
    context = TypesPlan.from_model(model, TypesSettings("demo", "1", None)).context()
    TypesGenerator().generate(context)
    files = context.files
    files.text_file("src/demo/shapes.py", "from .models import *")
    path = "src/demo/reader.py"
    files.text_file(path, "")
    files._replace_text(path, "from .shapes import Book")
    assert path in files.render()


def test_external_star_can_pass_through_local_reexports() -> None:
    files = FileManifest(package="demo")
    files.text_file("src/demo/impl.py", "from json import *")
    files.text_file("src/demo/compat.py", "from .impl import *")
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from .compat import loads")
    assert path in files.render()

    files._replace_text("src/demo/impl.py", "from json import *\n__all__ = ['dumps']")
    with pytest.raises(CodegenError, match=r"demo\.compat\.loads"):
        files.render()


def test_optional_import_can_bind_a_name_for_other_modules() -> None:
    files = FileManifest(package="demo")
    files.text_file(
        "src/demo/compat.py",
        "try:\n"
        "    from yaml import safe_load\n"
        "except ImportError as e:\n"
        "    raise RuntimeError('install PyYAML') from e",
    )
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from .compat import safe_load")
    assert path in files.render()

    files._replace_text(path, "from .compat import missing")
    with pytest.raises(CodegenError, match=r"demo\.compat\.missing"):
        files.render()


def test_namespace_package_checks_imports_from_its_root() -> None:
    files = FileManifest(package="acme.books")
    path = "src/acme/books/reader.py"
    files.text_file(path, "")
    files.text_file("src/acme/books/models.py", "")
    files._replace_text(path, "from . import models")
    assert path in files.render()

    files._replace_text(path, "from . import missing")
    with pytest.raises(CodegenError, match=r"acme\.books\.missing"):
        files.render()


@pytest.mark.parametrize("via_star", [False, True])
def test_type_only_exports_are_visible_only_to_type_checkers(via_star: bool) -> None:
    files = FileManifest(package="demo")
    guard = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    "
    files.text_file("src/demo/hooks.py", guard + "type Hook = int")
    if via_star:
        files.text_file("src/demo/api.py", guard + "from .hooks import *")
    module = "api" if via_star else "hooks"
    source = f"from .{module} import Hook"
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, guard + source)
    assert path in files.render()
    files._replace_text(path, source)
    with pytest.raises(CodegenError, match=rf"demo\.{module}\.Hook"):
        files.render()


@pytest.mark.parametrize("provider", ["yaml", ".helper"])
def test_optional_star_reexports_do_not_require_the_provider(provider: str) -> None:
    files = FileManifest(package="demo")
    files.text_file("src/demo/helper.py", "def safe_load(): ...")
    files.text_file(
        "src/demo/compat.py",
        f"try:\n    from {provider} import *\nexcept ImportError:\n    pass",
    )
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from .compat import safe_load")
    assert path in files.render()
    files._replace_text(path, "")
    files._remove("src/demo/helper.py")
    assert path in files.render()


@pytest.mark.parametrize(
    "update",
    ["__all__ += ['B']", "__all__.extend(['B'])", "__all__.append('B')"],
)
def test_star_import_sees_an_extended_export_list(update: str) -> None:
    files = FileManifest(package="demo")
    files.text_file("src/demo/api.py", "from .impl import *")
    files.text_file("src/demo/impl.py", f"__all__ = ['A']\nA = B = C = 1\n{update}")
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from .api import B")
    assert path in files.render()
    files._replace_text(path, "from .api import C")
    with pytest.raises(CodegenError, match=r"demo\.api\.C"):
        files.render()


@pytest.mark.parametrize("update", ["__all__.clear()", "__all__.remove('X')"])
def test_star_import_observes_removing_and_deleting_exports(update: str) -> None:
    files = FileManifest(package="demo")
    files.text_file("src/demo/api.py", "from .impl import *")
    files.text_file("src/demo/client.py", "from .api import X")
    path = "src/demo/impl.py"
    source = "X = 1\n__all__ = ['X']\n"
    files.text_file(path, source)
    files._replace_text(path, source + update)
    with pytest.raises(CodegenError, match=r"demo\.api\.X"):
        files.render()
    files._replace_text(path, source + update + "\ndel __all__")
    assert path in files.render()


@pytest.mark.parametrize("stub", [False, True])
def test_type_checker_sees_type_exports_through_runtime_star(stub: bool) -> None:
    files = FileManifest(package="demo")
    guard = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    "
    if stub:
        files.text_file("src/demo/impl.py", "Y = 1")
        files.text_file("src/demo/impl.pyi", "type X = int")
    else:
        files.text_file(
            "src/demo/impl.py",
            "__all__ = []\n" + guard + "X = int\n    __all__.append('X')",
        )
    files.text_file("src/demo/api.py", "from .impl import *")
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, guard + "from .api import X")
    assert path in files.render()
    files._replace_text(path, "from .api import X")
    with pytest.raises(CodegenError, match=r"demo\.api\.X"):
        files.render()


@pytest.mark.parametrize(
    "guard",
    [
        "if windows:\n    __all__.clear()",
        "try:\n    import yaml\nexcept ImportError:\n    __all__.remove('X')",
    ],
)
def test_conditional_removal_does_not_hide_an_export(guard: str) -> None:
    files = FileManifest(package="demo")
    files.text_file("src/demo/impl.py", "X = 1\n__all__ = ['X']\n" + guard)
    files.text_file("src/demo/api.py", "from .impl import *")
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(path, "from .api import X")
    assert path in files.render()


@pytest.mark.parametrize(
    "update", ["__all__ += ['B']", "__all__ = ['B']", "del __all__"]
)
def test_later_exports_also_apply_to_type_checkers(update: str) -> None:
    files = FileManifest(package="demo")
    files.text_file(
        "src/demo/impl.py",
        "from typing import TYPE_CHECKING\n"
        "A = B = 1\n"
        "__all__ = ['A']\n"
        "if TYPE_CHECKING:\n"
        "    X = int\n"
        "    __all__.append('X')\n" + update,
    )
    files.text_file("src/demo/api.py", "from .impl import *")
    path = "src/demo/client.py"
    files.text_file(path, "")
    files._replace_text(
        path,
        "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from .api import B",
    )
    assert path in files.render()
