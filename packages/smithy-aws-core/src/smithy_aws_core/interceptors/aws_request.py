#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import os
from typing import Any
from urllib.parse import quote

from smithy_core.interceptors import RequestContext
from smithy_http import Field
from smithy_http.interfaces import HTTPRequest

from .user_agent import UserAgentInterceptor

_TRACE_ID_HEADER = "X-Amzn-Trace-Id"
_LAMBDA_FUNCTION_NAME_ENV = "AWS_LAMBDA_FUNCTION_NAME"
_TRACE_ID_ENV = "_X_AMZN_TRACE_ID"

# Characters a trace ID may contain, which services do not expect to be encoded.
# quote() also leaves alphanumeric characters alone.
_SAFE_CHARS = "-=;:+&[]{}\"',"

__all__ = ["AwsRequestInterceptor"]


class AwsRequestInterceptor(UserAgentInterceptor):
    """Applies the features every AWS client adds to its requests.

    Today these are the AWS fields of the User-Agent header and Lambda recursion
    detection. Features that apply to all AWS clients belong here rather than in an
    interceptor of their own.
    """

    def modify_before_signing(
        self, context: RequestContext[Any, HTTPRequest]
    ) -> HTTPRequest:
        """Propagate Lambda's trace ID so services can detect recursive calls."""
        request = context.transport_request

        # Read on every attempt: Lambda rewrites the trace ID per invocation,
        # and a client may outlive one.
        if not os.environ.get(_LAMBDA_FUNCTION_NAME_ENV):
            return request

        trace_id = os.environ.get(_TRACE_ID_ENV)
        if not trace_id:
            return request

        # A value from the model, the caller, or a service customization wins.
        if _TRACE_ID_HEADER in request.fields:
            return request

        request.fields.set_field(
            Field(name=_TRACE_ID_HEADER, values=[quote(trace_id, safe=_SAFE_CHARS)])
        )
        return request
