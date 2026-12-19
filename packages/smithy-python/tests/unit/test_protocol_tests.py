# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false

import pytest
from smithy_python._protocol_tests import (
    _plain,
    _quote,
    _quote_bytes,
    _split_header,
    snake_case,
)
from smithy_python.aws import AWS_INTEGRATIONS
from smithy_python.clients import ClientGenerator
from smithy_python.dependencies import SMITHY_AWS_CORE, SMITHY_CBOR, SMITHY_TEST
from smithy_python.generation import ClientSettings
from smithy_python.model import load_model


@pytest.mark.parametrize(
    ("signed", "aws_enabled"), [(False, True), (True, True), (True, False)]
)
def test_protocol_test_dependencies_follow_imports(
    signed: bool, aws_enabled: bool
) -> None:
    protocol = "smithy.protocols#rpcv2Cbor"
    traits: dict[str, object] = {protocol: {}, "aws.api#service": {"sdkId": "Demo"}}
    if signed:
        traits["aws.auth#sigv4"] = {"name": "demo"}
    case = {
        "id": "Ping",
        "protocol": protocol,
        "method": "POST",
        "uri": "/service/Demo/operation/Ping",
        "body": "oA==",
        "bodyMediaType": "application/cbor",
    }
    operation_traits: dict[str, object] = {"smithy.test#httpRequestTests": [case]}
    if not aws_enabled:
        operation_traits["smithy.api#optionalAuth"] = {}
    shapes = {
        "example#Demo": {
            "type": "service",
            "traits": traits,
            "operations": [{"target": "example#Ping"}],
        },
        "example#Ping": {
            "type": "operation",
            "traits": operation_traits,
        },
    }
    generator = ClientGenerator.from_model(
        load_model({"smithy": "2.0", "shapes": shapes}),
        ClientSettings("demo", "1", None),
        integrations=AWS_INTEGRATIONS if aws_enabled else (),
    )
    context = generator.context()
    generator.generate(context)

    path = "tests/test_rpcv2cbor_protocol.py"
    requirements = context.dependencies.for_source(path)
    source = context.files.render()[path]
    uses_resolver = signed and aws_enabled
    assert ("AsyncStaticCredentialsResolver" in source) == uses_resolver
    assert (SMITHY_AWS_CORE in requirements) == uses_resolver
    if not aws_enabled:
        assert "aws_credentials_identity_resolver" not in source
        assert "aws_secret_access_key" not in source
        assert all(d.package != SMITHY_AWS_CORE.package for d in context.dependencies)
    assert SMITHY_CBOR in requirements
    assert SMITHY_TEST in requirements


@pytest.mark.parametrize(
    ("value", "http_date", "expected"),
    [
        ("a, b,c", False, ["a", "b", "c"]),
        ('"b,c", "\\"def\\"", a', False, ["b,c", '"def"', "a"]),
        (
            "Mon, 16 Dec 2019 23:48:18 GMT, Mon, 16 Dec 2019 23:48:18 GMT",
            True,
            ["Mon, 16 Dec 2019 23:48:18 GMT", "Mon, 16 Dec 2019 23:48:18 GMT"],
        ),
    ],
)
def test_list_headers_split_like_the_java_generator(
    value: str, http_date: bool, expected: list[str]
) -> None:
    assert _split_header(value, http_date) == expected


def test_test_names_are_snake_cased() -> None:
    assert (
        snake_case("RestJsonSupportsNaNFloatQueryValues_request_AllQueryStringTypes")
        == "rest_json_supports_na_n_float_query_values_request_all_query_string_types"
    )


def test_literals_escape_quotes_and_control_characters() -> None:
    assert _quote('a"b\\c\n\x01😹') == '"a\\"b\\\\c\\n\\x01😹"'
    assert _quote_bytes("é") == '"\\xc3\\xa9"'


def test_big_decimals_keep_the_digits_of_the_model() -> None:
    model = load_model(
        b'{"smithy": "2.0", "metadata": {"value": 0.100000000000000000000001}}'
    )
    value = model.metadata["value"]
    assert isinstance(value, float)
    assert _plain(value) == "0.100000000000000000000001"
