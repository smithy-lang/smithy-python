# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Emission of HTTP protocol compliance tests from ``smithy.test`` traits.

Each request, response, and error test case of the client's protocol becomes an
async pytest test that calls the async client with a test transport. The test
values are written into the test module, so running the tests loads no model.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Final

from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import model as _model
from . import models as _models
from .symbols import (
    TypeReference,
    _name,  # pyright: ignore[reportPrivateUsage]
)

if TYPE_CHECKING:
    from .clients import ClientPlan, OperationPlan
    from .generation import ClientSettings, GenerationContext
    from .protocols import ProtocolContribution
    from .writer import PythonWriter

type _Part = str | TypeReference


def write_protocol_tests(
    context: GenerationContext[ClientSettings],
    plan: ClientPlan,
    protocol: ProtocolContribution,
    client: TypeReference,
    new_config: tuple[_Part, ...],
) -> None:
    """Register the protocol's test module when it names one.

    :param client: The async client class.
    :param new_config: The expression, without arguments, that creates the async
        client's config.
    :raises CodegenError: If a test case is malformed.
    """
    if protocol.test_module is None:
        return
    service = plan.selection.service
    assert service is not None  # noqa: S101 - ClientPlan requires a service
    context.dependencies.add(_dependencies.PYTEST)
    context.dependencies.add(_dependencies.PYTEST_ASYNCIO)
    writer = context.files.python_module(
        f"tests/{protocol.test_module}.py", f"tests.{protocol.test_module}"
    )
    writer.first_party(plan.settings.import_name)
    writer.alias("smithy_http", "HTTPResponse", "_smithy_http_HTTPResponse")
    writer.alias(
        "smithy_http.interfaces",
        "HTTPResponse",
        "_smithy_http_interfaces_HTTPResponse",
    )
    tests = _TestWriter(context, plan, service, protocol, writer, client, new_config)
    for operation in plan.operations:
        tests.write_operation(operation)
    tests.write_stubs()


def snake_case(value: str) -> str:
    """Smithy's ``CaseUtils.toSnakeCase``, which test function names use."""
    return _name(value, preserve_underscores=True)


