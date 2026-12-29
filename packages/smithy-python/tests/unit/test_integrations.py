# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import json
import sys
from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field, replace
from importlib.metadata import EntryPoint
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any
from unittest.mock import Mock

import pytest
from smithy_python import _auth, protocols
from smithy_python import integrations as _integrations
from smithy_python._endpoints import MANUAL_ENDPOINT_BDD
from smithy_python.cli import main
from smithy_python.clients import ClientGenerator, ClientPlan, OperationPlan
from smithy_python.dependencies import DependencySet
from smithy_python.exceptions import CodegenError
from smithy_python.generation import ClientSettings, GenerationContext
from smithy_python.integrations import ClientMode, CodegenIntegration, load_integrations
from smithy_python.model import Model, ServiceShape, ShapeId, load_model
from smithy_python.symbols import TypeReference

_MODEL: dict[str, Any] = {
    "smithy": "2.0",
    "shapes": {
        "example#Service": {
            "type": "service",
            "operations": [{"target": "example#Ping"}],
            "traits": {
                "smithy.protocols#rpcv2Cbor": {},
                "smithy.api#title": "Example Service",
            },
        },
        "example#Ping": {"type": "operation"},
    },
}


_DOCUMENTATION = ShapeId("smithy.api", "documentation")


class _ReadmeIntegration(CodegenIntegration):
    """Replaces the README and adds a LICENSE file."""

    def matches(self, service: ServiceShape) -> bool:
        return True

    def readme(self, plan: ClientPlan, readme: str) -> str:
        service = plan.selection.service
        assert service is not None
        return f"# {service.title}\n\nwas: {readme}"

    def write_files(
        self,
        context: GenerationContext[ClientSettings],
        plan: ClientPlan,
        modes: tuple[ClientMode, ClientMode],
    ) -> None:
        context.files.text_file("LICENSE", "license text\n")


class _SuffixIntegration(CodegenIntegration):
    def matches(self, service: ServiceShape) -> bool:
        return True

    def readme(self, plan: ClientPlan, readme: str) -> str:
        return f"{readme}\nsuffix\n"


class _PingPluginIntegration(CodegenIntegration):
    """Adds a plugin module and applies its plugin to Ping only."""

    def matches(self, service: ServiceShape) -> bool:
        return True

    def operation_plugins(
        self, plan: ClientPlan, mode: ClientMode, operation: OperationPlan
    ) -> tuple[TypeReference, ...]:
        if operation.operation.id.name != "Ping":
            return ()
        module = f"{plan.settings.import_name}.{mode.directory.replace('/', '.')}ping"
        return (
            TypeReference("ping_plugin", module),
            TypeReference("ping_plugin", module),
        )

    def write_files(
        self,
        context: GenerationContext[ClientSettings],
        plan: ClientPlan,
        modes: tuple[ClientMode, ClientMode],
    ) -> None:
        package = context.settings.import_name
        for mode in modes:
            module = f"{package}.{mode.directory.replace('/', '.')}ping"
            writer = context.files.python_module(
                f"src/{module.replace('.', '/')}.py", module
            )
            writer.line("from typing import Any")
            writer.line()
            writer.line()
            writer.line("def ping_plugin(config: Any) -> None:")
            with writer.indent():
                writer.line("config.retry_strategy = None")


class _Unmatched(CodegenIntegration):
    def readme(self, plan: ClientPlan, readme: str) -> str:
        raise AssertionError("an integration that doesn't match must not run")


def _entry_point(name: str, value: str) -> EntryPoint:
    return EntryPoint(name, value, _integrations.INTEGRATIONS_ENTRY_POINT_GROUP)


def _install(
    monkeypatch: pytest.MonkeyPatch, *points: EntryPoint, **objects: object
) -> None:
    module = ModuleType("_test_integrations")
    for name, value in objects.items():
        setattr(module, name, value)
    monkeypatch.setitem(sys.modules, module.__name__, module)

    def entry_points(*, group: str) -> tuple[EntryPoint, ...]:
        assert group == _integrations.INTEGRATIONS_ENTRY_POINT_GROUP
        return points

    monkeypatch.setattr(_integrations, "entry_points", entry_points)


def _generate(output: Path, *integrations: CodegenIntegration) -> None:
    plan = ClientPlan.from_model(
        load_model(_MODEL), ClientSettings("example_client", "1.0.0", None)
    )
    generator = ClientGenerator(plan, integrations=integrations)
    context = generator.context()
    generator.generate(context)
    context.files.commit(output)


