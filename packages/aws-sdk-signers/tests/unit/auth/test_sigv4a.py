# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import json
import pathlib
from copy import deepcopy
from datetime import datetime
from io import BytesIO
from typing import Any

import pytest
from aws_sdk_signers import (
    AWSCredentialIdentity,
    AWSRequest,
    Field,
    Fields,
    SigV4aSigner,
    SigV4aSigningProperties,
    URI,
    _sigv4a,  # pyright: ignore[reportPrivateUsage]
)
from aws_sdk_signers.aio import AsyncBytesReader, AsyncSigV4aSigner
from aws_sdk_signers.exceptions import (
    MissingDependencyException,
    MissingExpectedParameterException,
    SigningKeyDerivationException,
)
from aws_sdk_signers.signers import SIGV4_TIMESTAMP_FORMAT
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

TESTSUITE_DIR: pathlib.Path = (
    pathlib.Path(__file__).absolute().parent / "aws4a_testsuite"
)


class SignatureTestCase:
    def __init__(self, name: str) -> None:
        self.name = name
        base_path = TESTSUITE_DIR / name
        self.raw_request = (base_path / "request.txt").read_bytes()
        self.context: dict[str, Any] = json.loads(
            (base_path / "context.json").read_text()
        )
        self.canonical_request = (
            base_path / "header-canonical-request.txt"
        ).read_text()
        self.string_to_sign = (base_path / "header-string-to-sign.txt").read_text()
        key = json.loads((base_path / "public-key.json").read_text())
        self.public_key = ec.EllipticCurvePublicNumbers(
            int(key["X"], 16), int(key["Y"], 16), ec.SECP256R1()
        ).public_key()

        credentials = self.context["credentials"]
        token = credentials.get("token")
        if self.context.get("omit_session_token"):
            # The token is added after signing, so it isn't part of the signature.
            token = None
        self.identity = AWSCredentialIdentity(
            access_key_id=credentials["access_key_id"],
            secret_access_key=credentials["secret_access_key"],
            session_token=token,
        )
        timestamp = datetime.fromisoformat(self.context["timestamp"])
        self.properties = SigV4aSigningProperties(
            region_set=[self.context["region"]],
            service=self.context["service"],
            date=timestamp.strftime(SIGV4_TIMESTAMP_FORMAT),
            normalize_path=self.context["normalize"],
            content_checksum_enabled=self.context["sign_body"],
        )

    def request(self, async_body: bool = False) -> AWSRequest:
        # The suite's requests aren't always valid HTTP (spaces and "//" in the
        # path), so they're parsed by hand rather than with http.server.
        head, _, raw_body = self.raw_request.partition(b"\n\n")
        request_line, *header_lines = head.decode("utf-8").split("\n")
        method, _, rest = request_line.partition(" ")
        target, _, _ = rest.rpartition(" ")

        headers: list[list[str]] = []
        for line in header_lines:
            if not line:
                continue
            if line[:1] in (" ", "\t") and headers:
                # A folded line continues the previous header value.
                headers[-1][1] += " " + line.strip()
            else:
                name, _, value = line.partition(":")
                headers.append([name, value])
        fields = Fields()
        for name, value in headers:
            if name in fields:
                fields[name].add(value=value)
            else:
                fields.set_field(Field(name=name, values=[value]))

        stream = BytesIO(raw_body)
        body = AsyncBytesReader(stream) if async_body else stream
        path, _, query = target.partition("?")
        url = URI(host=fields["host"].as_string(), path=path, query=query)
        return AWSRequest(destination=url, method=method, fields=fields, body=body)

    def verify(self, signature: str, string_to_sign: str) -> None:
        # ECDSA signatures are randomized, so they're checked with the public key
        # instead of compared with the suite's.
        self.public_key.verify(
            bytes.fromhex(signature), string_to_sign.encode(), ec.ECDSA(hashes.SHA256())
        )


def generate_test_cases() -> list[str]:
    cases = sorted(
        path.name for path in TESTSUITE_DIR.iterdir() if (path / "request.txt").exists()
    )
    assert cases, f"No SigV4a test cases found under {TESTSUITE_DIR}"
    return cases


def _authorization_parts(request: AWSRequest) -> tuple[str, str]:
    authorization = request.fields["Authorization"].as_string()
    prefix, _, signature = authorization.rpartition("Signature=")
    return prefix, signature


def _assert_header_result(
    test_case: SignatureTestCase,
    canonical_request: str,
    string_to_sign: str,
    signed: AWSRequest,
) -> None:
    assert canonical_request == test_case.canonical_request
    assert string_to_sign == test_case.string_to_sign
    prefix, signature = _authorization_parts(signed)
    signed_headers = canonical_request.split("\n")[-2]
    assert prefix == (
        f"AWS4-ECDSA-P256-SHA256 Credential={test_case.identity.access_key_id}/"
        f"{string_to_sign.split(chr(10))[2]}, SignedHeaders={signed_headers}, "
    )
    test_case.verify(signature, string_to_sign)


@pytest.mark.parametrize("test_case_name", generate_test_cases())
def test_signature_version_4a_header_sync(test_case_name: str) -> None:
    signer = SigV4aSigner()
    test_case = SignatureTestCase(test_case_name)

    signed = signer.sign(
        request=test_case.request(),
        identity=test_case.identity,
        properties=test_case.properties,
    )
    # The canonical request of the signed request is the one that was signed.
    unsigned = test_case.request()
    unsigned.fields = deepcopy(signed.fields)
    del unsigned.fields["Authorization"]
    canonical_request = signer.canonical_request(
        signing_properties={**test_case.properties, "content_checksum_enabled": False},
        request=unsigned,
    )
    string_to_sign = signer.string_to_sign(
        canonical_request=canonical_request,
        signing_properties=test_case.properties,
    )
    _assert_header_result(test_case, canonical_request, string_to_sign, signed)


