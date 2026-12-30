# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

__all__ = (
    "AWSSDKWarning",
    "BaseAWSSDKException",
    "MissingDependencyException",
    "MissingExpectedParameterException",
    "ResourceLifecycleError",
    "SigningKeyDerivationException",
)


class AWSSDKWarning(UserWarning):
    """Base category for warnings the SDK emits."""


class BaseAWSSDKException(Exception):
    """Top-level exception to capture SDK-related errors."""


class MissingDependencyException(BaseAWSSDKException, ImportError):
    """An optional dependency a feature needs isn't installed."""


class MissingExpectedParameterException(BaseAWSSDKException, ValueError):
    """Some APIs require specific signing properties to be present."""


class ResourceLifecycleError(BaseAWSSDKException, RuntimeError):
    """A resource was used after it was closed or finalized."""


class SigningKeyDerivationException(BaseAWSSDKException, ValueError):
    """A signing key couldn't be derived from the credentials."""