def test_loads_classes_and_instances_in_name_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    instance = _SuffixIntegration()
    _install(
        monkeypatch,
        _entry_point("b", "_test_integrations:instance"),
        _entry_point("a", "_test_integrations:Readme"),
        Readme=_ReadmeIntegration,
        instance=instance,
    )

    loaded = load_integrations()

    assert len(loaded) == 2
    assert isinstance(loaded[0], _ReadmeIntegration)
    assert loaded[1] is instance


def test_loads_nothing_without_entry_points(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch)

    assert load_integrations() == ()


@pytest.mark.parametrize(
    ("value", "objects", "message"),
    [
        ("_test_integrations:missing", {}, "Could not load integration 'bad'"),
        (
            "_test_integrations:thing",
            {"thing": object()},
            "is not a CodegenIntegration",
        ),
    ],
)
def test_rejects_bad_entry_points(
    monkeypatch: pytest.MonkeyPatch,
    value: str,
    objects: dict[str, object],
    message: str,
) -> None:
    _install(monkeypatch, _entry_point("bad", value), **objects)

    with pytest.raises(CodegenError, match=message):
        load_integrations()


def test_default_readme(tmp_path: Path) -> None:
    _generate(tmp_path)

    assert (tmp_path / "README.md").read_text() == (
        "<!-- Code generated by smithy-python-codegen DO NOT EDIT. -->\n\n"
        "## Example Service Client\n\n"
        "Python client for Example Service\n"
    )


def test_readme_integrations_apply_in_order(tmp_path: Path) -> None:
    _generate(tmp_path, _Unmatched(), _ReadmeIntegration(), _SuffixIntegration())

    assert (tmp_path / "README.md").read_text() == (
        "<!-- Code generated by smithy-python-codegen DO NOT EDIT. -->\n\n"
        "# Example Service\n\n"
        "was: ## Example Service Client\n\n"
        "Python client for Example Service\n"
        "\nsuffix\n"
    )
    assert (tmp_path / "LICENSE").read_text() == "license text\n"


class _DocumentPing(CodegenIntegration):
    def __init__(self, text: str) -> None:
        self._text = text

    def matches(self, service: ServiceShape) -> bool:
        return True

    def preprocess_model(self, model: Model, service: ServiceShape) -> Model:
        ping = model.get_shape("example#Ping")
        previous = ping.get_trait("smithy.api#documentation") or ""
        traits = {**ping.traits, _DOCUMENTATION: f"{previous}{self._text}"}
        return Model(
            smithy_version=model.smithy_version,
            metadata=model.metadata,
            shapes={**model.shapes, ping.id: replace(ping, traits=traits)},
        )


class _UnmatchedPreprocess(CodegenIntegration):
    def preprocess_model(self, model: Model, service: ServiceShape) -> Model:
        raise AssertionError("an integration that doesn't match must not run")


def test_preprocess_model_applies_in_order_before_planning() -> None:
    plan = ClientPlan.from_model(
        load_model(_MODEL),
        ClientSettings("example_client", "1.0.0", None),
        integrations=(_DocumentPing("a"), _UnmatchedPreprocess(), _DocumentPing("b")),
    )
    ping = plan.model.get_shape("example#Ping")
    assert ping.get_trait(_DOCUMENTATION) == "ab"
    (operation,) = plan.operations
    assert operation.operation is ping


def test_operation_plugins_apply_to_their_operations(tmp_path: Path) -> None:
    shapes = _MODEL["shapes"] | {"example#Pong": {"type": "operation"}}
    shapes["example#Service"] = {
        **shapes["example#Service"],
        "operations": [{"target": "example#Ping"}, {"target": "example#Pong"}],
    }
    plan = ClientPlan.from_model(
        load_model({"smithy": "2.0", "shapes": shapes}),
        ClientSettings("example_client", "1.0.0", None),
    )
    generator = ClientGenerator(plan, integrations=(_PingPluginIntegration(),))
    context = generator.context()
    generator.generate(context)
    context.files.commit(tmp_path)

    for client, imported in (
        ("client.py", "from .ping import ping_plugin"),
        ("aio/client.py", "from .ping import ping_plugin"),
    ):
        source = (tmp_path / "src/example_client" / client).read_text()
        assert imported in source
        ping, pong = source.split("def pong(", 1)
        assert "_models.PING,\n            [ping_plugin, ping_plugin],\n" in ping
        assert "_models.PONG,\n            [],\n" in pong


