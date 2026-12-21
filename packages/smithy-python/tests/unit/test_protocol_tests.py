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
from smithy_python.model import load_model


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