class _TestWriter:
    def __init__(
        self,
        context: GenerationContext[ClientSettings],
        plan: ClientPlan,
        service: _model.ServiceShape,
        protocol: ProtocolContribution,
        writer: PythonWriter,
        client: TypeReference,
        new_config: tuple[_Part, ...],
    ) -> None:
        self.context = context
        self.plan = plan
        self.model = plan.model
        self.service = service
        self.protocol = protocol
        self.writer = writer
        self.client = client
        self.new_config = new_config
        self.models = f"{plan.settings.import_name}.models"

    def write_operation(self, operation: OperationPlan) -> None:
        shape = operation.operation
        for case in self._cases(shape, _REQUEST_TESTS):
            self._write_request_test(operation, case)
        for case in self._cases(shape, _RESPONSE_TESTS):
            self._write_response_test(operation, case)
        for error_id in dict.fromkeys((*shape.errors, *self.service.errors)):
            error = self.model.get_shape(error_id)
            tags = error.get_trait(_TAGS)
            if isinstance(tags, tuple) and "server-only" in tags:
                continue
            for case in self._cases(error, _RESPONSE_TESTS):
                self._write_error_test(operation, error, case)

    def write_stubs(self) -> None:
        writer = self.writer
        request = _http("HTTPRequest", "interfaces")
        client_config = _http("HTTPClientConfiguration", "interfaces")
        request_config = _http("HTTPRequestConfiguration", "interfaces")
        response = _http("HTTPResponse", "interfaces")
        response_impl = _http("HTTPResponse", "")
        writer.line()
        writer.line()
        writer.line(
            "class ", _TEST_ERROR, "(", TypeReference("ServiceError", self.models), "):"
        )
        with writer.indent():
            writer.line(
                '"""A test error that subclasses the service-error for protocol tests."""'
            )
            writer.line()
            writer.line("def __init__(self, request: ", request, "):")
            with writer.indent():
                writer.line("self.request = request")
        writer.line()
        writer.line()
        writer.line("class ", _REQUEST_CLIENT, ":")
        with writer.indent():
            writer.line(
                '"""An asynchronous HTTP client solely for testing purposes."""'
            )
            writer.line()
            writer.line("TIMEOUT_EXCEPTIONS = ()")
            writer.line("SUPPORTS_DUPLEX_STREAMING: bool = True")
            writer.line()
            writer.line(
                "def __init__(self, *, client_config: ",
                client_config,
                " | None = None):",
            )
            with writer.indent():
                writer.line("self._client_config = client_config")
            writer.line()
            writer.line("async def send(")
            with writer.indent():
                writer.line("self,")
                writer.line("request: ", request, ",")
                writer.line("*,")
                writer.line("context: ", _TYPED_PROPERTIES, " | None = None,")
                writer.line("request_config: ", request_config, " | None = None,")
            writer.line(") -> ", response, ":")
            with writer.indent():
                writer.line(
                    "# Raise the exception with the request object to bypass actual "
                    "request handling"
                )
                writer.line("raise ", _TEST_ERROR, "(request)")
        writer.line()
        writer.line()
        writer.line("class ", _RESPONSE_CLIENT, ":")
        with writer.indent():
            writer.line(
                '"""An asynchronous HTTP client solely for testing purposes."""'
            )
            writer.line()
            writer.line("TIMEOUT_EXCEPTIONS = ()")
            writer.line("SUPPORTS_DUPLEX_STREAMING: bool = True")
            writer.line()
            writer.line("def __init__(")
            with writer.indent():
                writer.line("self,")
                writer.line("*,")
                writer.line("client_config: ", client_config, " | None = None,")
                writer.line("status: int = 200,")
                writer.line("headers: list[tuple[str, str]] | None = None,")
                writer.line('body: bytes = b"",')
            writer.line("):")
            with writer.indent():
                writer.line("self._client_config = client_config")
                writer.line("self.status = status")
                writer.line(
                    "self.fields = ", _http("tuples_to_fields", ""), "(headers or [])"
                )
                writer.line("self.body = body")
            writer.line()
            writer.line("async def send(")
            with writer.indent():
                writer.line("self,")
                writer.line("request: ", request, ",")
                writer.line("*,")
                writer.line("context: ", _TYPED_PROPERTIES, " | None = None,")
                writer.line("request_config: ", request_config, " | None = None,")
            writer.line(") -> ", response_impl, ":")
            with writer.indent():
                writer.line(
                    "# Pre-construct the response from the request and return it"
                )
                writer.line("return ", response_impl, "(")
                with writer.indent():
                    writer.line("status=self.status,")
                    writer.line("fields=self.fields,")
                    writer.line("body=", _BYTES_READER, "(self.body),")
                writer.line(")")

    def _cases(
        self, shape: _model.Shape, trait: _model.ShapeId
    ) -> list[Mapping[str, _model.Node]]:
        cases = shape.get_trait(trait)
        if not isinstance(cases, tuple):
            return []
        return [
            case
            for case in cases
            if isinstance(case, Mapping)
            and case.get("protocol") == str(self.protocol.protocol_id)
            and case.get("appliesTo") in (None, "client")
        ]

    def _skipped(self, case: Mapping[str, _model.Node]) -> bool:
        tags = case.get("tags")
        return case.get("id") in self.protocol.skip_tests or (
            isinstance(tags, tuple)
            and any(tag in self.protocol.skip_tags for tag in tags)
        )

    def _write_test_block(
        self,
        case: Mapping[str, _model.Node],
        name: str,
        decorators: Sequence[tuple[_Part, ...]] = (),
    ) -> None:
        writer = self.writer
        writer.line()
        writer.line()
        if self._skipped(case):
            writer.line("@", _PYTEST_MARK, ".xfail()")
        for decorator in decorators:
            writer.line(*decorator)
        writer.line("async def test_", snake_case(name), "() -> None:")

    def _write_docs(self, case: Mapping[str, _model.Node]) -> None:
        if isinstance(docs := case.get("documentation"), str):
            _models._write_docstring(  # pyright: ignore[reportPrivateUsage]
                self.writer,
                _models._reflow(docs, joined=True),  # pyright: ignore[reportPrivateUsage]
                rewrap=False,
                escape_quotes=True,
            )

    def _write_client(self, config: Callable[[], None]) -> None:
        writer = self.writer
        writer.line("client = ", self.client, "(")
        with writer.indent():
            writer.line("config = ", *self.new_config, "(")
            with writer.indent():
                config()
                self._write_sigv4_config()
            writer.line(")")
        writer.line(")")
        writer.line()

    def _write_sigv4_config(self) -> None:
        if not self.service.has_trait(_SIGV4):
            return
        writer = self.writer
        writer.line('region="us-east-1",')
        writer.line('aws_access_key_id="test-access-key-id",')
        writer.line('aws_secret_access_key="test-secret-access-key",')
        writer.line(
            "aws_credentials_identity_resolver=",
            TypeReference(
                "AsyncStaticCredentialsResolver",
                "smithy_aws_core.aio.identity.static",
            ),
            "(),",
        )

    def _write_request_test(
        self, operation: OperationPlan, case: Mapping[str, _model.Node]
    ) -> None:
        writer = self.writer
        shape = operation.operation
        input_shape = self.model.get_shape(shape.input)
        decorators: list[tuple[_Part, ...]] = []
        if any(
            member.has_trait(_IDEMPOTENCY_TOKEN)
            for member in input_shape.members.values()
        ):
            decorators.append(
                (
                    "@",
                    TypeReference("patch", "unittest.mock"),
                    '("smithy_core._pipeline._default_idempotency_token", '
                    'new=lambda: "00000000-0000-4000-8000-000000000000")',
                )
            )
        self._write_test_block(
            case, f"{case.get('id')}_request_{shape.id.name}", decorators
        )
        host_value = case.get("host")
        host, _, path = (
            host_value if isinstance(host_value, str) else "example.com"
        ).partition("/")
        resolved = case.get("resolvedHost")
        resolved_host = (
            resolved.partition("/")[0] if isinstance(resolved, str) else host
        )
        with writer.indent():
            self._write_docs(case)

            def config() -> None:
                writer.line(f'endpoint_uri="https://{host}/{path}",')
                writer.line("transport = ", _REQUEST_CLIENT, "(),")
                writer.line(
                    "retry_strategy=",
                    TypeReference(
                        "SimpleRetryStrategy",
                        "smithy_core.retries",
                        dependencies=(_dependencies.SMITHY_CORE,),
                    ),
                    "(max_attempts=1),",
                )

            self._write_client(config)
            fail = TypeReference("fail", "pytest")
            raises = TypeReference("raises", "pytest")
            parse_qsl = TypeReference("parse_qsl", "urllib.parse")
            writer.line("try:")
            with writer.indent():
                writer.line("await client.", operation.method_name, "(")
                with writer.indent():
                    params = case.get("params")
                    self._write_keyword_arguments(
                        input_shape, params if isinstance(params, Mapping) else {}
                    )
                writer.line(")")
                writer.line(
                    fail,
                    "(",
                    _quote(f"Expected '{_TEST_ERROR}' exception to be thrown!"),
                    ")",
                )
            writer.line("except ", _TEST_ERROR, " as err:")
            with writer.indent():
                writer.line("actual = err.request")
                writer.line()
                writer.line("assert actual.method == ", _quote(_string(case, "method")))
                writer.line(
                    "assert actual.destination.path == ", _quote(_string(case, "uri"))
                )
                writer.line("assert actual.destination.host == ", _quote(resolved_host))
                writer.line()
                writer.line("query = actual.destination.query")
                writer.line(
                    'actual_query_segments: list[str] = query.split("&") if query else []'
                )
                writer.line(
                    "expected_query_segments: list[str] = ",
                    _list(_strings(case, "queryParams")),
                )
                writer.line("for expected_query_segment in expected_query_segments:")
                with writer.indent():
                    writer.line(
                        "assert expected_query_segment in actual_query_segments"
                    )
                    writer.line("actual_query_segments.remove(expected_query_segment)")
                writer.line()
                writer.line(
                    "actual_query_keys: list[str] = [k.lower() for k, v in ",
                    parse_qsl,
                    "(query)]",
                )
                writer.line(
                    "forbidden_query_keys: set[str] = set(",
                    _list(_lower(_strings(case, "forbidQueryParams"))),
                    ")",
                )
                writer.line("for forbidden_key in forbidden_query_keys:")
                with writer.indent():
                    writer.line("assert forbidden_key.lower() not in actual_query_keys")
                writer.line()
                writer.line(
                    "required_query_keys: list[str] = ",
                    _list(_lower(_strings(case, "requireQueryParams"))),
                )
                writer.line("for required_query_key in required_query_keys:")
                with writer.indent():
                    writer.line(
                        "assert required_query_key.lower() in actual_query_keys"
                    )
                    writer.line(
                        "# These are removed because the required list could require "
                        "more than one"
                    )
                    writer.line(
                        "# value. By removing each value after we assert that it's "
                        "there, we can"
                    )
                    writer.line(
                        "# effectively validate that without having to have a more "
                        "complex comparator."
                    )
                    writer.line("actual_query_keys.remove(required_query_key)")
                writer.line()
                writer.line("expected_headers: list[tuple[str, str]] = [")
                with writer.indent():
                    for key, value in self._split_headers(input_shape, case):
                        writer.line("(", _quote(key.lower()), ", ", _quote(value), "),")
                writer.line("]")
                writer.line("for expected_key, expected_val in expected_headers:")
                with writer.indent():
                    writer.line(
                        "assert expected_val in actual.fields[expected_key].values"
                    )
                writer.line()
                writer.line(
                    "forbidden_headers: set[str] = set(",
                    _list(_lower(_strings(case, "forbidHeaders"))),
                    ")",
                )
                writer.line("for forbidden_key in forbidden_headers:")
                with writer.indent():
                    writer.line("with ", raises, "(KeyError):")
                    with writer.indent():
                        writer.line("actual.fields[forbidden_key]")
                writer.line()
                writer.line(
                    "required_headers: list[str] = ",
                    _list(_lower(_strings(case, "requireHeaders"))),
                )
                writer.line("for required_key in required_headers:")
                with writer.indent():
                    writer.line(
                        "# del Fields[required_key] raises KeyError if key does not exist"
                    )
                    writer.line("del actual.fields[required_key]")
                writer.line()
                if isinstance(case.get("body"), str):
                    writer.line(
                        "actual_body_content = await ",
                        _BYTES_READER,
                        "(actual.body or b'').read()",
                    )
                    writer.line("expected_body_content = ", *self._body(case))
                    self._compare_media_blob(case)
                writer.line()
            writer.line("except Exception as err:")
            with writer.indent():
                writer.line(
                    fail,
                    f"(f\"Expected '{_TEST_ERROR}' exception to be thrown, but received "
                    '{type(err).__name__}: {err}")',
                )

    def _write_response_test(
        self, operation: OperationPlan, case: Mapping[str, _model.Node]
    ) -> None:
        writer = self.writer
        shape = operation.operation
        self._write_test_block(case, f"{case.get('id')}_response_{shape.id.name}")
        with writer.indent():
            self._write_docs(case)
            self._write_response_client(case)
            input_shape = self.model.get_shape(shape.input)
            output_shape = self.model.get_shape(shape.output)
            fail = TypeReference("fail", "pytest")
            writer.line("try:")
            with writer.indent():
                writer.line("actual = await client.", operation.method_name, "(")
                with writer.indent():
                    self._write_required_arguments(input_shape)
                writer.line(")")
            writer.line("except Exception as err:")
            with writer.indent():
                writer.line(
                    fail,
                    '(f"Expected a valid response, but received: '
                    '{type(err).__name__}: {err}")',
                )
            writer.line("else:")
            with writer.indent():
                params = case.get("params")
                writer.line(
                    "expected = ",
                    *self._value(output_shape, params if params is not None else {}),
                )
                writer.line()
                self._assert_response_equal(case, output_shape)

    def _write_error_test(
        self,
        operation: OperationPlan,
        error: _model.Shape,
        case: Mapping[str, _model.Node],
    ) -> None:
        writer = self.writer
        shape = operation.operation
        self._write_test_block(case, f"{case.get('id')}_error_{shape.id.name}")
        with writer.indent():
            self._write_docs(case)
            self._write_response_client(case)
            input_shape = self.model.get_shape(shape.input)
            fail = TypeReference("fail", "pytest")
            name = error.id.name
            writer.line("try:")
            with writer.indent():
                writer.line("await client.", operation.method_name, "(")
                with writer.indent():
                    self._write_required_arguments(input_shape)
                writer.line(")")
                writer.line(
                    fail, "(", _quote(f"Expected '{name}' exception to be thrown!"), ")"
                )
            writer.line("except Exception as err:")
            with writer.indent():
                writer.line("if type(err).__name__ != ", _quote(name), ":")
                with writer.indent():
                    writer.line(
                        fail,
                        f"(f\"Expected '{name}' exception to be thrown, but received "
                        '{type(err).__name__}: {err}")',
                    )

    def _write_response_client(self, case: Mapping[str, _model.Node]) -> None:
        writer = self.writer
        headers = case.get("headers")

        def config() -> None:
            writer.line('endpoint_uri="https://example.com",')
            writer.line("transport = ", _RESPONSE_CLIENT, "(")
            with writer.indent():
                writer.line(f"status={case.get('code')},")
                writer.line(
                    "headers=",
                    _list(
                        [
                            f"({_quote(key)},{_quote(value)})"
                            for key, value in (
                                sorted(headers.items())
                                if isinstance(headers, Mapping)
                                else ()
                            )
                            if isinstance(value, str)
                        ]
                    ),
                    ",",
                )
                writer.line("body=", *self._body(case), ",")
            writer.line("),")

        self._write_client(config)

    def _body(self, case: Mapping[str, _model.Node]) -> tuple[_Part, ...]:
        body = case.get("body")
        body = body if isinstance(body, str) else ""
        if case.get("bodyMediaType") == "application/cbor":
            return (
                self.writer.import_module("base64"),
                ".b64decode(b",
                _quote(body),
                ")",
            )
        return ("b", _quote_bytes(body))

    def _compare_media_blob(self, case: Mapping[str, _model.Node]) -> None:
        writer = self.writer
        media_type = case.get("bodyMediaType")
        content_type = (
            media_type if isinstance(media_type, str) else "application/octet-stream"
        )
        if content_type == "application/json" or content_type.endswith("+json"):
            json = writer.import_module("json")
            writer.line(
                "actual_body = ",
                json,
                '.loads(actual_body_content) if actual_body_content else ""',
            )
            writer.line("expected_body = ", json, ".loads(expected_body_content)")
            writer.line("assert actual_body == expected_body")
            writer.line()
            return
        if content_type == "application/cbor":
            self.context.dependencies.add(_dependencies.SMITHY_CBOR)
            self.context.dependencies.add(_dependencies.SMITHY_TEST)
            loads = TypeReference("loads", "smithy_cbor")
            self.writer.alias("smithy_cbor", "loads", "_cbor_loads")
            writer.line("actual_body: ", _ANY, " = (")
            with writer.indent():
                writer.line(
                    loads, "(actual_body_content) if actual_body_content else {}"
                )
            writer.line(")")
            writer.line("expected_body: ", _ANY, " = (")
            with writer.indent():
                writer.line(
                    loads, "(expected_body_content) if expected_body_content else {}"
                )
            writer.line(")")
            writer.line("assert ", _deep_equal(), "(actual_body, expected_body)")
            writer.line()
            return
        if content_type == "application/xml" or content_type.endswith("+xml"):
            self.context.dependencies.add(_dependencies.SMITHY_TEST)
            writer.line(
                "assert ",
                TypeReference("xml_equal", "smithy_test"),
                "(actual_body_content, expected_body_content)",
            )
            writer.line()
            return
        if content_type == "application/x-www-form-urlencoded":
            parse_qsl = TypeReference("parse_qsl", "urllib.parse")
            writer.line(
                "actual_params = sorted(",
                parse_qsl,
                "(actual_body_content.decode(), keep_blank_values=True))",
            )
            writer.line(
                "expected_params = sorted(",
                parse_qsl,
                "(expected_body_content.decode(), keep_blank_values=True))",
            )
            writer.line("assert actual_params == expected_params")
            writer.line()
            return
        writer.line("assert actual_body_content == expected_body_content")
        writer.line()

    def _assert_response_equal(
        self, case: Mapping[str, _model.Node], output: _model.Shape
    ) -> None:
        writer = self.writer
        stream = next(
            (
                member
                for member in output.members.values()
                if member.has_trait(_HTTP_PAYLOAD)
                and self.model.get_target(member).has_trait(_STREAMING)
            ),
            None,
        )
        if stream is None:
            writer.line("assert ", _deep_equal(), "(actual, expected)")
            return
        for member in output.members.values():
            name = self.plan.symbols.member_name(member.id)
            if member is stream:
                writer.line(
                    "assert isinstance(actual.",
                    name,
                    ", ",
                    TypeReference("AsyncByteStream", "smithy_core.aio.interfaces"),
                    ")",
                )
                writer.line(f"actual_body_content = await actual.{name}.read()")
                writer.line(
                    "expected_body_content = await ",
                    _BYTES_READER,
                    f'(expected.{name} or b"").read()',
                )
                writer.line()
                self._compare_media_blob(case)
                continue
            writer.line("assert ", _deep_equal(), f"(actual.{name}, expected.{name})")

    def _write_required_arguments(self, input_shape: _model.Shape) -> None:
        arguments: dict[str, _model.Node] = {
            name: self._placeholder(self.model.get_target(member))
            for name, member in input_shape.members.items()
            if self._is_parameter(member) and self._must_be_set(input_shape, member)
        }
        self._write_keyword_arguments(input_shape, arguments)

    def _placeholder(self, shape: _model.Shape) -> _model.Node:
        kind = shape.type
        if kind is _model.ShapeType.BOOLEAN:
            return False
        if kind in _NUMBERS or kind is _model.ShapeType.TIMESTAMP:
            return 0
        if kind in (_model.ShapeType.ENUM, _model.ShapeType.INT_ENUM):
            member = next(iter(shape.members.values()))
            return member.get_trait(_ENUM_VALUE)
        if kind is _model.ShapeType.LIST:
            return ()
        if kind is _model.ShapeType.MAP:
            return {}
        if kind is _model.ShapeType.STRUCTURE:
            return {
                name: self._placeholder(self.model.get_target(member))
                for name, member in shape.members.items()
                if member.has_trait(_REQUIRED)
                and not member.has_trait(_DEFAULT)
                and not self.model.get_target(member).has_trait(_DEFAULT)
            }
        if kind is _model.ShapeType.UNION:
            name, member = next(iter(shape.members.items()))
            return {name: self._placeholder(self.model.get_target(member))}
        return "x"

    def _is_parameter(self, member: _model.MemberShape) -> bool:
        target = self.model.get_target(member)
        return not (
            target.type is _model.ShapeType.UNION and target.has_trait(_STREAMING)
        )

    def _must_be_set(self, shape: _model.Shape, member: _model.MemberShape) -> bool:
        target = self.model.get_target(member)
        if (
            (target.type is _model.ShapeType.BLOB and target.has_trait(_STREAMING))
            or not member.has_trait(_REQUIRED)
            or member.has_trait(_DEFAULT)
            or target.has_trait(_DEFAULT)
            or member.has_trait(_CLIENT_OPTIONAL)
        ):
            return False
        return not (
            (
                member.has_trait(_IDEMPOTENCY_TOKEN)
                or target.has_trait(_IDEMPOTENCY_TOKEN)
            )
            and shape.id
            in {operation.operation.input for operation in self.plan.operations}
        )

    def _write_keyword_arguments(
        self, shape: _model.Shape, node: Mapping[str, _model.Node]
    ) -> None:
        for member_name, member in shape.members.items():
            if member_name not in node:
                continue
            target = self.model.get_target(member)
            value = self._value(target, node[member_name])
            if target.type is _model.ShapeType.DOCUMENT:
                value = (_DOCUMENT, "(", *value, ")")
            self.writer.line(
                self.plan.symbols.member_name(member.id), " = ", *value, ","
            )

    def _value(self, shape: _model.Shape, node: _model.Node) -> tuple[_Part, ...]:
        """The Python expression of a node value of a shape, on one line."""
        if node is None:
            return ("None",)
        if isinstance(node, bool):
            return ("True" if node else "False",)
        if isinstance(node, int | float):
            return self._number(shape, node)
        if isinstance(node, str):
            return self._string(shape, node)
        if isinstance(node, tuple):
            target = (
                self.model.get_target(shape.members["member"])
                if shape.type is _model.ShapeType.LIST
                else shape
            )
            items: list[_Part] = []
            for element in node:
                items.extend((*self._value(target, element), ", "))
            if (
                shape.type is _model.ShapeType.LIST
                and target.type is _model.ShapeType.DOCUMENT
            ):
                return (_DOCUMENT, "([", *items, "])")
            return ("[", *items, "]")
        kind = shape.type
        if kind is _model.ShapeType.STRUCTURE:
            return self._structure(shape, node)
        if kind is _model.ShapeType.MAP:
            value_shape = self.model.get_target(shape.members["value"])
            items = []
            for key, value in node.items():
                rendered = self._value(value_shape, value)
                if value_shape.type is _model.ShapeType.DOCUMENT:
                    rendered = (_DOCUMENT, "(", *rendered, ")")
                items.extend((_quote(key), ": ", *rendered, ","))
            return ("{", *items, "}")
        if kind is _model.ShapeType.UNION:
            if len(node) != 1:
                raise _exceptions.CodegenError("exactly 1 named member must be set.")
            ((key, value),) = node.items()
            member = shape.members.get(key)
            if member is None:
                raise _exceptions.CodegenError(f"unknown member: {key}")
            variant = TypeReference(
                self.plan.symbols.union_variant_name(member.id), self.models
            )
            return (
                variant,
                "(value = ",
                *self._value(self.model.get_target(member), value),
                ")",
            )
        if kind is _model.ShapeType.DOCUMENT:
            items = []
            for key, value in node.items():
                items.extend((_quote(key), ": ", *self._value(shape, value), ","))
            return ("{", *items, "}")
        raise _exceptions.CodegenError(f"unexpected input shape: {kind}")

    def _structure(
        self, shape: _model.Shape, node: Mapping[str, _model.Node]
    ) -> tuple[_Part, ...]:
        parts: list[_Part] = [
            TypeReference(
                "Unit"
                if shape.id == _UNIT
                else self.plan.symbols.declaration_name(shape.id),
                self.models,
            ),
            "(",
        ]
        outputs = {operation.operation.output for operation in self.plan.operations}
        for member_name, member in shape.members.items():
            target = self.model.get_target(member)
            value = node.get(member_name)
            if member_name not in node:
                # An empty body and a missing one can't be told apart.
                if (
                    shape.id in outputs
                    and member.has_trait(_HTTP_PAYLOAD)
                    and target.type in (_model.ShapeType.BLOB, _model.ShapeType.STRING)
                ):
                    value = ""
                else:
                    continue
            rendered = self._value(target, value)
            if target.type is _model.ShapeType.DOCUMENT:
                rendered = (_DOCUMENT, "(", *rendered, ")")
            parts.extend(
                (self.plan.symbols.member_name(member.id), " = ", *rendered, ",")
            )
        parts.append(")")
        return tuple(parts)

    def _number(self, shape: _model.Shape, node: int | float) -> tuple[_Part, ...]:
        kind = shape.type
        if kind is _model.ShapeType.TIMESTAMP:
            return self._datetime(
                datetime.fromtimestamp(0, UTC)
                + timedelta(milliseconds=int(node * 1000))
            )
        if kind in (_model.ShapeType.FLOAT, _model.ShapeType.DOUBLE):
            return (f"float({_java_number(node)})",)
        if kind is _model.ShapeType.BIG_DECIMAL:
            return (TypeReference("Decimal", "decimal"), "(", _quote(_plain(node)), ")")
        return (_java_number(node),)

    def _string(self, shape: _model.Shape, node: str) -> tuple[_Part, ...]:
        kind = shape.type
        if kind is _model.ShapeType.BLOB:
            return ("b", _quote_bytes(node))
        if kind in (_model.ShapeType.FLOAT, _model.ShapeType.DOUBLE):
            value = {"NaN": "nan", "Infinity": "inf", "-Infinity": "-inf"}.get(node)
            if value is None:
                raise _exceptions.CodegenError(f"Invalid value: {node}")
            return (f'float("{value}")',)
        return (_quote(node),)

    def _datetime(self, value: datetime) -> tuple[_Part, ...]:
        return (
            TypeReference("datetime", "datetime"),
            f"({value.year}, {value.month}, {value.day}, {value.hour}, "
            f"{value.minute}, {value.second}, {value.microsecond}, ",
            TypeReference("timezone", "datetime"),
            ".utc)",
        )

    def _split_headers(
        self, input_shape: _model.Shape, case: Mapping[str, _model.Node]
    ) -> list[tuple[str, str]]:
        headers = case.get("headers")
        if not isinstance(headers, Mapping):
            return []
        raw_params = case.get("params")
        params: Mapping[str, _model.Node] = (
            raw_params if isinstance(raw_params, Mapping) else {}
        )
        bindings = {
            location: (name, member)
            for name, member in input_shape.members.items()
            if isinstance(location := member.get_trait(_HTTP_HEADER), str)
            and self.model.get_target(member).type is _model.ShapeType.LIST
        }
        pairs: list[tuple[str, str]] = []
        for key, value in sorted(headers.items()):
            if not isinstance(value, str):
                continue
            if key not in bindings:
                pairs.append((key, value))
                continue
            name, member = bindings[key]
            param = params.get(name)
            if isinstance(param, tuple) and len(param) == 1:
                pairs.append((key, value))
            list_shape = self.model.get_target(member)
            item = self.model.get_target(list_shape.members["member"])
            http_date = item.type is _model.ShapeType.TIMESTAMP and (
                _timestamp_format(member, item) in (None, "http-date")
            )
            try:
                pairs.extend((key, entry) for entry in _split_header(value, http_date))
            except ValueError as error:
                raise _exceptions.CodegenError(
                    f"Failed to split header in protocol test {case.get('id')} - "
                    f"`{key}`: `{value}` - {error}"
                ) from None
        return pairs


