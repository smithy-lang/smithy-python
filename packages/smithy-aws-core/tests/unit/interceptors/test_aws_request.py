#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import uuid
from copy import copy
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest
from aws_sdk_signers import AWSCredentialIdentity as SignersCredentialIdentity
from smithy_aws_core.business_metrics import (
    FEATURE_IDS,
    AwsFeatureId,
    register_feature_id,
)
from smithy_aws_core.identity import AWSCredentialsIdentity
from smithy_aws_core.interceptors.aws_request import AwsRequestInterceptor
from smithy_core import URI
from smithy_core.auth import RESOLVED_IDENTITY
from smithy_core.callers import CALLER, Caller
from smithy_core.endpoints import STATIC_ENDPOINT_CONFIG
from smithy_core.interceptors import InputContext, RequestContext
from smithy_core.retries import (
    RETRY_ATTEMPT,
    RETRY_STRATEGY,
    AdaptiveRetryStrategy,
    SimpleRetryStrategy,
    StandardRetryStrategy,
)
from smithy_core.types import TypedProperties
from smithy_http import Field, Fields, HTTPRequest
from smithy_http.compression import REQUEST_COMPRESSION_ENCODING
from smithy_http.interceptors.user_agent import USER_AGENT
from smithy_http.interceptors.user_agent import (
    UserAgentInterceptor as GenericUserAgentInterceptor,
)
from smithy_http.interfaces import HTTPRequest as HTTPRequestInterface
from smithy_http.user_agent import UserAgent, UserAgentComponent

_INVOCATION_ID_HEADER = "amz-sdk-invocation-id"
_RETRY_INFO_HEADER = "amz-sdk-request"
_TRACE_ID_HEADER = "X-Amzn-Trace-Id"
_TRACE_ID = (
    "Root=1-5759e988-bd862e3fe1be46a994272793;Parent=53995c3f42cd8ad8;"
    "Sampled=1;lineage=a87bd80c:0,68fd508a:5,c512fbe3:2"
)


def _request(fields: Fields | None = None) -> HTTPRequest:
    return HTTPRequest(
        method="POST",
        destination=URI(host="example.com"),
        fields=fields if fields is not None else Fields(),
        body=b"",
    )


def _interceptor() -> AwsRequestInterceptor:
    return AwsRequestInterceptor(
        ua_suffix=None,
        ua_app_id=None,
        sdk_version="1.2.3",
        service_id="TestService",
    )


def _sign(request: HTTPRequest) -> HTTPRequestInterface:
    context = RequestContext[Any, HTTPRequest](
        request=Mock(), transport_request=request, properties=TypedProperties()
    )
    return _interceptor().modify_before_signing(context)


def _trace_header(request: HTTPRequestInterface) -> list[str] | None:
    if _TRACE_ID_HEADER not in request.fields:
        return None
    return request.fields[_TRACE_ID_HEADER].values


def _set_env(
    monkeypatch: pytest.MonkeyPatch,
    *,
    function_name: str | None = None,
    trace_id: str | None = None,
) -> None:
    for name, value in (
        ("AWS_LAMBDA_FUNCTION_NAME", function_name),
        ("_X_AMZN_TRACE_ID", trace_id),
    ):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)


def test_omits_header_outside_lambda(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch)

    assert _trace_header(_sign(_request())) is None


def test_adds_header_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id=_TRACE_ID)

    assert _trace_header(_sign(_request())) == [_TRACE_ID]


def test_omits_header_without_function_name(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, trace_id=_TRACE_ID)

    assert _trace_header(_sign(_request())) is None


def test_keeps_existing_header(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id="EnvValue")
    fields = Fields([Field(name=_TRACE_ID_HEADER, values=["OriginalValue"])])

    assert _trace_header(_sign(_request(fields))) == ["OriginalValue"]


def test_percent_encodes_control_characters(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id="first\nsecond")

    assert _trace_header(_sign(_request())) == ["first%0Asecond"]


