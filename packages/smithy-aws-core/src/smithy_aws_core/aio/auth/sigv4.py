#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import re
import sys
from typing import TYPE_CHECKING, Protocol

from aws_sdk_signers import SigV4EventSigner, SigV4SigningProperties
from aws_sdk_signers.aio.signers import AsyncSigV4Signer
from smithy_core.aio.interfaces.auth import (
    AsyncAuthScheme,
    AsyncSigner,
)
from smithy_core.interfaces import TypedProperties as _TypedProperties
from smithy_core.interfaces.auth import EventSigner
from smithy_core.types import PropertyKey
from smithy_http.interfaces import HTTPRequest

from ...auth.sigv4 import _SigV4AuthSchemeBase  # pyright: ignore[reportPrivateUsage]
from ...identity.components import AWSCredentialsIdentity, AWSIdentityProperties
from ..identity import AsyncAWSCredentialsResolver

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:
    from typing_extensions import TypeAliasType


if TYPE_CHECKING:
    from smithy_aws_event_stream.events import EventHeaderEncoder

try:
    from smithy_aws_event_stream.events import EventHeaderEncoder

    HAS_EVENT_STREAM = True
except ImportError:
    HAS_EVENT_STREAM = False  # type: ignore


class AsyncSigV4Config(Protocol):
    """Client config the SigV4 auth scheme reads its region and credentials resolver from."""

    region: str | None
    aws_credentials_identity_resolver: AsyncAWSCredentialsResolver | None


SIGV4_CONFIG = PropertyKey(key="config", value_type=AsyncSigV4Config)
"""Property key for the client config the SigV4 auth scheme reads."""

SigV4Signer = TypeAliasType(
    "SigV4Signer",
    AsyncSigner[HTTPRequest, AWSCredentialsIdentity, SigV4SigningProperties],
)


class AsyncSigV4AuthScheme(
    _SigV4AuthSchemeBase,
    AsyncAuthScheme[
        HTTPRequest,
        AWSCredentialsIdentity,
        AWSIdentityProperties,
        SigV4SigningProperties,
    ],
):
    """SigV4 AsyncAuthScheme."""

    _signer: SigV4Signer

    def __init__(
        self,
        *,
        service: str,
        signer: SigV4Signer | None = None,
    ) -> None:
        """Constructor.

        :param service: The name of the service to sign requests for.
        :param signer: The signer used to sign the request.
        """
        super().__init__(service=service)
        # TODO: There are type mismatches in the signature of the "sign" method.
        # The issues seems to be that it's not using protocols in its signature
        self._signer = signer or AsyncSigV4Signer()  # type: ignore

    def identity_resolver(
        self, *, context: _TypedProperties
    ) -> AsyncAWSCredentialsResolver:
        return super().identity_resolver(context=context)

    def signer(self) -> SigV4Signer:
        return self._signer

    def event_signer(
        self, *, request: HTTPRequest
    ) -> EventSigner[AWSCredentialsIdentity, SigV4SigningProperties] | None:
        if not HAS_EVENT_STREAM or "Authorization" not in request.fields:
            return None

        auth_value = request.fields["Authorization"].as_string()
        # Events are signed only when SigV4 signed the request that opens the stream.
        if not auth_value.startswith("AWS4-HMAC-SHA256 "):
            return None
        signature: str = re.split("Signature=", auth_value)[-1]

        return SigV4EventSigner(
            initial_signature=signature.encode("utf-8"),
            event_encoder_cls=EventHeaderEncoder,
        )
