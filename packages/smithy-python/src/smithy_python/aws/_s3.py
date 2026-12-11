# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The S3 and S3 Control config fields for client context parameters."""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from .. import exceptions as _exceptions
from .. import model as _model
from .._endpoints import ClientContextField
from ..integrations import CodegenIntegration
from ..symbols import TypeReference
from ._dependencies import SMITHY_AWS_CORE

__all__ = ["S3ConfigIntegration"]


class S3ConfigIntegration(CodegenIntegration):
    """Names and resolves the S3 and S3 Control client context fields.

    ``UseArnRegion``, ``DisableMultiRegionAccessPoints`` and
    ``DisableS3ExpressSessionAuth`` resolve from the environment and the shared
    config file. ``Accelerate`` is named ``use_accelerate_endpoint``, as botocore
    names it. Mirrors ``S3EndpointConfigIntegration`` in the Java generator.
    """

    def matches(self, service: _model.ServiceShape) -> bool:
        trait = service.get_trait(_SERVICE)
        return isinstance(trait, Mapping) and trait.get("sdkId") in _SDK_IDS

    def client_context_field(
        self, service: _model.ServiceShape, field: ClientContextField
    ) -> ClientContextField:
        s3_field = _FIELDS.get(field.parameter)
        if s3_field is None:
            return field
        if field.type != "bool":
            raise _exceptions.CodegenError(
                f"Expected the client context parameter {field.parameter} of "
                f"{service.id} to be a boolean"
            )
        resolver = None
        if s3_field.env_var is not None and s3_field.profile_key is not None:
            resolver = (
                _PARTIAL,
                "(",
                _RESOLVE_BOOL_PROGRAM,
                f', env_vars=("{s3_field.env_var}",), '
                f'profile_keys=("{s3_field.profile_key}",))',
            )
        return dataclasses.replace(field, attribute=s3_field.name, resolver=resolver)


@dataclass(frozen=True, slots=True)
class _S3Field:
    name: str
    env_var: str | None = None
    """The environment variable the field resolves from, or None if set in code only."""

    profile_key: str | None = None


_SERVICE: Final = _model.ShapeId("aws.api", "service")
_SDK_IDS: Final = frozenset({"S3", "S3 Control"})
_PARTIAL: Final = TypeReference("partial", "functools")
_RESOLVE_BOOL_PROGRAM: Final = TypeReference(
    "resolve_bool_program",
    "smithy_aws_core.config.resolvers",
    dependencies=(SMITHY_AWS_CORE,),
)

# Keep in sync with S3EndpointConfigIntegration.FIELDS in the Java generator.
_FIELDS: Final[Mapping[str, _S3Field]] = {
    "Accelerate": _S3Field("use_accelerate_endpoint"),
    "UseArnRegion": _S3Field(
        "use_arn_region", "AWS_S3_USE_ARN_REGION", "s3_use_arn_region"
    ),
    "DisableMultiRegionAccessPoints": _S3Field(
        "disable_multi_region_access_points",
        "AWS_S3_DISABLE_MULTIREGION_ACCESS_POINTS",
        "s3_disable_multiregion_access_points",
    ),
    "DisableS3ExpressSessionAuth": _S3Field(
        "disable_s3_express_session_auth",
        "AWS_S3_DISABLE_EXPRESS_SESSION_AUTH",
        "s3_disable_express_session_auth",
    ),
}
