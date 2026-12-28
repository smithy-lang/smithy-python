#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass
from typing import Any
from unittest.mock import Mock

import pytest
from smithy_aws_core.aio.auth.sigv4 import AsyncSigV4AuthScheme
from smithy_aws_core.auth.sigv4 import SigV4AuthScheme
from smithy_aws_core.business_metrics import (
    FEATURE_IDS,
    AwsFeatureId,
    add_feature_id,
    register_feature_id,
)
from smithy_aws_core.traits import UnsignedPayloadTrait
from smithy_core import URI
from smithy_core.client import OPERATION
from smithy_core.types import TypedProperties
from smithy_http import Field, Fields
from smithy_http.aio import HTTPRequest


@dataclass
class _Config:
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_session_token: str | None = None
    region: str | None = "us-west-2"


_SCHEMES = pytest.mark.parametrize(
    "scheme_type", [SigV4AuthScheme, AsyncSigV4AuthScheme], ids=["sync", "async"]
)


def _identity_properties(
    scheme_type: Any, context: TypedProperties
) -> dict[str, object]:
    scheme = scheme_type(service="svc")
    return dict(scheme.identity_properties(context=context))


@_SCHEMES
def test_identity_properties_share_the_call_feature_record(scheme_type: Any) -> None:
    context = TypedProperties({"config": _Config()})

    features = _identity_properties(scheme_type, context)["_feature_ids"]
    add_feature_id(features, AwsFeatureId.CREDENTIALS_ENV_VARS)  # type: ignore[arg-type]

    # Resolvers add to the same dict the call sends in the User-Agent header.
    assert features is context[FEATURE_IDS]
    assert list(context[FEATURE_IDS]) == [AwsFeatureId.CREDENTIALS_ENV_VARS]


@_SCHEMES
def test_identity_properties_keep_features_already_recorded(scheme_type: Any) -> None:
    context = TypedProperties({"config": _Config()})
    register_feature_id(context, AwsFeatureId.RETRY_MODE_STANDARD)

    features = _identity_properties(scheme_type, context)["_feature_ids"]

    assert features is context[FEATURE_IDS]
    assert list(context[FEATURE_IDS]) == [AwsFeatureId.RETRY_MODE_STANDARD]


@pytest.mark.parametrize(
    "fields",
    [
        [],
        [Field(name="Authorization", values=["Bearer token"])],
    ],
    ids=["unsigned", "bearer"],
)
def test_events_are_not_signed_unless_sigv4_signed_the_request(
    fields: list[Field],
) -> None:
    request = HTTPRequest(
        destination=URI(host="example.com"),
        method="POST",
        fields=Fields(fields),
    )

    assert AsyncSigV4AuthScheme(service="svc").event_signer(request=request) is None


def test_events_are_signed_when_sigv4_signed_the_request() -> None:
    request = HTTPRequest(
        destination=URI(host="example.com"),
        method="POST",
        fields=Fields(
            [
                Field(
                    name="Authorization",
                    values=["AWS4-HMAC-SHA256 Credential=c, Signature=abc"],
                )
            ]
        ),
    )

    assert AsyncSigV4AuthScheme(service="svc").event_signer(request=request) is not None


@_SCHEMES
@pytest.mark.parametrize("unsigned", [True, False], ids=["unsigned", "signed"])
def test_unsigned_payload_trait_disables_payload_signing(
    scheme_type: Any, unsigned: bool
) -> None:
    operation = Mock()
    operation.schema.get_trait.return_value = (
        UnsignedPayloadTrait() if unsigned else None
    )
    context = TypedProperties({"config": _Config()})
    context[OPERATION] = operation

    properties = scheme_type(service="svc").signer_properties(context=context)

    assert ("payload_signing_enabled" in properties) is unsigned
    assert ("content_checksum_enabled" in properties) is unsigned
    if unsigned:
        assert properties["payload_signing_enabled"] is False
        assert properties["content_checksum_enabled"] is True
