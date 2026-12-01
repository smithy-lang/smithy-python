#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from .user_agent import UserAgentInterceptor

__all__ = ["AwsRequestInterceptor"]


class AwsRequestInterceptor(UserAgentInterceptor):
    """Applies the features every AWS client adds to its requests.

    Features that apply to all AWS clients belong here rather than in an interceptor
    of their own. Today that is the AWS fields of the User-Agent header.
    """
