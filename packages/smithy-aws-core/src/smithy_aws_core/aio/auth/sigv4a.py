#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from aws_sdk_signers import SigV4aSigningProperties
from aws_sdk_signers.aio.signers import AsyncSigV4aSigner
from smithy_core.aio.interfaces.auth import AsyncAuthScheme, AsyncSigner
from smithy_core.interfaces import TypedProperties as _TypedProperties
from smithy_http.interfaces import HTTPRequest

from ...auth.sigv4a import (
    _assert_sigv4a,  # pyright: ignore[reportPrivateUsage]
    _SigV4aAuthSchemeBase,  # pyright: ignore[reportPrivateUsage]
)
from ...identity.components import AWSCredentialsIdentity, AWSIdentityProperties
from ..identity import AsyncAWSCredentialsResolver

__all__ = ("AsyncSigV4aAuthScheme",)

type _SigV4aSigner = AsyncSigner[
    HTTPRequest, AWSCredentialsIdentity, SigV4aSigningProperties
]


class AsyncSigV4aAuthScheme(
    _SigV4aAuthSchemeBase,
    AsyncAuthScheme[
        HTTPRequest,
        AWSCredentialsIdentity,
        AWSIdentityProperties,
        SigV4aSigningProperties,
    ],
):
    """SigV4a AsyncAuthScheme.

    See :py:class:`smithy_aws_core.auth.sigv4a.SigV4aAuthScheme`.
    """

    _signer: _SigV4aSigner | None

    def __init__(
        self,
        *,
        service: str,
        signer: _SigV4aSigner | None = None,
    ) -> None:
        """Constructor.

        :param service: The name of the service to sign requests for.
        :param signer: The signer used to sign the request.
        """
        super().__init__(service=service)
        self._signer = signer

    def identity_resolver(
        self, *, context: _TypedProperties
    ) -> AsyncAWSCredentialsResolver:
        return super().identity_resolver(context=context)

    def signer(self) -> _SigV4aSigner:
        if self._signer is None:
            _assert_sigv4a()
            self._signer = AsyncSigV4aSigner()  # type: ignore
        return self._signer  # type: ignore
