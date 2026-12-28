#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from collections.abc import Sequence
from importlib.util import find_spec
from typing import Protocol, Self, cast

from aws_sdk_signers import SigV4aSigner, SigV4aSigningProperties
from smithy_core.endpoints import RESOLVED_ENDPOINT
from smithy_core.exceptions import MissingDependencyError, SmithyIdentityError
from smithy_core.interfaces import TypedProperties as _TypedProperties
from smithy_core.interfaces.auth import AuthScheme, Signer
from smithy_core.shapes import ShapeID
from smithy_http.interfaces import HTTPRequest

from .._private.auth import (
    ENDPOINT_REGION_SET,
    AWSCredentialsAuthSchemeBase,
    unsigned_payload,
)
from ..business_metrics import AwsFeatureId, register_feature_id
from ..identity.components import (
    AWSCredentialsIdentity,
    AWSCredentialsResolver,
    AWSIdentityProperties,
)
from ..traits import SigV4aTrait

__all__ = ["SigV4aAuthScheme"]

# Whether SigV4a signing can be used, which needs the ``sigv4a`` extra. Checking
# for the package rather than importing it keeps cryptography from loading for
# clients that never sign with SigV4a.
_HAS_SIGV4A: bool = find_spec("cryptography") is not None


class _SigV4aAuthSchemeBase(AWSCredentialsAuthSchemeBase):
    """SigV4a auth scheme logic shared by the sync and async schemes."""

    scheme_id: ShapeID = SigV4aTrait.id
    _NAME = "SigV4a"

    def signer_properties(
        self, *, context: _TypedProperties
    ) -> SigV4aSigningProperties:
        # Only called for the scheme that signs the request.
        register_feature_id(context, AwsFeatureId.SIGV4A_SIGNING)
        config = cast("_SigV4aConfig | None", context.get("config"))
        properties: SigV4aSigningProperties = {
            "region_set": _region_set(config, context),
            "service": self._service,
        }
        if unsigned_payload(context):
            # The service reads the payload hash from X-Amz-Content-SHA256.
            properties["payload_signing_enabled"] = False
            properties["content_checksum_enabled"] = True
        return properties

    @classmethod
    def from_trait(cls, trait: SigV4aTrait, /) -> Self:
        return cls(service=trait.name)


class SigV4aAuthScheme(
    _SigV4aAuthSchemeBase,
    AuthScheme[
        HTTPRequest,
        AWSCredentialsIdentity,
        AWSIdentityProperties,
        SigV4aSigningProperties,
    ],
):
    """SigV4a AuthScheme.

    The request is signed for the config's ``sigv4a_signing_region_set`` if it's
    set, else for the region set of the endpoint, else for the config's region.
    Requires the ``smithy-aws-core[sigv4a]`` extra.
    """

    _signer: Signer[HTTPRequest, AWSCredentialsIdentity, SigV4aSigningProperties] | None

    def __init__(
        self,
        *,
        service: str,
        signer: Signer[HTTPRequest, AWSCredentialsIdentity, SigV4aSigningProperties]
        | None = None,
    ) -> None:
        """Constructor.

        :param service: The name of the service to sign requests for.
        :param signer: The signer used to sign the request.
        """
        super().__init__(service=service)
        self._signer = signer

    def identity_resolver(self, *, context: _TypedProperties) -> AWSCredentialsResolver:
        return super().identity_resolver(context=context)

    def signer(
        self,
    ) -> Signer[HTTPRequest, AWSCredentialsIdentity, SigV4aSigningProperties]:
        if self._signer is None:
            _assert_sigv4a()
            # The signer's own request type is structurally compatible but not
            # declared as an HTTPRequest protocol.
            self._signer = SigV4aSigner()  # type: ignore
        return self._signer  # type: ignore


def _assert_sigv4a() -> None:
    """Raise if SigV4a signing can't be used.

    :raises MissingDependencyError: If the ``sigv4a`` extra isn't installed.
    """
    if not _HAS_SIGV4A:
        raise MissingDependencyError(
            "SigV4a signing requires the cryptography package. Install it with "
            "smithy-aws-core[sigv4a]."
        )


def _region_set(
    config: "_SigV4aConfig | None", context: _TypedProperties
) -> Sequence[str]:
    # A config that doesn't declare the field, such as one built by hand, has no
    # region set of its own.
    configured = getattr(config, "sigv4a_signing_region_set", None)
    if configured:
        return configured
    endpoint = context.get(RESOLVED_ENDPOINT)
    for auth_scheme in getattr(endpoint, "auth_schemes", ()):
        if auth_scheme.scheme_id == SigV4aTrait.id and (
            region_set := auth_scheme.properties.get(ENDPOINT_REGION_SET)
        ):
            return region_set
    if config is None or config.region is None:
        raise SmithyIdentityError(
            "Attempted to use SigV4a auth, but neither sigv4a_signing_region_set "
            "nor region was set on the config."
        )
    return [config.region]


class _SigV4aConfig(Protocol):
    """Client config the SigV4a auth schemes read the region set from."""

    region: str | None
    sigv4a_signing_region_set: Sequence[str] | None
