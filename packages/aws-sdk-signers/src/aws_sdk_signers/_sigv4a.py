# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SigV4a signing logic shared by the sync and async signers."""
# ruff: noqa: S101

import datetime
import hmac
from collections.abc import Sequence
from functools import lru_cache
from hashlib import sha256
from importlib.util import find_spec
from typing import TYPE_CHECKING, Required

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric import ec

from ._http import AWSRequest, Field
from ._program import Program
from ._sigv4 import (
    SIGV4_TIMESTAMP_FORMAT,
    CanonicalRequestBase,
    CanonicalRequestProperties,
    copy_request,
    validate_identity,
)
from .exceptions import (
    MissingDependencyException,
    MissingExpectedParameterException,
    SigningKeyDerivationException,
)
from .interfaces.identity import AWSCredentialsIdentity

SIGV4A_ALGORITHM = "AWS4-ECDSA-P256-SHA256"

# cryptography is imported when a key is derived, so importing the signers
# doesn't load it for SigV4 users. That's why this checks for the package rather
# than importing it.
HAS_CRYPTOGRAPHY = find_spec("cryptography") is not None

# The order of the NIST P-256 curve, minus two.
_N_MINUS_TWO = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551 - 2
# The number of key derivation attempts before giving up, one per value of the
# single-byte counter, as in other SDKs.
_MAX_KDF_COUNTER = 255


class SigV4aSigningProperties(CanonicalRequestProperties, total=False):
    region_set: Required[Sequence[str]]
    service: Required[str]


class SigV4aSignerBase(CanonicalRequestBase):
    """The AWS Signature Version 4a algorithm, written once for both signers.

    The canonical request is the same as SigV4's. The credential scope has no region,
    the regions the signature is valid in are signed in ``X-Amz-Region-Set``, and the
    signature is an ECDSA P-256 signature from a key derived from the credentials.
    Subclasses drive ``_sign`` and ``_canonical_request`` in their own
    mode and supply ``_hash_body``.
    """

    def __init__(self) -> None:
        _assert_cryptography()

    def string_to_sign(
        self,
        *,
        canonical_request: str,
        signing_properties: SigV4aSigningProperties,
    ) -> str:
        """Build the SigV4a string to sign.

        The SigV4a specification defines the string to sign as:
            Algorithm \\n
            RequestDateTime \\n
            CredentialScope  \\n
            HashedCanonicalRequest

        :param canonical_request:
            String generated from the `canonical_request` method.
        :param signing_properties:
            SigV4aSigningProperties to define signing primitives such as
            the target service, region set, and date.
        """
        date = signing_properties.get("date")
        if date is None:
            raise MissingExpectedParameterException(
                "Cannot generate string_to_sign without a valid date "
                f"in your signing_properties. Current value: {date}"
            )
        return (
            f"{SIGV4A_ALGORITHM}\n"
            f"{date}\n"
            f"{credential_scope(signing_properties)}\n"
            f"{sha256(canonical_request.encode()).hexdigest()}"
        )

    def generate_authorization_field(
        self, *, credential: str, signed_headers: list[str], signature: str
    ) -> Field:
        """Generate the `Authorization` field.

        :param credential:
            Credential scope string for generating the Authorization header.
            Defined as:
                <access_key>/<date>/<service>/<request_type>
        :param signed_headers:
            A list of the field names used in signing.
        :param signature:
            The hex DER-encoded ECDSA signature of the string to sign.
        """
        signed_headers_str = ";".join(signed_headers)
        auth_str = (
            f"{SIGV4A_ALGORITHM} Credential={credential}, "
            f"SignedHeaders={signed_headers_str}, Signature={signature}"
        )
        return Field(name="Authorization", values=[auth_str])

    def _sign(
        self,
        request: AWSRequest,
        identity: AWSCredentialsIdentity,
        properties: SigV4aSigningProperties,
    ) -> Program[AWSRequest]:
        validate_identity(identity)
        new_signing_properties = normalize_signing_properties(properties)
        new_request = copy_request(request)
        self._apply_required_fields(
            request=new_request,
            signing_properties=new_signing_properties,
            identity=identity,
        )

        (
            canonical_request,
            signing_fields,
        ) = yield from self._canonical_request_and_fields(
            new_signing_properties, new_request
        )
        string_to_sign = self.string_to_sign(
            canonical_request=canonical_request,
            signing_properties=new_signing_properties,
        )
        new_request.fields.set_field(
            self.generate_authorization_field(
                credential=_credential(identity, new_signing_properties),
                signed_headers=list(signing_fields.keys()),
                signature=_signature(identity, string_to_sign),
            )
        )
        return new_request

    def _apply_required_fields(
        self,
        *,
        request: AWSRequest,
        signing_properties: SigV4aSigningProperties,
        identity: AWSCredentialsIdentity,
    ) -> None:
        # Apply required X-Amz-Date if neither X-Amz-Date nor Date are present.
        if "Date" not in request.fields and "X-Amz-Date" not in request.fields:
            assert "date" in signing_properties
            request.fields.set_field(
                Field(name="X-Amz-Date", values=[signing_properties["date"]])
            )
        request.fields.set_field(
            Field(name="X-Amz-Region-Set", values=[_region_set(signing_properties)])
        )
        # Apply required X-Amz-Security-Token if token present on identity
        if (
            "X-Amz-Security-Token" not in request.fields
            and identity.session_token is not None
        ):
            request.fields.set_field(
                Field(name="X-Amz-Security-Token", values=[identity.session_token])
            )