def test_cli_applies_installed_integrations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(
        monkeypatch,
        _entry_point("readme", "_test_integrations:Readme"),
        Readme=_ReadmeIntegration,
    )
    model = tmp_path / "model.json"
    model.write_text(json.dumps(_MODEL))
    output = tmp_path / "output"

    args = ("generate", "client", "--package", "example_client")
    args += ("--package-version", "1.0.0", "--model", str(model))
    assert main((*args, "--output", str(output)), environ={}) == 0

    assert (
        (output / "README.md")
        .read_text()
        .startswith(
            "<!-- Code generated by smithy-python-codegen DO NOT EDIT. -->\n\n# Example Service\n"
        )
    )
    assert (output / "LICENSE").read_text() == "license text\n"


def test_cli_reports_bad_integrations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _install(monkeypatch, _entry_point("bad", "_test_integrations:missing"))
    model = tmp_path / "model.json"
    model.write_text(json.dumps(_MODEL))

    args = ("generate", "client", "--package", "example_client")
    args += ("--package-version", "1.0.0", "--model", str(model))
    assert main((*args, "--output", str(tmp_path / "output")), environ={}) == 1

    assert "Could not load integration 'bad'" in capsys.readouterr().err


def test_same_providers_for_preprocessing_planning_and_rendering() -> None:
    custom = replace(protocols.RPCV2_CBOR, protocol_id=ShapeId("example", "customRpc"))
    service: dict[str, Any] = {
        **_MODEL["shapes"]["example#Service"],
        "traits": {str(custom.protocol_id): {}},
    }
    shapes = {**_MODEL["shapes"], "example#Service": service}
    generator = ClientGenerator.from_model(
        load_model({"smithy": "2.0", "shapes": shapes}),
        ClientSettings("example", "1", None),
        protocols={custom.protocol_id: custom},
        integrations=(_DocumentPing("Ping documentation"), _ReadmeIntegration()),
    )

    assert generator.resolve() is custom
    files = generator.render()
    assert "example#customRpc" in files["src/example/_private/schemas.py"]
    assert "Ping documentation" in files["src/example/client.py"]
    assert files["LICENSE"] == "license text\n"
    assert files == generator.render()


class _ConfigFactoryIntegration(CodegenIntegration):
    def __init__(self) -> None:
        self.calls: Counter[str] = Counter()

    def matches(self, service: ServiceShape) -> bool:
        return True

    def new_config(
        self, mode: ClientMode, config: TypeReference
    ) -> tuple[_integrations.Part, ...]:
        self.calls[mode.config] += 1
        factory = f".create_{self.calls[mode.config]}"
        return ("await ", config, factory) if mode.is_async else (config, factory)


def test_client_and_generated_tests_share_one_config_factory_per_mode() -> None:
    model = deepcopy(_MODEL)
    traits = model["shapes"]["example#Service"]["traits"]
    traits["smithy.rules#endpointBdd"] = MANUAL_ENDPOINT_BDD
    traits["smithy.rules#endpointTests"] = {
        "version": "1.0",
        "testCases": [
            {
                "params": {"endpoint": "https://example.com"},
                "expect": {"endpoint": {"url": "https://example.com"}},
            }
        ],
    }
    model["shapes"]["example#Ping"]["traits"] = {
        "smithy.test#httpResponseTests": [
            {"id": "Ping", "protocol": "smithy.protocols#rpcv2Cbor", "code": 200}
        ]
    }
    earlier = Mock(spec=CodegenIntegration, wraps=_SuffixIntegration())
    earlier.new_config.return_value = ("earlier_factory",)
    integration = _ConfigFactoryIntegration()
    generator = ClientGenerator.from_model(
        load_model(model),
        ClientSettings("example", "1", None),
        integrations=(earlier, integration, _SuffixIntegration()),
    )

    files = generator.render()
    assert "return Config.create_1(" in files["src/example/client.py"]
    for path in (
        "src/example/aio/client.py",
        "tests/test_endpoints.py",
        "tests/test_rpcv2cbor_protocol.py",
    ):
        assert "await AsyncConfig.create_1(" in files[path]
    assert generator.render() == files
    assert integration.calls == {"Config": 1, "AsyncConfig": 1}


