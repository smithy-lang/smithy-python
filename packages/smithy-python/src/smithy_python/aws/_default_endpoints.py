# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The compiled BDD of the default AWS regional ruleset."""

from collections.abc import Mapping
from typing import Final

from .. import model as _model

# Compiled by Smithy's CompileBdd from AwsDefaultEndpointRuleSetIntegration's
# ruleset, since Python cannot compile rulesets. codegen-output-py records any
# difference from the endpoints module the Java generator writes.
AWS_REGIONAL_ENDPOINT_BDD: Final[Mapping[str, _model.Node]] = {
    "version": "1.1",
    "parameters": {
        "Region": {
            "type": "String",
            "builtIn": "AWS::Region",
            "documentation": "The AWS Region. This is a default regional AWS endpointRuleSet.",
        },
        "UseDualStack": {
            "type": "Boolean",
            "builtIn": "AWS::UseDualStack",
            "documentation": "Whether to use dual-stack.",
            "required": True,
            "default": False,
        },
        "UseFIPS": {
            "type": "Boolean",
            "builtIn": "AWS::UseFIPS",
            "documentation": "Whether to use FIPS-compliant regional endpoint.",
            "required": True,
            "default": False,
        },
        "Endpoint": {
            "type": "String",
            "builtIn": "SDK::Endpoint",
            "documentation": "Override the endpoint.",
        },
    },
    "conditions": (
        {"fn": "isSet", "argv": ({"ref": "Endpoint"},)},
        {"fn": "isSet", "argv": ({"ref": "Region"},)},
        {
            "fn": "aws.partition",
            "argv": ({"ref": "Region"},),
            "assign": "PartitionResult",
        },
        {
            "fn": "booleanEquals",
            "argv": (
                {"ref": "UseFIPS"},
                True,
            ),
        },
        {
            "fn": "booleanEquals",
            "argv": (
                {"ref": "UseDualStack"},
                True,
            ),
        },
        {
            "fn": "booleanEquals",
            "argv": (
                {
                    "fn": "getAttr",
                    "argv": (
                        {"ref": "PartitionResult"},
                        "supportsDualStack",
                    ),
                },
                True,
            ),
        },
        {
            "fn": "booleanEquals",
            "argv": (
                {
                    "fn": "getAttr",
                    "argv": (
                        {"ref": "PartitionResult"},
                        "supportsFIPS",
                    ),
                },
                True,
            ),
        },
        {
            "fn": "stringEquals",
            "argv": (
                {
                    "fn": "getAttr",
                    "argv": (
                        {"ref": "PartitionResult"},
                        "name",
                    ),
                },
                "aws-us-gov",
            ),
        },
    ),
    "results": (
        {
            "conditions": (),
            "error": "Invalid Configuration: FIPS and custom endpoint are not supported",
            "type": "error",
        },
        {
            "conditions": (),
            "error": "Invalid Configuration: Dualstack and custom endpoint are not supported",
            "type": "error",
        },
        {
            "conditions": (),
            "endpoint": {"url": {"ref": "Endpoint"}},
            "type": "endpoint",
        },
        {
            "conditions": (),
            "endpoint": {
                "url": "https://ENDPOINT_PREFIX-fips.{Region}.{PartitionResult#dualStackDnsSuffix}"
            },
            "type": "endpoint",
        },
        {
            "conditions": (),
            "error": "FIPS and DualStack are enabled, but this partition does not support one or both",
            "type": "error",
        },
        {
            "conditions": (),
            "endpoint": {"url": "https://ENDPOINT_PREFIX.{Region}.amazonaws.com"},
            "type": "endpoint",
        },
        {
            "conditions": (),
            "endpoint": {
                "url": "https://ENDPOINT_PREFIX-fips.{Region}.{PartitionResult#dnsSuffix}"
            },
            "type": "endpoint",
        },
        {
            "conditions": (),
            "error": "FIPS is enabled but this partition does not support FIPS",
            "type": "error",
        },
        {
            "conditions": (),
            "endpoint": {
                "url": "https://ENDPOINT_PREFIX.{Region}.{PartitionResult#dualStackDnsSuffix}"
            },
            "type": "endpoint",
        },
        {
            "conditions": (),
            "error": "DualStack is enabled but this partition does not support DualStack",
            "type": "error",
        },
        {
            "conditions": (),
            "endpoint": {
                "url": "https://ENDPOINT_PREFIX.{Region}.{PartitionResult#dnsSuffix}"
            },
            "type": "endpoint",
        },
        {
            "conditions": (),
            "error": "Invalid Configuration: Missing Region",
            "type": "error",
        },
    ),
    "root": 2,
    "nodeCount": 14,
    "nodes": "/////wAAAAH/////AAAAAAAAAA0AAAADAAAAAQAAAAQF9eEMAAAAAgAAAAUF9eEMAAAAAwAAAAgAAAAGAAAABAAAAAcF9eELAAAABQX14QkF9eEKAAAABAAAAAsAAAAJAAAABgAAAAoF9eEIAAAABwX14QYF9eEHAAAABQAAAAwF9eEFAAAABgX14QQF9eEFAAAAAwX14QEAAAAOAAAABAX14QIF9eED",
}
