# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from .deserializers import DeserializeableShape
from .interfaces import TypedProperties as _TypedProperties
from .interfaces.auth import AuthSchemeOption as _AuthSchemeOption
from .interfaces.identity import Identity as _Identity
from .schemas import APIOperation
from .serializers import SerializeableShape
from .shapes import ShapeID
from .types import PropertyKey, TypedProperties

__all__ = [
    "RESOLVED_IDENTITY",
    "AuthSchemeOption",
    "AuthSchemeResolverParams",
    "DefaultAuthSchemeResolver",
    "NoAuthSchemeResolver",
    "reprioritize_auth_scheme_options",
]

RESOLVED_IDENTITY: PropertyKey[_Identity] = PropertyKey(
    key="resolved_identity", value_type=_Identity
)
"""A call context property holding the identity resolved for the current attempt."""


@dataclass(kw_only=True, frozen=True)
class AuthSchemeResolverParams[I: SerializeableShape, O: DeserializeableShape]:
    """Parameters passed to an AuthSchemeResolver's `resolve_auth_scheme` method."""

    protocol_id: ShapeID
    """The ID of the protocol being used for the operation invocation."""

    operation: APIOperation[I, O] = field(repr=False)
    """The schema and associated information about the operation being invoked."""

    context: _TypedProperties
    """The context of the operation invocation."""

    auth_scheme_preference: Sequence[str] = ()
    """Auth scheme names, such as `sigv4`, that the resolver should try first, in
    order."""


@dataclass(kw_only=True)
class AuthSchemeOption:
    """Auth scheme used for signing and identity resolution."""

    scheme_id: ShapeID
    """The ID of the auth scheme to use."""

    identity_properties: _TypedProperties = field(default_factory=TypedProperties)
    """Paramters to pass to the identity resolver method."""

    signer_properties: _TypedProperties = field(default_factory=TypedProperties)
    """Paramters to pass to the signing method."""


def reprioritize_auth_scheme_options[T: _AuthSchemeOption](
    options: Sequence[T], preference: Sequence[str]
) -> list[T]:
    """Move the options the preference names to the front, in its order.

    Names match a scheme ID's name, so `sigv4` matches `aws.auth#sigv4`. Names
    that match no option are ignored, and the other options keep their order.

    Args:
        options: The auth scheme options, in priority order.
        preference: Auth scheme names to try first, in order.
    """
    preferred = [
        option
        for name in dict.fromkeys(preference)
        for option in options
        if option.scheme_id.name == name
    ]
    chosen = {id(option) for option in preferred}
    return [*preferred, *(option for option in options if id(option) not in chosen)]


class DefaultAuthSchemeResolver:
    """Resolves the operation's modeled auth schemes, reordered by the preference."""

    def resolve_auth_scheme(
        self, *, params: AuthSchemeResolverParams[Any, Any]
    ) -> Sequence[AuthSchemeOption]:
        """Resolve an ordered list of applicable auth schemes.

        Args:
            params: The parameters required for determining which
                authentication schemes to potentially use.
        """
        return reprioritize_auth_scheme_options(
            [
                AuthSchemeOption(scheme_id=id)
                for id in params.operation.effective_auth_schemes
            ],
            params.auth_scheme_preference,
        )


class NoAuthSchemeResolver:
    """Auth resolver that always returns no auth scheme options."""

    def resolve_auth_scheme(
        self, *, params: AuthSchemeResolverParams[Any, Any]
    ) -> Sequence[AuthSchemeOption]:
        """Return no auth options."""
        return []