def test_render_reuses_client_planning_and_repeats_output_hooks() -> None:
    integration = Mock(spec=CodegenIntegration, wraps=_ReadmeIntegration())
    generator = ClientGenerator.from_model(
        load_model(_MODEL),
        ClientSettings("example", "1", None),
        integrations=[integration],
    )
    for render_count in (0, 1, 2):
        generator.resolve()
        if render_count:
            generator.render()
        assert integration.client_names.call_count == 1
        assert integration.client_base.call_count == 2
        assert integration.new_config.call_count == 2
        assert integration.client_plugins.call_count == 2
        assert integration.operation_plugins.call_count == 2
        assert integration.write_config.call_count == 2 * render_count
        assert integration.write_client_methods.call_count == 2 * render_count
        assert integration.write_files.call_count == render_count
        assert integration.readme.call_count == render_count


def test_generator_copies_protocol_registry_before_resolution() -> None:
    plan = ClientPlan.from_model(
        load_model(_MODEL), ClientSettings("example", "1", None)
    )
    registry = dict(protocols.DEFAULT_PROTOCOLS)
    generator = ClientGenerator(plan, protocols=registry)
    registry.clear()

    assert generator.resolve() is protocols.RPCV2_CBOR
    with pytest.raises(CodegenError, match="no supported protocol"):
        ClientGenerator(plan, protocols=registry).resolve()


def test_generator_accepts_protocol_with_unhashable_metadata() -> None:
    @dataclass(frozen=True, slots=True)
    class CustomProtocol(protocols.ProtocolContribution):
        metadata: Mapping[str, str] = field(kw_only=True)

    cbor = protocols.RPCV2_CBOR
    custom = CustomProtocol(
        cbor.protocol_id,
        cbor.protocol,
        cbor.async_protocol,
        cbor.transport,
        cbor.async_transport,
        metadata=MappingProxyType({"codec": "cbor"}),
    )
    generator = ClientGenerator.from_model(
        load_model(_MODEL),
        ClientSettings("example", "1", None),
        protocols={custom.protocol_id: custom},
    )

    assert generator.resolve() is custom
    assert "def ping(" in generator.render()["src/example/client.py"]


def test_equal_protocol_contributions_keep_distinct_client_plans() -> None:
    @dataclass(frozen=True, slots=True)
    class SharedCodec(protocols.ProtocolContribution):
        protocol_id: ShapeId = field(compare=False)

    cbor = protocols.RPCV2_CBOR
    first = SharedCodec(
        ShapeId("example", "first"),
        cbor.protocol,
        cbor.async_protocol,
        cbor.transport,
        cbor.async_transport,
    )
    second = replace(first, protocol_id=ShapeId("example", "second"))
    assert first == second
    model = deepcopy(_MODEL)
    model["shapes"]["example#Service"]["traits"] = {
        str(first.protocol_id): {},
        str(second.protocol_id): {},
    }
    settings = ClientSettings("example", "1", None)
    generator = ClientGenerator.from_model(
        load_model(model),
        settings,
        protocols={first.protocol_id: first, second.protocol_id: second},
    )

    # Explicitly selecting the second protocol must not change the default.
    context = replace(
        generator.context(), settings=replace(settings, protocol=second.protocol_id)
    )
    generator.generate(context)
    assert generator.resolve() is first


def test_endpoint_parameters_cannot_shadow_auth_fields() -> None:
    service: dict[str, Any] = {
        "type": "service",
        "traits": {
            "smithy.protocols#rpcv2Cbor": {},
            "smithy.api#httpBearerAuth": {},
            "smithy.rules#clientContextParams": {"Token": {"type": "string"}},
        },
    }
    model = load_model({"smithy": "2.0", "shapes": {"example#Service": service}})
    generator = ClientGenerator.from_model(model, ClientSettings("example", "1", None))
    with pytest.raises(CodegenError, match="config field token"):
        generator.resolve()