@pytest.mark.parametrize("test_case_name", generate_test_cases())
async def test_signature_version_4a_header_async(test_case_name: str) -> None:
    signer = AsyncSigV4aSigner()
    test_case = SignatureTestCase(test_case_name)

    signed = await signer.sign(
        request=test_case.request(async_body=True),
        identity=test_case.identity,
        properties=test_case.properties,
    )
    unsigned = test_case.request(async_body=True)
    unsigned.fields = deepcopy(signed.fields)
    del unsigned.fields["Authorization"]
    canonical_request = await signer.canonical_request(
        signing_properties={**test_case.properties, "content_checksum_enabled": False},
        request=unsigned,
    )
    string_to_sign = signer.string_to_sign(
        canonical_request=canonical_request,
        signing_properties=test_case.properties,
    )
    _assert_header_result(test_case, canonical_request, string_to_sign, signed)


@pytest.mark.parametrize("test_case_name", generate_test_cases())
def test_derived_public_key(test_case_name: str) -> None:
    test_case = SignatureTestCase(test_case_name)
    key = _sigv4a.signing_key(  # pyright: ignore[reportPrivateUsage]
        test_case.identity.access_key_id, test_case.identity.secret_access_key
    )
    assert key.public_key().public_numbers() == test_case.public_key.public_numbers()


IDENTITY = AWSCredentialIdentity(
    access_key_id="AKIDEXAMPLE",
    secret_access_key="wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY",
)
PROPERTIES = SigV4aSigningProperties(
    region_set=["us-east-1", "us-west-2"], service="s3", date="20150830T123600Z"
)


def _request() -> AWSRequest:
    return AWSRequest(
        destination=URI(host="example.amazonaws.com", path="/key"),
        method="GET",
        fields=Fields(),
        body=None,
    )


def test_region_set_is_joined_and_signed() -> None:
    signed = SigV4aSigner().sign(
        request=_request(), identity=IDENTITY, properties=PROPERTIES
    )
    assert signed.fields["X-Amz-Region-Set"].as_string() == "us-east-1,us-west-2"
    assert "x-amz-region-set" in signed.fields["Authorization"].as_string()


def test_sign_defaults_date() -> None:
    properties = SigV4aSigningProperties(region_set=["*"], service="s3")
    signed = SigV4aSigner().sign(
        request=_request(), identity=IDENTITY, properties=properties
    )
    assert "X-Amz-Date" in signed.fields
    assert "date" not in properties


def test_sign_does_not_modify_request() -> None:
    request = _request()
    SigV4aSigner().sign(request=request, identity=IDENTITY, properties=PROPERTIES)
    assert "Authorization" not in request.fields
    assert "X-Amz-Region-Set" not in request.fields


@pytest.mark.parametrize("region_set", [[], "us-east-1", ["us-east-1", ""]])
def test_invalid_region_set_raises(region_set: Any) -> None:
    properties = SigV4aSigningProperties(region_set=region_set, service="s3")
    with pytest.raises(MissingExpectedParameterException):
        SigV4aSigner().sign(
            request=_request(), identity=IDENTITY, properties=properties
        )


def test_sign_unsigned_payload() -> None:
    properties = SigV4aSigningProperties(
        region_set=["*"],
        service="s3",
        date="20150830T123600Z",
        payload_signing_enabled=False,
    )
    signer = SigV4aSigner()
    signed = signer.sign(request=_request(), identity=IDENTITY, properties=properties)
    unsigned = _request()
    unsigned.fields = deepcopy(signed.fields)
    del unsigned.fields["Authorization"]
    canonical_request = signer.canonical_request(
        signing_properties=properties, request=unsigned
    )
    assert canonical_request.endswith("\nUNSIGNED-PAYLOAD")


def test_signing_key_is_cached() -> None:
    first = _sigv4a.signing_key(  # pyright: ignore[reportPrivateUsage]
        IDENTITY.access_key_id, IDENTITY.secret_access_key
    )
    second = _sigv4a.signing_key(  # pyright: ignore[reportPrivateUsage]
        IDENTITY.access_key_id, IDENTITY.secret_access_key
    )
    assert first is second


def test_signing_key_derivation_gives_up(monkeypatch: pytest.MonkeyPatch) -> None:
    # Every candidate is rejected, so the counter runs out.
    monkeypatch.setattr(_sigv4a, "_N_MINUS_TWO", -1)
    with pytest.raises(SigningKeyDerivationException):
        _sigv4a._derive_signing_key.__wrapped__(  # pyright: ignore[reportPrivateUsage, reportFunctionMemberAccess]
            "AKIDEXAMPLE", "secret"
        )


@pytest.mark.parametrize("signer_cls", [SigV4aSigner, AsyncSigV4aSigner])
def test_missing_cryptography(
    monkeypatch: pytest.MonkeyPatch, signer_cls: type[Any]
) -> None:
    monkeypatch.setattr(_sigv4a, "HAS_CRYPTOGRAPHY", False)
    with pytest.raises(MissingDependencyException, match=r"aws-sdk-signers\[sigv4a\]"):
        signer_cls()
