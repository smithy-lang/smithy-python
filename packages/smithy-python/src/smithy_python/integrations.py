# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Extension points that let a provider change the code generated from a model.

A [`CodegenIntegration`][smithy_python.integrations.CodegenIntegration] overrides only
the hooks it needs. The hooks today change generated clients: an integration can rename
the clients and configs, replace the config classes, add client plugins and modules, and
change how a client creates its default config. Integrations keep provider code, such as
AWS config resolution, out of the core generator.

Packages outside smithy-python add integrations by registering them as entry points
in the `smithy_python.integrations` group. The CLI loads them after the built-in
AWS integrations.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from importlib.metadata import entry_points
from typing import TYPE_CHECKING, Final

from ._endpoints import RulesExtension
from .exceptions import CodegenError
from .symbols import TypeReference

if TYPE_CHECKING:
    from . import _auth, _endpoints
    from . import model as _model
    from ._endpoints import ClientContextField
    from .clients import ClientPlan, OperationPlan
    from .generation import ClientSettings, GenerationContext
    from .writer import PythonWriter

__all__ = [
    "INTEGRATIONS_ENTRY_POINT_GROUP",
    "ClientMode",
    "ClientNames",
    "CodegenIntegration",
    "ConfigPlan",
    "Part",
    "RulesExtension",
    "load_integrations",
]

INTEGRATIONS_ENTRY_POINT_GROUP: Final = "smithy_python.integrations"
"""The entry point group that installed packages register client integrations in."""

type Part = str | TypeReference
"""A piece of a generated line."""


@dataclass(frozen=True, slots=True)
class ClientNames:
    """The client and config class names of a generated package."""

    client: str
    config: str
    async_client: str
    async_config: str


@dataclass(frozen=True, slots=True)
class ClientMode:
    """Names and runtime types that differ between the sync and async client."""

    directory: str
    """The package-relative directory of the mode's modules, `""` or `"aio/"`."""

    config: str
    client: str
    client_base: TypeReference
    protocol: TypeReference
    transport: TypeReference
    transport_type: TypeReference
    auth_scheme: TypeReference
    endpoint_resolver: tuple[TypeReference, ...]
    is_async: bool


@dataclass(frozen=True, slots=True)
class ConfigPlan:
    """Everything a config class for one mode is built from."""

    plan: ClientPlan
    service: _model.ServiceShape
    mode: ClientMode
    endpoints: _endpoints.EndpointPlan
    bdd: TypeReference
    """The `BDD` constant of the generated endpoints module."""

    auth_schemes: tuple[_auth.AuthContribution, ...]
    """The supported auth schemes the service models, in shape ID order."""

    protocol_settings: str
    """The name of the module-level `ProtocolSettings` constant."""

    protocol_fields: frozenset[str] = frozenset()
    """The optional `ProtocolSettings` fields the service's protocols read."""

    host_prefix: bool = False
    """Whether an operation has an endpoint host prefix, so the config has
    `disable_host_prefix_injection`."""

    request_compression: bool = False
    """Whether an operation has the `requestCompression` trait, so the config has
    `disable_request_compression` and `request_min_compression_size_bytes`."""