# 0x00 is excluded: the OS rejects a null byte inside an environment variable,
# so it can never reach the interceptor.
@pytest.mark.parametrize("character", [chr(code) for code in range(0x01, 0x20)])
def test_percent_encodes_every_control_character(
    monkeypatch: pytest.MonkeyPatch, character: str
) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id=f"a{character}b")

    header = _trace_header(_sign(_request()))

    assert header is not None
    assert header[0] == f"a%{ord(character):02X}b"


def test_does_not_encode_trace_id_characters(monkeypatch: pytest.MonkeyPatch) -> None:
    trace_id = "test123-=;:+&[]{}\"'"
    _set_env(monkeypatch, function_name="some-function", trace_id=trace_id)

    assert _trace_header(_sign(_request())) == [trace_id]


def test_does_not_encode_comma(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id="a:0,b:5")

    assert _trace_header(_sign(_request())) == ["a:0,b:5"]


def test_reads_environment_on_every_request(monkeypatch: pytest.MonkeyPatch) -> None:
    interceptor = _interceptor()
    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "some-function")
    headers: list[list[str] | None] = []

    for trace_id in ("Root=1-first", "Root=1-second"):
        monkeypatch.setenv("_X_AMZN_TRACE_ID", trace_id)
        request = _request()
        context = RequestContext[Any, HTTPRequest](
            request=Mock(), transport_request=request, properties=TypedProperties()
        )
        headers.append(_trace_header(interceptor.modify_before_signing(context)))

    assert headers == [["Root=1-first"], ["Root=1-second"]]


def test_keeps_existing_header_set_with_different_case(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id="EnvValue")
    fields = Fields([Field(name="x-amzn-trace-id", values=["OriginalValue"])])

    assert _trace_header(_sign(_request(fields))) == ["OriginalValue"]


@pytest.mark.parametrize(
    "function_name,trace_id",
    [("", _TRACE_ID), ("some-function", ""), ("", "")],
)
def test_treats_empty_environment_variables_as_unset(
    monkeypatch: pytest.MonkeyPatch, function_name: str, trace_id: str
) -> None:
    _set_env(monkeypatch, function_name=function_name, trace_id=trace_id)

    assert _trace_header(_sign(_request())) is None


def test_leaves_other_fields_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, function_name="some-function", trace_id=_TRACE_ID)
    fields = Fields([Field(name="User-Agent", values=["aws-sdk-python/1.0.0"])])

    result = _sign(_request(fields))

    assert result.fields["User-Agent"].values == ["aws-sdk-python/1.0.0"]
    assert len(list(result.fields)) == 2


def _attempt(
    properties: TypedProperties,
    attempt: int = 1,
    request: HTTPRequest | None = None,
    interceptor: AwsRequestInterceptor | None = None,
) -> HTTPRequestInterface:
    properties[RETRY_ATTEMPT] = attempt
    context = RequestContext[Any, HTTPRequest](
        request=Mock(),
        transport_request=request if request is not None else _request(),
        properties=properties,
    )
    return (interceptor or _interceptor()).modify_before_signing(context)


def _invocation_id(request: HTTPRequestInterface) -> str:
    return request.fields[_INVOCATION_ID_HEADER].as_string()


def test_invocation_id_is_a_version_4_uuid() -> None:
    assert uuid.UUID(_invocation_id(_attempt(TypedProperties()))).version == 4


def test_invocation_id_is_the_same_on_every_attempt() -> None:
    properties = TypedProperties()

    ids = {_invocation_id(_attempt(properties, attempt)) for attempt in (1, 2, 3)}

    assert len(ids) == 1


def test_invocation_id_differs_between_calls() -> None:
    # One client keeps one interceptor for all of its calls.
    interceptor = _interceptor()

    first = _invocation_id(_attempt(TypedProperties(), interceptor=interceptor))
    second = _invocation_id(_attempt(TypedProperties(), interceptor=interceptor))

    assert first != second


