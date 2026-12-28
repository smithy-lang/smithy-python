#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass
from typing import Any
from unittest.mock import Mock

import pytest
from smithy_aws_core._private.auth import ENDPOINT_REGION_SET
from smithy_aws_core.aio.auth.sigv4a import AsyncSigV4aAuthScheme
from smithy_aws_core.auth import sigv4a
from smithy_aws_core.auth.sigv4a import SigV4aAuthScheme
from smithy_aws_core.business_metrics import AwsFeatureId, get_feature_ids
from smithy_aws_core.traits import SigV4aTrait, UnsignedPayloadTrait
from smithy_core import URI
from smithy_core.client import OPERATION
from smithy_core.endpoints import RESOLVED_ENDPOINT, Endpoint, EndpointAuthScheme
from smithy_core.exceptions import MissingDependencyError, SmithyIdentityError
from smithy_core.types import TypedProperties


@dataclass
class _Config:
    region: str | None = "us-west-2"
    sigv4a_signing_region_set: list[str] | None = None
    aws_credentials_identity_resolver: Any = None


_SCHEMES = pytest.mark.parametrize(
    "scheme_type", [SigV4aAuthScheme, AsyncSigV4aAuthScheme], ids=["sync", "async"]
)


def _context(config: _Config, endpoint_region_set: list[str] | None) -> TypedProperties:
    context = TypedProperties({"config": config})
    auth_schemes: tuple[EndpointAuthScheme, ...] = ()
    if endpoint_region_set is not None:
        properties = TypedProperties()
        properties.data = {ENDPOINT_REGION_SET: endpoint_region_set}
        auth_schemes = (
            EndpointAuthScheme(scheme_id=SigV4aTrait.id, properties=properties),
        )
    context[RESOLVED_ENDPOINT] = Endpoint(
        uri=URI(host="example.com"), auth_schemes=auth_schemes
    )
    return context


@_SCHEMES
@pytest.mark.parametrize(
    "endpoint_region_set, configured, expected",
    [
        (None, None, ["us-west-2"]),
        (["*"], None, ["*"]),
        (None, ["*"], ["*"]),
        (["*"], ["us-west-2"], ["us-west-2"]),
        (["us-west-2", "us-east-1"], None, ["us-west-2", "us-east-1"]),
        (None, ["us-west-2", "us-east-1"], ["us-west-2", "us-east-1"]),
    ],
)
def test_region_set_prefers_config_then_endpoint_then_region(
    scheme_type: Any,
    endpoint_region_set: list[str] | None,
    configured: list[str] | None,
    expected: list[str],
) -> None:
    config = _Config(sigv4a_signing_region_set=configured)
    properties = scheme_type(service="svc").signer_properties(
        context=_context(config, endpoint_region_set)
    )
    assert properties == {"region_set": expected, "service": "svc"}


@_SCHEMES
def test_region_set_requires_a_region(scheme_type: Any) -> None:
    with pytest.raises(SmithyIdentityError, match="sigv4a_signing_region_set"):
        scheme_type(service="svc").signer_properties(
            context=_context(_Config(region=None), None)
        )


@_SCHEMES
def test_identity_resolver_requires_a_resolver(scheme_type: Any) -> None:
    context = TypedProperties({"config": _Config()})
    with pytest.raises(SmithyIdentityError, match="SigV4a auth"):
        scheme_type(service="svc").identity_resolver(context=context)


@_SCHEMES
def test_from_trait_reads_the_signing_name(scheme_type: Any) -> None:
    scheme = scheme_type.from_trait(SigV4aTrait({"name": "events"}))
    assert scheme.scheme_id == SigV4aTrait.id
    properties = scheme.signer_properties(context=_context(_Config(), None))
    assert properties["service"] == "events"


@_SCHEMES
def test_signer_needs_the_sigv4a_extra(
    monkeypatch: pytest.MonkeyPatch, scheme_type: Any
) -> None:
    monkeypatch.setattr(sigv4a, "_HAS_SIGV4A", False)
    scheme = scheme_type(service="svc")
    with pytest.raises(MissingDependencyError, match=r"smithy-aws-core\[sigv4a\]"):
        scheme.signer()


@_SCHEMES
@pytest.mark.parametrize("unsigned", [True, False], ids=["unsigned", "signed"])
def test_unsigned_payload_trait_disables_payload_signing(
    scheme_type: Any, unsigned: bool
) -> None:
    operation = Mock()
    operation.schema.get_trait.return_value = (
        UnsignedPayloadTrait() if unsigned else None
    )
    context = _context(_Config(), None)
    context[OPERATION] = operation

    properties = scheme_type(service="svc").signer_properties(context=context)

    assert ("payload_signing_enabled" in properties) is unsigned
    assert ("content_checksum_enabled" in properties) is unsigned
    if unsigned:
        assert properties["payload_signing_enabled"] is False
        assert properties["content_checksum_enabled"] is True


@_SCHEMES
def test_signer_properties_report_sigv4a_signing(scheme_type: Any) -> None:
    context = _context(_Config(), None)
    scheme_type(service="svc").signer_properties(context=context)
    assert AwsFeatureId.SIGV4A_SIGNING in get_feature_ids(context)
