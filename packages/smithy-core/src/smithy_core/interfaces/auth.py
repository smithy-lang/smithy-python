# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Protocol

from ..shapes import ShapeID
from . import TypedProperties
from .identity import Identity

if TYPE_CHECKING:
    from ..auth import AuthSchemeResolverParams
    from .identity import IdentityResolver


__all__ = [
    "AuthScheme",
    "AuthSchemeOption",
    "AuthSchemeResolver",
    "EventSigner",
    "Signer",
]


class AuthSchemeOption(Protocol):
    """Auth scheme used for signing and identity resolution."""

    scheme_id: ShapeID
    """The ID of the auth scheme to use."""

    identity_properties: TypedProperties
    """Paramters to pass to the identity resolver method."""

    signer_properties: TypedProperties
    """Paramters to pass to the signing method."""


class AuthSchemeResolver(Protocol):
    """Determines which authentication scheme to use for a given service."""

    def resolve_auth_scheme(
        self, *, params: "AuthSchemeResolverParams[Any, Any]"
    ) -> Sequence[AuthSchemeOption]:
        """Resolve an ordered list of applicable auth schemes.

        Args:
            params: The parameters required for determining which
                authentication schemes to potentially use.
        """
        ...


class Signer[R, I, SP: Mapping[str, Any]](Protocol):
    """A class that signs requests before they are sent."""

    def sign(self, *, request: R, identity: I, properties: SP) -> R:
        """Get a signed version of the request.

        Args:
            request: The request to be signed.
            identity: The identity to use to sign the request.
            properties: Additional properties used to sign the request.
        """
        ...


class EventSigner[I, SP: Mapping[str, Any]](Protocol):
    """A class that signs event stream events before they are sent."""

    def sign(self, *, event: Any, identity: I, properties: SP) -> Any:
        """Get a signed version of the event.

        Args:
            event: The event to be signed.
            identity: The identity to use to sign the event.
            properties: Additional properties used to sign the event.
        """
        ...

    def sign_empty(self, *, event: Any, identity: I, properties: SP) -> Any:
        """Get a signed version of an empty event.

        Args:
            event: The empty event to be signed.
            identity: The identity to use to sign the event.
            properties: Additional properties used to sign the event.
        """
        ...


class AuthScheme[R, I: Identity, IP: Mapping[str, Any], SP: Mapping[str, Any]](
    Protocol
):
    """A class that coordinates identity and auth."""

    scheme_id: ShapeID
    """The ID of the auth scheme."""

    def identity_properties(self, *, context: TypedProperties) -> IP:
        """Construct identity properties from the request context.

        Args:
            context: The context of the request.
        """
        ...

    def identity_resolver(
        self, *, context: TypedProperties
    ) -> "IdentityResolver[I, IP]":
        """Get an identity resolver for the request.

        Args:
            context: The context of the request.
        """
        ...

    def signer_properties(self, *, context: TypedProperties) -> SP:
        """Construct signer properties from the request context.

        Args:
            context: The context of the request.
        """
        ...

    def signer(self) -> Signer[R, I, SP]:
        """Get a signer for the request."""
        ...

    def event_signer(self, *, request: R) -> EventSigner[I, SP] | None:
        """Construct a signer for event stream events.

        Args:
            request: The request that will initiate the event stream.

        Returns:
            An event signer if the scheme supports signing events, otherwise None.
        """
        return None
