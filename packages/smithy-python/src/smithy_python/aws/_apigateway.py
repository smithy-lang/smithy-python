# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``Accept: application/json`` header for Amazon API Gateway requests.

As in the Java generator's ``ApiGatewayIntegration``, API Gateway clients apply a
plugin that adds an interceptor. It sets the header before signing, unless the
request already has one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from .. import model as _model
from ..dependencies import SMITHY_CORE, SMITHY_HTTP
from ..integrations import ClientMode, CodegenIntegration
from ..symbols import TypeReference

if TYPE_CHECKING:
    from ..clients import ClientPlan
    from ..generation import ClientSettings, GenerationContext

__all__ = ["ApiGatewayIntegration"]


class ApiGatewayIntegration(CodegenIntegration):
    """The Accept header, for the API Gateway service."""

    def matches(self, service: _model.ServiceShape) -> bool:
        return service.id == _SERVICE_ID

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
            writer.line(
                "class _AcceptHeaderInterceptor(",
                _INTERCEPTOR,
                "[",
                _ANY,
                ", ",
                _ANY,
                ", ",
                _HTTP_REQUEST,
                ", None]):",
            )
            with writer.indent():
                writer.line(
                    '"""Sets the Accept header to application/json if not already '
                    'present."""'
                )
                writer.line()
                writer.line(
                    "def modify_before_signing(self, context: ",
                    _REQUEST_CONTEXT,
                    "[",
                    _ANY,
                    ", ",
                    _HTTP_REQUEST,
                    "]) -> ",
                    _HTTP_REQUEST,
                    ":",
                )
                with writer.indent():
                    writer.line("request = context.transport_request")
                    writer.line('if "Accept" not in request.fields:')
                    with writer.indent():
                        writer.line(
                            "request.fields.set_field(",
                            _FIELD,
                            '(name="Accept", values=["application/json"]))',
                        )
                    writer.line("return request")
            writer.line()
            writer.line()
            writer.line("def ", _PLUGIN, "(config: ", config, "):")
            with writer.indent():
                writer.line("config.interceptors.append(_AcceptHeaderInterceptor())")


def _module(package: str, mode: ClientMode) -> str:
    return f"{package}.{mode.directory.replace('/', '.')}accept_header"


_SERVICE_ID: Final = _model.ShapeId(
    "com.amazonaws.apigateway", "BackplaneControlService"
)
_PLUGIN: Final = "accept_header_plugin"
_ANY: Final = TypeReference("Any", "typing")
_INTERCEPTOR: Final = TypeReference(
    "Interceptor", "smithy_core.interceptors", dependencies=(SMITHY_CORE,)
)
_REQUEST_CONTEXT: Final = TypeReference(
    "RequestContext", "smithy_core.interceptors", dependencies=(SMITHY_CORE,)
)
_HTTP_REQUEST: Final = TypeReference(
    "HTTPRequest", "smithy_http.interfaces", dependencies=(SMITHY_HTTP,)
)
_FIELD: Final = TypeReference("Field", "smithy_http", dependencies=(SMITHY_HTTP,))
