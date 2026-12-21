# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

from smithy_python._types_plan import TypesPlan
from smithy_python.generation import TypesSettings
from smithy_python.model import load_model
from smithy_python.types import TypesGenerator


def test_scoping_and_repeat_rendering(tmp_path: Path) -> None:
    model = load_model(
        {
            "smithy": "2.0",
            "shapes": {
                "example#First": {
                    "type": "service",
                    "operations": [{"target": "example#Get"}],
                },
                "example#Second": {"type": "service"},
                "example#Get": {
                    "type": "operation",
                    "input": {"target": "example#Request"},
                },
                "example#Request": {
                    "type": "structure",
                    "members": {"id": {"target": "smithy.api#String"}},
                },
                "example#Unrelated": {"type": "structure"},
            },
        }
    )
    settings = TypesSettings("example", "1", None, generate_inputs_and_outputs=True)
    unscoped = TypesPlan.from_model(model, settings)
    assert unscoped.selection.service is None
    assert {s.id.name for s in unscoped.selection.shapes} == {"Request", "Unrelated"}
    plan = TypesPlan.from_model(model, settings, service_id="example#First")
    assert [s.id.name for s in plan.selection.shapes] == ["Request"]
    first, second = plan.context(), plan.context()
    assert first.plan is second.plan
    assert first.dependencies is not second.dependencies
    first.files.text_file("NOTICE", "first only")
    for name, context in (("first", first), ("second", second)):
        TypesGenerator().generate(context)
        context.files.commit(tmp_path / name)
    assert (tmp_path / "first/NOTICE").is_file()
    assert not (tmp_path / "second/NOTICE").exists()
    stub = "src/example/models.pyi"
    assert plan.render() == second.files.render()
    assert (tmp_path / "first" / stub).read_bytes() == (
        tmp_path / "second" / stub
    ).read_bytes()