def test_retry_headers_replace_a_callers_values() -> None:
    fields = Fields(
        [
            Field(name=_INVOCATION_ID_HEADER, values=["caller"]),
            Field(name=_RETRY_INFO_HEADER, values=["caller"]),
        ]
    )

    result = _attempt(TypedProperties(), request=_request(fields))

    assert uuid.UUID(_invocation_id(result)).version == 4
    assert result.fields[_RETRY_INFO_HEADER].as_string() == "attempt=1"


def test_omits_retry_headers_without_an_attempt_number() -> None:
    # Only the retry loop sets the attempt number.
    result = _sign(_request())

    assert _INVOCATION_ID_HEADER not in result.fields
    assert _RETRY_INFO_HEADER not in result.fields


_NO_STRATEGY = object()


def _retry_info(strategy: Any, attempt: int = 1) -> str:
    properties = TypedProperties()
    if strategy is not _NO_STRATEGY:
        properties[RETRY_STRATEGY] = strategy
    return _attempt(properties, attempt).fields[_RETRY_INFO_HEADER].as_string()


@pytest.mark.parametrize(
    "strategy",
    [
        _NO_STRATEGY,
        SimpleNamespace(),
        SimpleNamespace(max_attempts=None),
        SimpleNamespace(max_attempts=0),
        SimpleNamespace(max_attempts=True),
    ],
    ids=["no strategy", "no attribute", "None", "0", "True"],
)
def test_retry_info_omits_unknown_max(strategy: Any) -> None:
    assert _retry_info(strategy) == "attempt=1"


def test_retry_info_sends_the_attempt_and_max_attempts() -> None:
    assert _retry_info(SimpleNamespace(max_attempts=3), 2) == "attempt=2; max=3"


def test_retry_info_sends_a_max_of_1() -> None:
    assert _retry_info(SimpleNamespace(max_attempts=1)) == "attempt=1; max=1"


def _user_agent_string() -> str:
    properties = TypedProperties()
    properties[USER_AGENT] = UserAgent(
        language_metadata=[UserAgentComponent("lang", "python", "3.12")]
    )
    context = RequestContext[Any, Any](
        request=Mock(), transport_request=Mock(), properties=properties
    )
    _interceptor().read_after_serialization(context)
    return str(properties[USER_AGENT])


def test_adds_execution_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_EXECUTION_ENV", "AWS_Lambda_python3.12")
    assert "lang/python#3.12 exec-env/AWS_Lambda_python3.12" in _user_agent_string()


def test_omits_execution_env_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AWS_EXECUTION_ENV", raising=False)
    assert "exec-env/" not in _user_agent_string()


_BASE_USER_AGENT = "aws-sdk-python/1.0.0 ua/2.1 lang/python#3.12"


def _user_agent_request(user_agent: str = _BASE_USER_AGENT) -> HTTPRequest:
    # The generic user agent interceptor writes the header before signing.
    return HTTPRequest(
        method="POST",
        destination=URI(host="example.com"),
        fields=Fields([Field(name="User-Agent", values=[user_agent])]),
        body=b"",
    )


def _transmit(
    interceptor: AwsRequestInterceptor,
    properties: TypedProperties,
    request: HTTPRequest | None = None,
) -> str:
    context = RequestContext[Any, HTTPRequest](
        request=Mock(),
        transport_request=request if request is not None else _user_agent_request(),
        properties=properties,
    )
    return interceptor.modify_before_transmit(context).fields["User-Agent"].as_string()


def test_appends_business_metrics() -> None:
    properties = TypedProperties()
    register_feature_id(properties, AwsFeatureId.RETRY_MODE_STANDARD)
    register_feature_id(properties, AwsFeatureId.ENDPOINT_OVERRIDE)
    assert _transmit(_interceptor(), properties) == f"{_BASE_USER_AGENT} m/E,N"