def _timestamp_format(member: _model.MemberShape, target: _model.Shape) -> str | None:
    for shape in (member, target):
        if isinstance(value := shape.get_trait(_TIMESTAMP_FORMAT), str):
            return value
    return None


def _split_header(value: str, http_date: bool) -> list[str]:
    """Split a list header the way the Java generator's protocol tests do."""
    entries: list[str] = []
    position = 0
    length = len(value)

    def ws() -> None:
        nonlocal position
        while position < length and value[position] in " \t":
            position += 1

    def expect(char: str) -> None:
        nonlocal position
        if position >= length or value[position] != char:
            raise ValueError(f"Expected {char!r} at {position}")
        position += 1

    def until_comma() -> None:
        nonlocal position
        while position < length and value[position] != ",":
            position += 1

    ws()
    while position < length:
        if value[position] == '"':
            expect('"')
            chars: list[str] = []
            while position < length and value[position] != '"':
                if value[position] == "\\":
                    position += 1
                chars.append(value[position])
                position += 1
            expect('"')
            entries.append("".join(chars))
        else:
            start = position
            until_comma()
            if http_date:
                expect(",")
                until_comma()
            entries.append(value[start:position].strip())
        ws()
        if position < length:
            expect(",")
            ws()
    return entries


def _http(name: str, module: str) -> TypeReference:
    return TypeReference(
        name,
        f"smithy_http.{module}" if module else "smithy_http",
        dependencies=(_dependencies.SMITHY_HTTP,),
    )