class _CountingIntegration(_ReadmeIntegration):
    match_calls = 0
    auth_calls = 0
    config_calls = 0
    rules_calls = 0
    readme_calls = 0

    def matches(self, service: ServiceShape) -> bool:
        self.match_calls += 1
        return True

    def auth_schemes(
        self, service: ServiceShape
    ) -> dict[ShapeId, _auth.AuthContribution]:
        self.auth_calls += 1
        return {}

    def config_fields(self, service: ServiceShape) -> tuple[str, ...]:
        self.config_calls += 1
        return ()

    def rules_extensions(
        self, service: ServiceShape
    ) -> tuple[_integrations.RulesExtension, ...]:
        self.rules_calls += 1
        return ()

    def readme(self, plan: ClientPlan, readme: str) -> str:
        self.readme_calls += 1
        return super().readme(plan, readme)


def test_resolve_once_and_generate_twice(tmp_path: Path) -> None:
    integration = _CountingIntegration()
    plan = ClientPlan.from_model(
        load_model(_MODEL), ClientSettings("example", "1", None)
    )
    generator = ClientGenerator(plan, integrations=[integration])
    assert generator.resolve() is protocols.RPCV2_CBOR
    assert integration.match_calls == integration.auth_calls == 1

    dependencies = DependencySet()
    first, second = generator.context(dependencies), generator.context()
    assert first.dependencies is dependencies
    generator.generate(first)
    assert dependencies and not second.dependencies
    generator.generate(second)
    assert integration.match_calls == integration.auth_calls == 1
    assert integration.config_calls == integration.rules_calls == 1
    assert integration.readme_calls == 2
    assert first.files.render() == first.files.render()
    first.files.commit(tmp_path / "first")
    second.files.commit(tmp_path / "second")
    assert integration.readme_calls == 2
    assert (tmp_path / "first/LICENSE").read_text() == "license text\n"
    manifest = ".smithy-python-manifest.json"
    assert (tmp_path / "first" / manifest).read_bytes() == (
        tmp_path / "second" / manifest
    ).read_bytes()


def test_context_can_select_another_supported_protocol(tmp_path: Path) -> None:
    service: dict[str, Any] = {
        "type": "service",
        "version": "2025-01-01",
        "traits": {"smithy.protocols#rpcv2Cbor": {}, "smithy.protocols#rpcv2Json": {}},
    }
    model = load_model({"smithy": "2.0", "shapes": {"example#Service": service}})
    settings = ClientSettings(
        "example", "1", None, protocol=protocols.RPCV2_CBOR.protocol_id
    )
    plan = ClientPlan.from_model(model, settings)
    registry = {
        protocols.RPCV2_CBOR.protocol_id: protocols.RPCV2_CBOR,
        protocols.RPCV2_JSON.protocol_id: replace(
            protocols.RPCV2_JSON, settings=frozenset({"version"})
        ),
    }
    integration = _CountingIntegration()
    factories = _ConfigFactoryIntegration()
    generator = ClientGenerator(
        plan, protocols=registry, integrations=[integration, factories]
    )
    assert generator.resolve() is protocols.RPCV2_CBOR
    for name, protocol_id, expected in (
        ("json", protocols.RPCV2_JSON.protocol_id, protocols.RPCV2_JSON),
        ("cbor", protocols.RPCV2_CBOR.protocol_id, protocols.RPCV2_CBOR),
        ("default", None, protocols.RPCV2_CBOR),
    ):
        context = replace(
            generator.context(),
            settings=replace(settings, protocol=protocol_id),
        )
        generator.generate(context)
        context.files.commit(tmp_path / name)
        source = (tmp_path / name / "src/example/config.py").read_text()
        assert expected.protocol.name in source
        # The client can switch protocols at runtime, so both need the version.
        assert "2025-01-01" in source
    assert integration.match_calls == integration.auth_calls == 1
    assert integration.config_calls == integration.rules_calls == 1
    assert factories.calls == {"Config": 2, "AsyncConfig": 2}


def test_external_plugin_requires_its_own_dependency(tmp_path: Path) -> None:
    class Plugin(CodegenIntegration):
        def matches(self, service: ServiceShape) -> bool:
            return True

        def client_plugins(
            self, plan: ClientPlan, mode: ClientMode, package: str
        ) -> tuple[TypeReference, ...]:
            # The client already imports many symbols from this distribution.
            return (TypeReference("customize", "smithy_core.plugins"),)

    with pytest.raises(
        CodegenError, match=r"client\.py.*smithy_core\.plugins\.customize"
    ):
        _generate(tmp_path, Plugin())
    assert not list(tmp_path.iterdir())