def test_skips_business_metrics_without_user_agent_header() -> None:
    properties = TypedProperties()
    register_feature_id(properties, AwsFeatureId.ENDPOINT_OVERRIDE)
    request = HTTPRequest(
        method="POST", destination=URI(host="example.com"), fields=Fields(), body=b""
    )
    context = RequestContext[Any, HTTPRequest](
        request=Mock(), transport_request=request, properties=properties
    )

    result = _interceptor().modify_before_transmit(context)

    assert "User-Agent" not in result.fields


def test_leaves_header_unchanged_without_features() -> None:
    assert _transmit(_interceptor(), TypedProperties()) == _BASE_USER_AGENT


def test_keeps_m_prefixed_text_from_the_user() -> None:
    properties = TypedProperties()
    register_feature_id(properties, AwsFeatureId.ENDPOINT_OVERRIDE)
    request = _user_agent_request(f"{_BASE_USER_AGENT} myframework m/legacy-tag")

    user_agent = _transmit(_interceptor(), properties, request)

    assert user_agent == f"{_BASE_USER_AGENT} myframework m/legacy-tag m/N"


def test_retry_with_generic_interceptor_sends_business_metrics_once() -> None:
    # Mirrors a generated client, which runs both interceptors on every attempt.
    # A retried call must send the same User-Agent each time, with m/ only once,
    # and without removing anything the user added, such as the m/legacy-tag in
    # this test's suffix.
    generic = GenericUserAgentInterceptor()
    interceptor = AwsRequestInterceptor(
        ua_suffix="myframework m/legacy-tag",
        ua_app_id=None,
        sdk_version="1.0.0",
        service_id="svc",
    )
    properties = TypedProperties()
    generic.read_before_execution(InputContext(request=Mock(), properties=properties))
    request: Any = _user_agent_request()
    interceptor.read_after_serialization(
        RequestContext[Any, Any](
            request=Mock(), transport_request=request, properties=properties
        )
    )
    register_feature_id(properties, AwsFeatureId.ENDPOINT_OVERRIDE)

    user_agents: list[str] = []
    for _ in range(2):
        # Each attempt starts from a shallow copy, as retries do.
        context = RequestContext[Any, Any](
            request=Mock(), transport_request=copy(request), properties=properties
        )
        generic.modify_before_signing(context)
        request = interceptor.modify_before_transmit(context)
        user_agents.append(request.fields["User-Agent"].as_string())

    assert user_agents[0] == user_agents[1]
    assert user_agents[0].endswith(" myframework m/legacy-tag m/N")
    assert user_agents[0].count(" m/N") == 1


@pytest.mark.parametrize(
    ("retry_strategy", "expected"),
    [
        (StandardRetryStrategy(), [AwsFeatureId.RETRY_MODE_STANDARD]),
        (AdaptiveRetryStrategy(), [AwsFeatureId.RETRY_MODE_ADAPTIVE]),
        (SimpleRetryStrategy(), []),
        (None, []),
    ],
)
def test_registers_retry_mode(
    retry_strategy: Any, expected: list[AwsFeatureId]
) -> None:
    properties = TypedProperties()
    properties[USER_AGENT] = UserAgent()
    if retry_strategy is not None:
        properties[RETRY_STRATEGY] = retry_strategy
    context = RequestContext[Any, Any](
        request=Mock(), transport_request=Mock(), properties=properties
    )
    _interceptor().read_after_serialization(context)
    assert list(properties.get(FEATURE_IDS, {})) == expected


def test_registers_retry_mode_without_user_agent() -> None:
    properties = TypedProperties()
    properties[RETRY_STRATEGY] = StandardRetryStrategy()
    context = RequestContext[Any, Any](
        request=Mock(), transport_request=Mock(), properties=properties
    )
    _interceptor().read_after_serialization(context)
    assert list(properties[FEATURE_IDS]) == [AwsFeatureId.RETRY_MODE_STANDARD]


@dataclass
class _EndpointConfig:
    endpoint_uri: str | URI | None