class CodegenIntegration:
    """Changes the Python code generated from a model.

    The hooks today change generated clients, for the services `matches`
    accepts. Every method has a default that changes nothing, so an integration
    overrides only what it needs.

    During preprocessing, `matches` sees the service as transformed so far.
    The generator matches again against the normalized service. It reuses
    those matches and the results of `client_names`, `auth_schemes`,
    `config_fields`, `rules_extensions` and `client_context_field` across renders.

    For each protocol and package, the generator plans `client_base`,
    `client_plugins` and `new_config` once per mode and `operation_plugins`
    once per operation in that mode. Generated tests use the same async config
    factory as the client. Hooks that write code, files or test settings run
    on every render.
    """

    def matches(self, service: _model.ServiceShape) -> bool:
        """Whether the integration applies to a service."""
        del service
        return False

    def preprocess_model(
        self, model: _model.Model, service: _model.ServiceShape
    ) -> _model.Model:
        """The model to generate the service's clients from.

        Integrations apply in order, each given the model so far, before the
        client is planned.
        """
        del service
        return model

    def client_names(
        self, service: _model.ServiceShape, names: ClientNames
    ) -> ClientNames:
        """The class names of the service's clients and configs."""
        del service
        return names

    def auth_schemes(
        self, service: _model.ServiceShape
    ) -> Mapping[_model.ShapeId, _auth.AuthContribution]:
        """Auth schemes the integration supports, by auth trait ID.

        Once per client generator, matching integrations add to the core schemes
        in order. Later contributions replace earlier ones with the same ID.
        Validation, endpoint planning and rendering share the result.
        """
        del service
        return {}

    def config_fields(self, service: _model.ServiceShape) -> Collection[str]:
        """Config fields the integration declares, which a client context
        parameter's field must not take."""
        del service
        return ()

    def client_context_field(
        self, service: _model.ServiceShape, field: ClientContextField
    ) -> ClientContextField:
        """The config field for a `clientContextParams` entry.

        An integration may rename the field, which the endpoint rules then read,
        or give it a resolver. Integrations apply in order.
        """
        del service
        return field

    def write_config(self, writer: PythonWriter, config: ConfigPlan) -> bool:
        """Write the mode's config class in place of the core one.

        Returns:
            Whether the integration wrote the class.
        """
        del writer, config
        return False

    def new_config(
        self, mode: ClientMode, config: TypeReference
    ) -> tuple[Part, ...] | None:
        """The callable that creates a default config, called with keyword fields.

        A client calls it with no arguments when it has no config. An async mode
        may begin the parts with `"await "`. The last non-None result wins.
        If no integration supplies a factory, the client calls the config class.
        """
        del mode, config
        return None

    def rules_extensions(
        self, service: _model.ServiceShape
    ) -> tuple[RulesExtension, ...]:
        """Rules extensions the default endpoint resolver uses.

        Their functions join the standard library the rules may call.
        """
        del service
        return ()

    def endpoint_test_config(
        self, service: _model.ServiceShape
    ) -> Mapping[str, tuple[Part, ...]]:
        """Config fields every generated endpoint test sets, as expressions.

        A config that resolves from the environment, for example, may need a
        region and credentials. A test case's own fields replace these.
        """
        del service
        return {}

    def endpoint_test_builtin(
        self, service: _model.ServiceShape, builtin: str, value: _model.Node
    ) -> tuple[str, tuple[Part, ...]] | None:
        """The config field and expression that set a built-in in an endpoint test.

        None if the integration doesn't set the built-in. A test case that sets a
        built-in no integration sets, to a value other than its default, is
        skipped.
        """
        del service, builtin, value
        return None

    def smoke_test_config(
        self, service: _model.ServiceShape, case: Mapping[str, _model.Node]
    ) -> tuple[Mapping[str, _model.Node], tuple[str, ...]] | None:
        """The config fields a smoke test case's vendor params set.

        Returns the fields and the reasons the case can't run, or None if the
        integration doesn't read the case's vendor params shape. The first
        integration that returns a config wins.
        """
        del service, case
        return None

    def write_client_methods(
        self,
        writer: PythonWriter,
        plan: ClientPlan,
        mode: ClientMode,
        config: TypeReference,
    ) -> None:
        """Write extra methods at the end of the mode's client class.

        Args:
            config: The mode's config class.
        """
        del writer, plan, mode, config

    def client_base(self, mode: ClientMode) -> TypeReference | None:
        """The base class of the mode's client, in place of the core one.

        None keeps the base. The first integration that returns one wins.
        """
        del mode
        return None

    def client_plugins(
        self, plan: ClientPlan, mode: ClientMode, package: str
    ) -> tuple[TypeReference, ...]:
        """Plugins every client of the mode applies, before the core ones."""
        del plan, mode, package
        return ()

    def operation_plugins(
        self, plan: ClientPlan, mode: ClientMode, operation: OperationPlan
    ) -> tuple[TypeReference, ...]:
        """Plugins the mode's client applies to every call of the operation.

        They apply after the client's plugins and before the caller's. Waiters
        call the operation method, so their calls apply them too.
        """
        del plan, mode, operation
        return ()

    def write_files(
        self,
        context: GenerationContext[ClientSettings],
        plan: ClientPlan,
        modes: tuple[ClientMode, ClientMode],
    ) -> None:
        """Register any extra modules or files, such as the modules of client
        plugins."""
        del context, plan, modes

    def readme(self, plan: ClientPlan, readme: str) -> str:
        """The Markdown body of the package's `README.md`.

        Integrations apply in order, each given the body so far. The generated-file
        notice is added above the result.

        Args:
            readme: The body the core generator or an earlier integration wrote.
        """
        del plan
        return readme


def load_integrations(
    group: str = INTEGRATIONS_ENTRY_POINT_GROUP,
) -> tuple[CodegenIntegration, ...]:
    """Load the client integrations that installed packages register.

    A package registers an integration as an entry point in the group, naming a
    [`CodegenIntegration`][smithy_python.integrations.CodegenIntegration] subclass,
    which is created with no arguments, or an instance. Integrations are returned in
    entry point name order, so generation doesn't depend on install order.

    Args:
        group: The entry point group to load.

    Raises:
        CodegenError: If an entry point fails to load or names something else.
    """
    loaded: list[CodegenIntegration] = []
    for entry_point in sorted(entry_points(group=group), key=lambda e: e.name):
        try:
            target: object = entry_point.load()
            integration = target() if isinstance(target, type) else target
        except Exception as error:
            raise CodegenError(
                f"Could not load integration {entry_point.name!r} "
                f"({entry_point.value}): {error}"
            ) from error
        if not isinstance(integration, CodegenIntegration):
            raise CodegenError(
                f"Integration {entry_point.name!r} ({entry_point.value}) is not a "
                "CodegenIntegration"
            )
        loaded.append(integration)
    return tuple(loaded)
