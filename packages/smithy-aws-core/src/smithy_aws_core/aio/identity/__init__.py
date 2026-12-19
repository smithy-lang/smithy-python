#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from smithy_core.aio.interfaces.identity import AsyncIdentityResolver

from ...identity.components import AWSCredentialsIdentity, AWSIdentityProperties
from .chain import AsyncIdentityChain
from .environment import AsyncEnvironmentCredentialsResolver
from .process import AsyncProcessCredentialsResolver
from .static import AsyncStaticCredentialsResolver

type AsyncAWSCredentialsResolver = AsyncIdentityResolver[
    AWSCredentialsIdentity, AWSIdentityProperties
]

__all__ = (
    "AsyncAWSCredentialsResolver",
    "AsyncEnvironmentCredentialsResolver",
    "AsyncIdentityChain",
    "AsyncProcessCredentialsResolver",
    "AsyncStaticCredentialsResolver",
)
