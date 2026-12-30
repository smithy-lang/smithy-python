#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Self

from aws_sdk_signers import SigV4Signer, SigV4SigningProperties
from smithy_core.exceptions import SmithyIdentityError
from smithy_core.interfaces import TypedProperties as _TypedProperties
from smithy_core.interfaces.auth import AuthScheme, Signer
from smithy_core.shapes import ShapeID
from smithy_http.interfaces import HTTPRequest

from .._private.auth import AWSCredentialsAuthSchemeBase, unsigned_payload
from ..identity.components import (
    AWSCredentialsIdentity,
    AWSCredentialsResolver,
    AWSIdentityProperties,
)
from ..traits import SigV4Trait

__all__ = ["SigV4AuthScheme"]


class _SigV4AuthSchemeBase(AWSCredentialsAuthSchemeBase):
    """SigV4 auth scheme logic shared by the sync and async schemes."""

    scheme_id: ShapeID = SigV4Trait.id

    def signer_properties(self, *, context: _TypedProperties) -> SigV4SigningProperties:
        config = context.get("config")
        if config is None or config.region is None:
            raise SmithyIdentityError(
                "Attempted to use SigV4 auth, but region was not set on the config."
            )
        properties: SigV4SigningProperties = {
            "region": config.region,
            "service": self._service,
        }
        if unsigned_payload(context):
            # The service reads the payload hash from X-Amz-Content-SHA256.
            properties["payload_signing_enabled"] = False
            properties["content_checksum_enabled"] = True
        return properties

    @classmethod
    def from_trait(cls, trait: SigV4Trait, /) -> Self:
        return cls(service=trait.name)


class SigV4AuthScheme(
    _SigV4AuthSchemeBase,
    AuthScheme[
        HTTPRequest,
        AWSCredentialsIdentity,
        AWSIdentityProperties,
        SigV4SigningProperties,
    ],
):
    """SigV4 AuthScheme."""

    _signer: Signer[HTTPRequest, AWSCredentialsIdentity, SigV4SigningProperties]

    def __init__(
        self,
        *,
        service: str,
        signer: Signer[HTTPRequest, AWSCredentialsIdentity, SigV4SigningProperties]
        | None = None,
    ) -> None:
        """Constructor.

        :param service: The name of the service to sign requests for.
        :param signer: The signer used to sign the request.
        """
        super().__init__(service=service)
        # The signer's own request type is structurally compatible but not declared
        # as an HTTPRequest protocol.
        self._signer = signer or SigV4Signer()  # type: ignore

    def identity_resolver(self, *, context: _TypedProperties) -> AWSCredentialsResolver:
        return super().identity_resolver(context=context)

    def signer(
        self,
    ) -> Signer[HTTPRequest, AWSCredentialsIdentity, SigV4SigningProperties]:
        return self._signer
