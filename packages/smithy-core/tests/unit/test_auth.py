# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from types import SimpleNamespace
from typing import Any

import pytest
from smithy_core.auth import (
    AuthSchemeOption,
    AuthSchemeResolverParams,
    DefaultAuthSchemeResolver,
    reprioritize_auth_scheme_options,
)
from smithy_core.shapes import ShapeID
from smithy_core.types import TypedProperties

_SIGV4 = ShapeID("aws.auth#sigv4")
_SIGV4A = ShapeID("aws.auth#sigv4a")
_BEARER = ShapeID("smithy.api#httpBearerAuth")
_NO_AUTH = ShapeID("smithy.api#noAuth")


def _params(
    scheme_ids: list[ShapeID], preference: tuple[str, ...]
) -> AuthSchemeResolverParams[Any, Any]:
    operation: Any = SimpleNamespace(effective_auth_schemes=scheme_ids)
    return AuthSchemeResolverParams(
        protocol_id=ShapeID("com.example#protocol"),
        operation=operation,
        context=TypedProperties(),
        auth_scheme_preference=preference,
    )


@pytest.mark.parametrize(
    ("modeled", "preference", "expected"),
    [
        ([_SIGV4, _SIGV4A], (), [_SIGV4, _SIGV4A]),
        ([_SIGV4, _SIGV4A], ("sigv4a",), [_SIGV4A, _SIGV4]),
        ([_SIGV4, _SIGV4A], ("sigv4a", "sigv4"), [_SIGV4A, _SIGV4]),
        ([_SIGV4], ("sigv4a",), [_SIGV4]),
        ([_SIGV4, _SIGV4A], ("sigv3",), [_SIGV4, _SIGV4A]),
        ([_SIGV4, _BEARER, _NO_AUTH], ("httpBearerAuth",), [_BEARER, _SIGV4, _NO_AUTH]),
        ([_SIGV4, _SIGV4A], ("sigv4a", "sigv4a"), [_SIGV4A, _SIGV4]),
    ],
    ids=[
        "model-order",
        "preferred",
        "full-preference",
        "preferred-not-modeled",
        "unknown-name",
        "keeps-rest-in-order",
        "repeated-name",
    ],
)
def test_default_resolver_applies_the_preference(
    modeled: list[ShapeID], preference: tuple[str, ...], expected: list[ShapeID]
) -> None:
    options = DefaultAuthSchemeResolver().resolve_auth_scheme(
        params=_params(modeled, preference)
    )

    assert [option.scheme_id for option in options] == expected


def test_reprioritize_keeps_equal_options_apart() -> None:
    first, second = (
        AuthSchemeOption(scheme_id=_SIGV4),
        AuthSchemeOption(scheme_id=_SIGV4),
    )
    bearer = AuthSchemeOption(scheme_id=_BEARER)

    result = reprioritize_auth_scheme_options([first, bearer, second], ["sigv4"])

    assert [id(option) for option in result] == [id(first), id(second), id(bearer)]