def _deep_equal() -> TypeReference:
    return TypeReference(
        "deep_equal", "smithy_test", dependencies=(_dependencies.SMITHY_TEST,)
    )


def _string(case: Mapping[str, _model.Node], key: str) -> str:
    value = case.get(key)
    return value if isinstance(value, str) else ""


def _strings(case: Mapping[str, _model.Node], key: str) -> list[str]:
    value = case.get(key)
    return (
        [item for item in value if isinstance(item, str)]
        if isinstance(value, tuple)
        else []
    )


def _lower(values: list[str]) -> list[str]:
    return [value.lower() for value in values]


def _list(items: Sequence[str]) -> str:
    return (
        "["
        + ",".join(item if item.startswith("(") else _quote(item) for item in items)
        + "]"
    )


def _quote(value: str) -> str:
    """A double-quoted literal escaped as the Java generator's ``$S`` escapes it."""
    escaped: list[str] = []
    for char in value:
        if char in _ESCAPES:
            escaped.append(_ESCAPES[char])
        elif ord(char) < 0x20:
            escaped.append(f"\\x{ord(char):02x}")
        else:
            escaped.append(char)
    return '"' + "".join(escaped) + '"'


def _quote_bytes(value: str) -> str:
    """A bytes literal's quoted part, with non-ASCII text encoded as UTF-8."""
    escaped: list[str] = []
    for char in value:
        if ord(char) > 0x7F:
            escaped.extend(f"\\x{byte:02x}" for byte in char.encode())
        elif char in _ESCAPES:
            escaped.append(_ESCAPES[char])
        elif ord(char) < 0x20:
            escaped.append(f"\\x{ord(char):02x}")
        else:
            escaped.append(char)
    return '"' + "".join(escaped) + '"'


