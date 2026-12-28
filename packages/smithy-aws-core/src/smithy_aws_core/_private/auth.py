#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Auth scheme logic shared by the SigV4 and SigV4a schemes, sync and async."""

from typing import Any

from smithy_core.client import OPERATION
from smithy_core.exceptions import SmithyIdentityError
from smithy_core.interfaces import TypedProperties as _TypedProperties

from ..business_metrics import get_feature_ids
from ..identity import AWS_IDENTITY_CONFIG
from ..identity.components import AWSIdentityProperties
from ..traits import UnsignedPayloadTrait

ENDPOINT_REGION_SET = "endpoint_region_set"
"""The endpoint auth scheme property holding the region set an endpoint signs for.

The SigV4a auth schemes read it, so a region set in the config can take precedence
over it. It's also merged into the signer properties with the endpoint's other
properties, where the signer ignores it.
"""


class AWSCredentialsAuthSchemeBase:
    """Identity logic shared by the SigV4 and SigV4a schemes, sync and async."""

    _NAME = "SigV4"

    def __init__(self, *, service: str) -> None:
        self._service = service

    def identity_properties(
        self, *, context: _TypedProperties
    ) -> AWSIdentityProperties:
        config = context[AWS_IDENTITY_CONFIG]
        return {
            "access_key_id": config.aws_access_key_id,
            "secret_access_key": config.aws_secret_access_key,
            "session_token": config.aws_session_token,
            "_feature_ids": get_feature_ids(context),
        }

    def identity_resolver(self, *, context: _TypedProperties) -> Any:
        config = context.get("config")
        if config is None or config.aws_credentials_identity_resolver is None:
            raise SmithyIdentityError(
                f"Attempted to use {self._NAME} auth, but "
                "aws_credentials_identity_resolver was not set on the config."
            )
        return config.aws_credentials_identity_resolver


def unsigned_payload(context: _TypedProperties) -> bool:
    """Whether the operation's payload isn't signed, as its unsignedPayload trait
    says."""
    operation = context.get(OPERATION)
    return (
        operation is not None
        and operation.schema.get_trait(UnsignedPayloadTrait) is not None
    )