def credential_scope(signing_properties: SigV4aSigningProperties) -> str:
    """Format the scope as ``<YYYYMMDD>/<AWS Service>/aws4_request``.

    Unlike SigV4, the scope has no region.
    """
    assert "date" in signing_properties
    formatted_date = signing_properties["date"][0:8]
    return f"{formatted_date}/{signing_properties['service']}/aws4_request"


def normalize_signing_properties(
    signing_properties: SigV4aSigningProperties,
) -> SigV4aSigningProperties:
    """Copy the signing properties, defaulting the date to now."""
    region_set = signing_properties.get("region_set")
    # A str is a Sequence[str] too, and would be joined one character at a time.
    if not region_set or isinstance(region_set, str) or not all(region_set):
        raise MissingExpectedParameterException(
            "SigV4a signing requires region_set in the signing properties to be "
            "a non-empty list of non-empty region names."
        )
    new_signing_properties = SigV4aSigningProperties(**signing_properties)
    if "date" not in new_signing_properties:
        date_obj = datetime.datetime.now(datetime.UTC)
        new_signing_properties["date"] = date_obj.strftime(SIGV4_TIMESTAMP_FORMAT)
    return new_signing_properties


def signing_key(
    access_key_id: str, secret_access_key: str
) -> "ec.EllipticCurvePrivateKey":
    """Derive the P-256 private key for a pair of credentials.

    The key depends only on the credentials, so it is cached.
    """
    _assert_cryptography()
    return _derive_signing_key(access_key_id, secret_access_key)


# Deriving a key takes several HMACs and a curve multiplication, so recent
# credentials keep their key, as in other SDKs. The cache holds the secret in its
# key, as the credentials identity itself does.
@lru_cache(maxsize=16)
def _derive_signing_key(
    access_key_id: str, secret_access_key: str
) -> "ec.EllipticCurvePrivateKey":
    # NIST SP 800-108 KDF in counter mode with HMAC-SHA256, as specified for
    # SigV4a. A candidate above n - 2 is rejected and the counter moves on.
    from cryptography.hazmat.primitives.asymmetric import ec

    input_key = f"AWS4A{secret_access_key}".encode()
    label = SIGV4A_ALGORITHM.encode() + b"\x00" + access_key_id.encode()
    for counter in range(1, _MAX_KDF_COUNTER + 1):
        fixed_input = (
            (1).to_bytes(4, "big")
            + label
            + counter.to_bytes(1, "big")
            + (256).to_bytes(4, "big")
        )
        candidate = int.from_bytes(
            hmac.new(input_key, fixed_input, sha256).digest(), "big"
        )
        if candidate <= _N_MINUS_TWO:
            return ec.derive_private_key(candidate + 1, ec.SECP256R1())
    raise SigningKeyDerivationException(
        "Couldn't derive a SigV4a signing key from the credentials."
    )


def _signature(identity: AWSCredentialsIdentity, string_to_sign: str) -> str:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec

    key = signing_key(identity.access_key_id, identity.secret_access_key)
    return key.sign(string_to_sign.encode(), ec.ECDSA(hashes.SHA256())).hex()


def _credential(
    identity: AWSCredentialsIdentity, signing_properties: SigV4aSigningProperties
) -> str:
    return f"{identity.access_key_id}/{credential_scope(signing_properties)}"


def _region_set(signing_properties: SigV4aSigningProperties) -> str:
    return ",".join(signing_properties["region_set"])


def _assert_cryptography() -> None:
    if not HAS_CRYPTOGRAPHY:
        raise MissingDependencyException(
            "SigV4a signing requires the cryptography package. Install it with "
            "aws-sdk-signers[sigv4a]."
        )
