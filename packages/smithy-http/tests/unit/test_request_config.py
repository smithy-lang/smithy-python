#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
#  pyright: reportPrivateUsage=false
from types import SimpleNamespace

from smithy_core.types import TypedProperties
from smithy_http._private.request_config import resolve_request_config
from smithy_http.interfaces import HTTP_REQUEST_CONFIG, HTTPRequestConfiguration


def _context(request_config: HTTPRequestConfiguration) -> TypedProperties:
    context = TypedProperties()
    context[HTTP_REQUEST_CONFIG] = request_config
    return context


def test_defaults_apply_without_a_request_config_or_context() -> None:
    assert resolve_request_config(None, None) == HTTPRequestConfiguration()


def test_request_config_is_used_as_passed() -> None:
    request_config = HTTPRequestConfiguration(read_timeout=2)

    assert resolve_request_config(request_config, None) is request_config


def test_context_property_supplies_the_request_config() -> None:
    from_context = HTTPRequestConfiguration(read_timeout=3)

    assert resolve_request_config(None, _context(from_context)) is from_context


def test_request_config_takes_precedence_over_the_context_property() -> None:
    request_config = HTTPRequestConfiguration(read_timeout=2)
    context = _context(HTTPRequestConfiguration(read_timeout=3))

    assert resolve_request_config(request_config, context) is request_config


def test_defaults_apply_when_the_context_has_no_property() -> None:
    assert resolve_request_config(None, TypedProperties()) == HTTPRequestConfiguration()


def test_client_config_in_the_context_is_not_read_directly() -> None:
    # Only the property applies; putting it there is the client's job.
    config = SimpleNamespace(
        http_request_config=HTTPRequestConfiguration(read_timeout=3)
    )

    assert (
        resolve_request_config(None, TypedProperties({"config": config}))
        == HTTPRequestConfiguration()
    )
