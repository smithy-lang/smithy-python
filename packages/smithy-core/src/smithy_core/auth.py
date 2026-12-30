# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from .deserializers import DeserializeableShape
from .interfaces import TypedProperties as _TypedProperties
from .interfaces.auth import AuthOption as _AuthOption
from .interfaces.auth import AuthSchemeResolver as _AuthSchemeResolver
from .interfaces.identity import Identity as _Identity
from .schemas import APIOperation
from .serializers import SerializeableShape
from .shapes import ShapeID
from .types import PropertyKey, TypedProperties

__all__ = [
    "RESOLVED_IDENTITY",
    "AuthOption",
    "AuthParams",
    "DefaultAuthResolver",
    "EndpointAuthResolver",
    "NoAuthResolver",
]

RESOLVED_IDENTITY: PropertyKey[_Identity] = PropertyKey(
    key="resolved_identity", value_type=_Identity
)
"""A call context property holding the identity resolved for the current attempt."""


@dataclass(kw_only=True, frozen=True)
class AuthParams[I: SerializeableShape, O: DeserializeableShape]:
    """Parameters passed to an AuthSchemeResolver's ``resolve_auth_scheme`` method."""

    protocol_id: ShapeID
    """The ID of the protocol being used for the operation invocation."""

    operation: APIOperation[I, O] = field(repr=False)
    """The schema and associated information about the operation being invoked."""

    context: _TypedProperties
    """The context of the operation invocation."""


@dataclass(kw_only=True)
class AuthOption:
    """Auth scheme used for signing and identity resolution."""

    scheme_id: ShapeID
    """The ID of the auth scheme to use."""

    identity_properties: _TypedProperties = field(default_factory=TypedProperties)
    """Paramters to pass to the identity resolver method."""

    signer_properties: _TypedProperties = field(default_factory=TypedProperties)
    """Paramters to pass to the signing method."""


class DefaultAuthResolver:
    """Determines which authentication scheme to use based on modeled auth schemes."""

    def resolve_auth_scheme(
        self, *, auth_parameters: AuthParams[Any, Any]
    ) -> Sequence[AuthOption]:
        """Resolve an ordered list of applicable auth schemes.

        :param auth_parameters: The parameters required for determining which
            authentication schemes to potentially use.
        """
        return [
            AuthOption(scheme_id=id)
            for id in auth_parameters.operation.effective_auth_schemes
        ]


class NoAuthResolver:
    """Auth resolver that always returns no auth scheme options."""

    def resolve_auth_scheme(
        self, *, auth_parameters: AuthParams[Any, Any]
    ) -> Sequence[AuthOption]:
        """Return no auth options."""
        return []


class EndpointAuthResolver:
    """An auth resolver whose options the endpoint's auth schemes choose from.

    The rules of a few services list the auth schemes an endpoint accepts. A request
    whose resolver is one of these is signed with the first of the endpoint's auth
    schemes, in the endpoint's order, that the client supports, even one the wrapped
    resolver offered no option for. It fails if there's none. A scheme named in the
    auth scheme preference still takes precedence over the endpoint. Other
    resolvers' options are used in their own order, and an endpoint's auth schemes
    only adjust the signer properties of the scheme they name.
    """

    def __init__(self, resolver: _AuthSchemeResolver) -> None:
        """Constructor.

        :param resolver: The resolver whose options the endpoint chooses from.
        """
        self._resolver = resolver

    def resolve_auth_scheme(
        self, *, auth_parameters: AuthParams[Any, Any]
    ) -> Sequence[_AuthOption]:
        """Resolve the wrapped resolver's options.

        :param auth_parameters: The parameters required for determining which
            authentication schemes to potentially use.
        """
        return self._resolver.resolve_auth_scheme(auth_parameters=auth_parameters)