@pytest.mark.parametrize(
    ("endpoint_uri", "expected"),
    [
        ("https://example.com", [AwsFeatureId.ENDPOINT_OVERRIDE]),
        (URI(host="example.com"), [AwsFeatureId.ENDPOINT_OVERRIDE]),
        (None, []),
    ],
)
def test_registers_endpoint_override(
    endpoint_uri: str | URI | None, expected: list[AwsFeatureId]
) -> None:
    properties = TypedProperties()
    properties[STATIC_ENDPOINT_CONFIG] = _EndpointConfig(endpoint_uri)
    context = RequestContext[Any, Any](
        request=Mock(), transport_request=Mock(), properties=properties
    )
    _interceptor().read_after_serialization(context)
    assert list(properties.get(FEATURE_IDS, {})) == expected


@pytest.mark.parametrize(
    "caller,expected",
    [
        pytest.param(Caller.PAGINATOR, [AwsFeatureId.PAGINATOR], id="paginator"),
        pytest.param(Caller.WAITER, [AwsFeatureId.WAITER], id="waiter"),
        pytest.param(None, [], id="direct-call"),
    ],
)
def test_registers_caller(caller: Caller | None, expected: list[AwsFeatureId]) -> None:
    properties = TypedProperties()
    if caller is not None:
        properties[CALLER] = caller
    context = RequestContext[Any, Any](
        request=Mock(), transport_request=Mock(), properties=properties
    )
    _interceptor().read_after_serialization(context)
    assert list(properties.get(FEATURE_IDS, {})) == expected


@pytest.mark.parametrize(
    "identity,expected",
    [
        (
            AWSCredentialsIdentity(
                access_key_id="akid", secret_access_key="s", account_id="123456789012"
            ),
            f"{_BASE_USER_AGENT} m/T",
        ),
        (
            AWSCredentialsIdentity(access_key_id="akid", secret_access_key="s"),
            _BASE_USER_AGENT,
        ),
        # Has no account_id field at all.
        (
            SignersCredentialIdentity(access_key_id="akid", secret_access_key="s"),
            _BASE_USER_AGENT,
        ),
        (None, _BASE_USER_AGENT),
    ],
)
def test_registers_resolved_account_id(identity: Any, expected: str) -> None:
    properties = TypedProperties()
    if identity is not None:
        properties[RESOLVED_IDENTITY] = identity
    assert _transmit(_interceptor(), properties) == expected


@pytest.mark.parametrize(
    "protocol,expected",
    [
        pytest.param("rpc-v2-cbor", f"{_BASE_USER_AGENT} m/M", id="rpcv2-cbor"),
        pytest.param("rpc-v2-json", _BASE_USER_AGENT, id="rpcv2-json"),
        pytest.param(None, _BASE_USER_AGENT, id="no-header"),
    ],
)
def test_registers_rpc_v2_cbor_protocol(protocol: str | None, expected: str) -> None:
    request = _user_agent_request()
    if protocol is not None:
        request.fields.set_field(Field(name="smithy-protocol", values=[protocol]))
    assert _transmit(_interceptor(), TypedProperties(), request) == expected


@pytest.mark.parametrize(
    "encoding,expected",
    [
        pytest.param("gzip", [AwsFeatureId.GZIP_REQUEST_COMPRESSION], id="gzip"),
        pytest.param("br", [], id="other-encoding"),
        pytest.param(None, [], id="uncompressed"),
    ],
)
def test_registers_request_compression(
    encoding: str | None, expected: list[AwsFeatureId]
) -> None:
    properties = TypedProperties()
    if encoding is not None:
        properties[REQUEST_COMPRESSION_ENCODING] = encoding
    context = RequestContext[Any, Any](
        request=Mock(), transport_request=Mock(), properties=properties
    )
    _interceptor().read_after_serialization(context)
    assert list(properties.get(FEATURE_IDS, {})) == expected
