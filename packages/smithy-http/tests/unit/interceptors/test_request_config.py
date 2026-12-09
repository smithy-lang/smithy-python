#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

from smithy_core.interceptors import InputContext
from smithy_core.types import TypedProperties
from smithy_http.interceptors.request_config import RequestConfigInterceptor
from smithy_http.interfaces import HTTP_REQUEST_CONFIG, HTTPRequestConfiguration


def _run(properties: TypedProperties) -> TypedProperties:
    RequestConfigInterceptor().read_before_execution(
        InputContext(request=Mock(), properties=properties)
    )
    return properties


def _with_config(**config: Any) -> TypedProperties:
    return TypedProperties({"config": SimpleNamespace(**config)})


def test_sets_the_property_from_the_config() -> None:
    request_config = HTTPRequestConfiguration(read_timeout=2)

    properties = _run(_with_config(http_request_config=request_config))

    assert properties[HTTP_REQUEST_CONFIG] is request_config


def test_leaves_the_property_unset_when_the_config_sets_none() -> None:
    properties = _run(_with_config(http_request_config=None))

    assert HTTP_REQUEST_CONFIG not in properties


def test_leaves_the_property_unset_when_the_config_has_no_field() -> None:
    properties = _run(_with_config())

    assert HTTP_REQUEST_CONFIG not in properties


def test_leaves_the_property_unset_without_a_config() -> None:
    properties = _run(TypedProperties())

    assert HTTP_REQUEST_CONFIG not in properties


def test_keeps_a_value_already_in_the_context() -> None:
    already_set = HTTPRequestConfiguration(read_timeout=1)
    properties = _with_config(
        http_request_config=HTTPRequestConfiguration(read_timeout=2)
    )
    properties[HTTP_REQUEST_CONFIG] = already_set

    assert _run(properties)[HTTP_REQUEST_CONFIG] is already_set
