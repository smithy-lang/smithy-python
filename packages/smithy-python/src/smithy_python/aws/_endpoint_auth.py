# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The services whose endpoint rules choose the auth scheme."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType
from typing import Final

from .. import model as _model
from ..integrations import CodegenIntegration

__all__ = ["ENDPOINT_AUTH_SDK_IDS", "SigV4aBackfillIntegration"]

ENDPOINT_AUTH_SDK_IDS: Final = frozenset(
    {"CloudFront KeyValueStore", "EventBridge", "S3", "SESv2"}
)
"""The services whose endpoint rules have historically chosen the auth scheme.

No other service may do this.
"""


class SigV4aBackfillIntegration(CodegenIntegration):
    """Adds the ``aws.auth#sigv4a`` trait to the services whose endpoints choose the
    auth scheme.

    Their endpoint rules can return SigV4a, but their models only have the
    ``aws.auth#sigv4`` trait. SigV4a gets the SigV4 signing name and comes after
    SigV4, so SigV4 stays the model default. A service ``auth`` trait that lacks
    SigV4a gets it appended, even if the service already has the trait.
    """

    def matches(self, service: _model.ServiceShape) -> bool:
        trait = service.get_trait(_SERVICE)
        return (
            isinstance(trait, Mapping) and trait.get("sdkId") in ENDPOINT_AUTH_SDK_IDS
        )

    def preprocess_model(
        self, model: _model.Model, service: _model.ServiceShape
    ) -> _model.Model:
        sigv4 = service.get_trait(_SIGV4)
        if not isinstance(sigv4, Mapping):
            return model
        auth = service.get_trait(_AUTH)
        traits = dict(service.traits)
        if not service.has_trait(_SIGV4A):
            traits[_SIGV4A] = MappingProxyType({"name": sigv4.get("name")})
        # Without an auth trait the schemes are in shape ID order, which puts
        # SigV4a right after SigV4.
        if isinstance(auth, tuple):
            order = tuple(value for value in auth if isinstance(value, str))
            if str(_SIGV4A) not in order:
                traits[_AUTH] = (*order, str(_SIGV4A))
        if traits == dict(service.traits):
            return model
        updated = replace(service, traits=MappingProxyType(traits))
        return _model.Model(
            smithy_version=model.smithy_version,
            metadata=model.metadata,
            shapes={**model.shapes, service.id: updated},
        )


_SERVICE: Final = _model.ShapeId("aws.api", "service")
_SIGV4: Final = _model.ShapeId("aws.auth", "sigv4")
_SIGV4A: Final = _model.ShapeId("aws.auth", "sigv4a")
_AUTH: Final = _model.ShapeId("smithy.api", "auth")