def _java_number(value: int | float) -> str:
    if isinstance(value, int):
        return str(value)
    text = repr(value)
    return text


def _plain(value: int | float) -> str:
    """The plain text of a number, as Java's ``BigDecimal.toPlainString`` writes it."""
    text: object = getattr(value, "text", None)
    decimal = Decimal(text if isinstance(text, str) else repr(value))
    return format(decimal, "f")


_ESCAPES: Final = {
    '"': '\\"',
    "\\": "\\\\",
    "\n": "\\n",
    "\t": "\\t",
    "\r": "\\r",
    "\b": "\\b",
    "\f": "\\f",
}
_REQUEST_TESTS: Final = _model.ShapeId("smithy.test", "httpRequestTests")
_RESPONSE_TESTS: Final = _model.ShapeId("smithy.test", "httpResponseTests")
_TAGS: Final = _model.ShapeId("smithy.api", "tags")
_UNIT: Final = _model.ShapeId("smithy.api", "Unit")
_SIGV4: Final = _model.ShapeId("aws.auth", "sigv4")
_IDEMPOTENCY_TOKEN: Final = _model.ShapeId("smithy.api", "idempotencyToken")
_HTTP_PAYLOAD: Final = _model.ShapeId("smithy.api", "httpPayload")
_HTTP_HEADER: Final = _model.ShapeId("smithy.api", "httpHeader")
_STREAMING: Final = _model.ShapeId("smithy.api", "streaming")
_REQUIRED: Final = _model.ShapeId("smithy.api", "required")
_DEFAULT: Final = _model.ShapeId("smithy.api", "default")
_CLIENT_OPTIONAL: Final = _model.ShapeId("smithy.api", "clientOptional")
_ENUM_VALUE: Final = _model.ShapeId("smithy.api", "enumValue")
_TIMESTAMP_FORMAT: Final = _model.ShapeId("smithy.api", "timestampFormat")
_NUMBERS: Final = frozenset(
    {
        _model.ShapeType.BYTE,
        _model.ShapeType.SHORT,
        _model.ShapeType.INTEGER,
        _model.ShapeType.LONG,
        _model.ShapeType.FLOAT,
        _model.ShapeType.DOUBLE,
        _model.ShapeType.BIG_INTEGER,
        _model.ShapeType.BIG_DECIMAL,
    }
)
_TEST_ERROR: Final = "TestHttpServiceError"
_REQUEST_CLIENT: Final = "RequestTestHTTPClient"
_RESPONSE_CLIENT: Final = "ResponseTestHTTPClient"
_ANY: Final = TypeReference("Any", "typing")
_DOCUMENT: Final = TypeReference(
    "Document", "smithy_core.documents", dependencies=(_dependencies.SMITHY_CORE,)
)
_TYPED_PROPERTIES: Final = TypeReference(
    "TypedProperties",
    "smithy_core.interfaces",
    dependencies=(_dependencies.SMITHY_CORE,),
)
_BYTES_READER: Final = TypeReference(
    "AsyncBytesReader",
    "smithy_core.aio.types",
    dependencies=(_dependencies.SMITHY_CORE,),
)
_PYTEST_MARK: Final = TypeReference(
    "mark", "pytest", dependencies=(_dependencies.PYTEST,)
)
