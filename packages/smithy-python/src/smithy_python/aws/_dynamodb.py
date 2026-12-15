# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""DynamoDB's retry defaults, for DynamoDB and DynamoDB Streams clients.

As in the Java generator's ``AwsDynamoDbRetryIntegration``, clients apply a
plugin that gives the standard and adaptive retry modes DynamoDB's defaults: 4
attempts and a 25 ms backoff scale. A retry strategy or attempt count the user
sets is kept.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Final

from .. import model as _model
from ..dependencies import SMITHY_CORE
from ..integrations import ClientMode, CodegenIntegration
from ..symbols import TypeReference
from ._dependencies import SMITHY_AWS_CORE

if TYPE_CHECKING:
    from ..clients import ClientPlan
    from ..generation import ClientSettings, GenerationContext

__all__ = ["DynamoDbRetryIntegration"]


class DynamoDbRetryIntegration(CodegenIntegration):
    """DynamoDB's retry defaults, for the DynamoDB and DynamoDB Streams SDK IDs."""

    def matches(self, service: _model.ServiceShape) -> bool:
        trait = service.get_trait(_SERVICE)
        return isinstance(trait, Mapping) and trait.get("sdkId") in _SDK_IDS

    def client_plugins(
        self, plan: ClientPlan, mode: ClientMode, package: str
    ) -> tuple[TypeReference, ...]:
        del plan
        return (TypeReference(_PLUGIN, _module(package, mode)),)

    def write_files(
        self,
        context: GenerationContext[ClientSettings],
        plan: ClientPlan,
        modes: tuple[ClientMode, ClientMode],
    ) -> None:
        del plan
        package = context.settings.import_name
        for mode in modes:
            module = _module(package, mode)
            writer = context.files.python_module(
                f"src/{module.replace('.', '/')}.py", module
            )
            config = TypeReference(
                mode.config, f"{package}.{mode.directory.replace('/', '.')}config"
            )
            writer.line("_DYNAMODB_DEFAULT_MAX_ATTEMPTS = 4")
            writer.line("_DYNAMODB_DEFAULT_BACKOFF_SCALE = 0.025")
            writer.line("_DYNAMODB_DEFAULT_MAX_BACKOFF = 20")
            writer.line()
            writer.line()
            writer.line("def ", _PLUGIN, "(config: ", config, ") -> None:")
            with writer.indent():
                writer.line(
                    '"""Apply DynamoDB\'s standard and adaptive mode retry defaults '
                    'for any option left unset."""'
                )
                writer.line("retry_strategy = config.retry_strategy")
                writer.line(
                    "if retry_strategy is not None and not isinstance(retry_strategy, ",
                    _OPTIONS,
                    "):",
                )
                with writer.indent():
                    writer.line("return")
                writer.line()
                writer.line("if isinstance(retry_strategy, ", _OPTIONS, "):")
                with writer.indent():
                    writer.line(
                        "# Explicit options take precedence over separately "
                        "resolved fields."
                    )
                    writer.line("retry_mode = retry_strategy.retry_mode")
                    writer.line("max_attempts = retry_strategy.max_attempts")
                writer.line("else:")
                with writer.indent():
                    writer.line(
                        "# Fall back to the config's independently resolved retry "
                        "fields."
                    )
                    writer.line('retry_mode = config.retry_mode or "standard"')
                    writer.line("max_attempts = config.max_attempts")
                    writer.line(
                        'if config.source_of("max_attempts") == ',
                        _CONFIG_SOURCE,
                        ".DEFAULT:",
                    )
                    with writer.indent():
                        writer.line("max_attempts = None")
                writer.line()
                writer.line('if retry_mode not in ("standard", "adaptive"):')
                with writer.indent():
                    writer.line("return")
                writer.line()
                writer.line(
                    "strategy_cls = ",
                    _ADAPTIVE,
                    ' if retry_mode == "adaptive" else ',
                    _STANDARD,
                )
                writer.line("config.retry_strategy = strategy_cls(")
                with writer.indent():
                    writer.line("max_attempts=(")
                    with writer.indent():
                        writer.line("max_attempts")
                        writer.line("if max_attempts is not None")
                        writer.line("else _DYNAMODB_DEFAULT_MAX_ATTEMPTS")
                    writer.line("),")
                    writer.line("backoff_strategy=", _BACKOFF, "(")
                    with writer.indent():
                        writer.line(
                            "backoff_scale_value=_DYNAMODB_DEFAULT_BACKOFF_SCALE,"
                        )
                        writer.line("max_backoff=_DYNAMODB_DEFAULT_MAX_BACKOFF,")
                        writer.line("jitter_type=", _JITTER, ".FULL,")
                    writer.line("),")
                writer.line(")")


def _module(package: str, mode: ClientMode) -> str:
    return f"{package}.{mode.directory.replace('/', '.')}retries"


def _retries(name: str) -> TypeReference:
    return TypeReference(name, "smithy_core.retries", dependencies=(SMITHY_CORE,))


_SERVICE: Final = _model.ShapeId("aws.api", "service")
_SDK_IDS: Final = frozenset({"DynamoDB", "DynamoDB Streams"})
_PLUGIN: Final = "dynamodb_retry_plugin"
_OPTIONS: Final = _retries("RetryStrategyOptions")
_STANDARD: Final = _retries("StandardRetryStrategy")
_ADAPTIVE: Final = _retries("AdaptiveRetryStrategy")
_BACKOFF: Final = _retries("ExponentialRetryBackoffStrategy")
_JITTER: Final = _retries("ExponentialBackoffJitterType")
_CONFIG_SOURCE: Final = TypeReference(
    "ConfigSource", "smithy_aws_core.config.types", dependencies=(SMITHY_AWS_CORE,)
)
