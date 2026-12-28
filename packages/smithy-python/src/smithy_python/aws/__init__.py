# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Client generation for AWS services, as integrations of the core generator.

A service with the ``aws.api#service`` trait gets clients named for its SDK ID and
configs that resolve from the environment and shared config files. Its clients also
send the AWS user agent. A service with the ``aws.auth#sigv4`` trait also gets SigV4
auth and the default AWS credentials chain, and one with ``smithy.api#httpBearerAuth``
gets bearer auth and the default AWS token provider chain. AWS services, and
services whose rules use AWS functions or built-ins, resolve endpoints with the
AWS rules extension. S3 and S3 Control clients name and resolve their client
context fields as botocore does. API Gateway clients send
``Accept: application/json``. DynamoDB and DynamoDB Streams clients use
DynamoDB's retry defaults. S3, EventBridge, SESv2 and CloudFront KeyValueStore
get the ``aws.auth#sigv4a`` trait their models lack, and their endpoints choose
the auth scheme.
Clients may also use the AWS protocols ``aws.protocols#restJson1``,
``awsJson1_0``, ``awsJson1_1``, ``restXml``, ``awsQuery`` and ``ec2Query``.
"""

from __future__ import annotations

from typing import Final

from ._apigateway import ApiGatewayIntegration
from ._checksums import AwsChecksumsIntegration
from ._config import AwsConfigIntegration
from ._dependencies import SMITHY_AWS_CORE
from ._dynamodb import DynamoDbRetryIntegration
from ._endpoint_auth import SigV4aBackfillIntegration
from ._endpoints import AwsEndpointsIntegration
from ._identity import AwsIdentityIntegration
from ._protocols import (
    AWS_JSON_10,
    AWS_JSON_11,
    AWS_PROTOCOLS,
    AWS_QUERY,
    EC2_QUERY,
    REST_JSON,
    REST_XML,
)
from ._s3 import S3ConfigIntegration

__all__ = [
    "AWS_INTEGRATIONS",
    "AWS_JSON_10",
    "AWS_JSON_11",
    "AWS_PROTOCOLS",
    "AWS_QUERY",
    "EC2_QUERY",
    "REST_JSON",
    "REST_XML",
    "SMITHY_AWS_CORE",
    "ApiGatewayIntegration",
    "AwsChecksumsIntegration",
    "AwsConfigIntegration",
    "AwsEndpointsIntegration",
    "AwsIdentityIntegration",
    "DynamoDbRetryIntegration",
    "S3ConfigIntegration",
    "SigV4aBackfillIntegration",
]

AWS_INTEGRATIONS: Final = (
    SigV4aBackfillIntegration(),
    AwsIdentityIntegration(),
    AwsConfigIntegration(),
    AwsEndpointsIntegration(),
    AwsChecksumsIntegration(),
    S3ConfigIntegration(),
    ApiGatewayIntegration(),
    DynamoDbRetryIntegration(),
)
"""The integrations AWS services get, in order."""
