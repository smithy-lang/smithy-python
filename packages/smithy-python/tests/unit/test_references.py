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
