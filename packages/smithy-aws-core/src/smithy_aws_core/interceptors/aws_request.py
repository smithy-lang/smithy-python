#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import functools
import os
import uuid
from importlib.metadata import PackageNotFoundError, version
from typing import Any
from urllib.parse import quote

import smithy_core
from smithy_core.auth import RESOLVED_IDENTITY
from smithy_core.callers import CALLER, Caller
from smithy_core.endpoints import STATIC_ENDPOINT_CONFIG
from smithy_core.interceptors import Interceptor, RequestContext
from smithy_core.interfaces import TypedProperties
from smithy_core.retries import (
    RETRY_ATTEMPT,
    RETRY_STRATEGY,
    AdaptiveRetryStrategy,
    StandardRetryStrategy,
)
from smithy_core.types import PropertyKey as _PropertyKey
from smithy_http import Field
from smithy_http.compression import REQUEST_COMPRESSION_ENCODING
from smithy_http.interceptors.user_agent import USER_AGENT
from smithy_http.interfaces import HTTPRequest
from smithy_http.user_agent import RawStringUserAgentComponent, UserAgentComponent

from .. import __version__
from ..business_metrics import (
    FEATURE_IDS,
    AwsFeatureId,
    encode_feature_ids,
    register_feature_id,
)

__all__ = ["AwsRequestInterceptor"]

_USERAGENT_SDK_NAME = "aws-sdk-python"

_TRACE_ID_HEADER = "X-Amzn-Trace-Id"
_LAMBDA_FUNCTION_NAME_ENV = "AWS_LAMBDA_FUNCTION_NAME"
_TRACE_ID_ENV = "_X_AMZN_TRACE_ID"
_SAFE_CHARS = "-=;:+&[]{}\"',"

_INVOCATION_ID_HEADER = "amz-sdk-invocation-id"
_RETRY_INFO_HEADER = "amz-sdk-request"
# The ID that every attempt of one call sends in amz-sdk-invocation-id.
_INVOCATION_ID = _PropertyKey(key="amz_sdk_invocation_id", value_type=str)

_SMITHY_PROTOCOL_HEADER = "Smithy-Protocol"
_SMITHY_PROTOCOL_FEATURE_IDS = {
    "rpc-v2-cbor": AwsFeatureId.PROTOCOL_RPC_V2_CBOR,
}

_COMPRESSION_FEATURE_IDS = {
    "gzip": AwsFeatureId.GZIP_REQUEST_COMPRESSION,
}

_CALLER_FEATURE_IDS = {
    Caller.PAGINATOR: AwsFeatureId.PAGINATOR,
    Caller.WAITER: AwsFeatureId.WAITER,
}


class AwsRequestInterceptor(Interceptor[Any, Any, Any, Any]):
    """Applies the features every AWS client adds to its requests.

    Today these are the AWS fields of the User-Agent header, the retry information
    headers and Lambda recursion detection. Features that apply to all AWS clients
    belong here.
    """

    def __init__(
        self,
        *,
        ua_suffix: str | None,
        ua_app_id: str | None,
        sdk_version: str,
        service_id: str,
    ) -> None:
        """Initialize the AwsRequestInterceptor.

        Args:
            ua_suffix: Additional suffix to be added to the UserAgent header.
            ua_app_id: User defined and opaque application ID to be added to the
                UserAgent header.
            sdk_version: SDK version to be added to the UserAgent header.
            service_id: ServiceId to be added to the UserAgent header.
        """
        super().__init__()
        self._ua_suffix = ua_suffix
        self._ua_app_id = ua_app_id
        self._sdk_version = sdk_version
        self._service_id = service_id
        self._execution_env = os.environ.get("AWS_EXECUTION_ENV")

    def read_after_serialization(self, context: RequestContext[Any, Any]) -> None:
        if USER_AGENT in context.properties:
            user_agent = context.properties[USER_AGENT]
            user_agent.sdk_metadata = self._build_sdk_metadata()
            user_agent.api_metadata.append(
                UserAgentComponent("api", self._service_id, self._sdk_version)
            )

            if self._execution_env:
                user_agent.env_metadata.append(
                    UserAgentComponent("exec-env", self._execution_env)
                )

            if self._ua_app_id is not None:
                user_agent.additional_metadata.append(
                    UserAgentComponent("app", self._ua_app_id)
                )

            if self._ua_suffix is not None:
                user_agent.additional_metadata.append(
                    RawStringUserAgentComponent(self._ua_suffix)
                )

        self._register_retry_mode(context.properties)
        self._register_endpoint_override(context.properties)
        self._register_caller(context.properties)
        self._register_compression(context.properties)

    def modify_before_signing(
        self, context: RequestContext[Any, HTTPRequest]
    ) -> HTTPRequest:
        request = context.transport_request
        self._set_retry_headers(request, context.properties)

        # Read on every attempt: Lambda rewrites the trace ID per invocation,
        # and a client may outlive one.
        if not os.environ.get(_LAMBDA_FUNCTION_NAME_ENV):
            return request

        trace_id = os.environ.get(_TRACE_ID_ENV)
        if not trace_id:
            return request

        if _TRACE_ID_HEADER in request.fields:
            return request

        request.fields.set_field(
            Field(name=_TRACE_ID_HEADER, values=[quote(trace_id, safe=_SAFE_CHARS)])
        )
        return request

    def modify_before_transmit(
        self, context: RequestContext[Any, HTTPRequest]
    ) -> HTTPRequest:
        # Runs on every attempt, after identity resolution and signing, so features
        # registered up to that point are included. User-Agent isn't signed by AWS
        # auth schemes, so changing it after signing doesn't affect the signature.
        request = context.transport_request
        self._register_resolved_account_id(context.properties)
        self._register_protocol(context.properties, request)
        encoded = encode_feature_ids(context.properties.get(FEATURE_IDS, {}))
        if encoded and "User-Agent" in request.fields:
            user_agent = request.fields["User-Agent"].as_string()
            request.fields.set_field(
                Field(name="User-Agent", values=[f"{user_agent} m/{encoded}"])
            )
        return request

    def _set_retry_headers(
        self, request: HTTPRequest, properties: TypedProperties
    ) -> None:
        # The retry loop sets the attempt number. Without it there's nothing to
        # report, so the headers aren't sent.
        if (attempt := properties.get(RETRY_ATTEMPT)) is None:
            return

        # One random ID per call, so a service can tell which requests are
        # attempts of the same call.
        if (invocation_id := properties.get(_INVOCATION_ID)) is None:
            invocation_id = properties[_INVOCATION_ID] = str(uuid.uuid4())
        request.fields.set_field(
            Field(name=_INVOCATION_ID_HEADER, values=[invocation_id])
        )

        value = f"attempt={attempt}"
        # A custom strategy may not set max_attempts, so it's read with a default.
        max_attempts = getattr(properties.get(RETRY_STRATEGY), "max_attempts", None)
        if (
            isinstance(max_attempts, int)
            and not isinstance(max_attempts, bool)
            and max_attempts >= 1
        ):
            value += f"; max={max_attempts}"
        request.fields.set_field(Field(name=_RETRY_INFO_HEADER, values=[value]))

    def _register_retry_mode(self, properties: TypedProperties) -> None:
        # Adaptive is a subclass of standard, so it's checked first. Other
        # strategies have no feature ID and aren't reported.
        strategy = properties.get(RETRY_STRATEGY)
        if isinstance(strategy, AdaptiveRetryStrategy):
            register_feature_id(properties, AwsFeatureId.RETRY_MODE_ADAPTIVE)
        elif isinstance(strategy, StandardRetryStrategy):
            register_feature_id(properties, AwsFeatureId.RETRY_MODE_STANDARD)

    def _register_endpoint_override(self, properties: TypedProperties) -> None:
        config = properties.get(STATIC_ENDPOINT_CONFIG)
        if config is not None and config.endpoint_uri is not None:
            register_feature_id(properties, AwsFeatureId.ENDPOINT_OVERRIDE)

    def _register_caller(self, properties: TypedProperties) -> None:
        # Set by smithy-core on calls a paginator or waiter makes for the user.
        caller = properties.get(CALLER)
        if caller is not None and (feature_id := _CALLER_FEATURE_IDS.get(caller)):
            register_feature_id(properties, feature_id)

    def _register_protocol(
        self, properties: TypedProperties, request: HTTPRequest
    ) -> None:
        # Smithy RPC v2 protocols name themselves in this header on every request.
        if _SMITHY_PROTOCOL_HEADER not in request.fields:
            return
        protocol = request.fields[_SMITHY_PROTOCOL_HEADER].as_string()
        if feature_id := _SMITHY_PROTOCOL_FEATURE_IDS.get(protocol):
            register_feature_id(properties, feature_id)

    def _register_compression(self, properties: TypedProperties) -> None:
        # Set by smithy-http only when it compressed the request body.
        encoding = properties.get(REQUEST_COMPRESSION_ENCODING)
        if encoding is not None and (
            feature_id := _COMPRESSION_FEATURE_IDS.get(encoding)
        ):
            register_feature_id(properties, feature_id)

    def _register_resolved_account_id(self, properties: TypedProperties) -> None:
        identity = properties.get(RESOLVED_IDENTITY)
        if getattr(identity, "account_id", None):
            register_feature_id(properties, AwsFeatureId.RESOLVED_ACCOUNT_ID)

    def _build_sdk_metadata(self) -> list[UserAgentComponent]:
        return [
            UserAgentComponent(_USERAGENT_SDK_NAME, __version__),
            UserAgentComponent("md", "smithy-core", smithy_core.__version__),
            *_crt_version(),
        ]


# Cached since metadata lookups scan installed distributions on every request.
@functools.cache
def _crt_version() -> tuple[UserAgentComponent, ...]:
    # Reading metadata keeps awscrt optional without loading its native module.
    try:
        return (UserAgentComponent("md", "awscrt", version("awscrt")),)
    except PackageNotFoundError:
        return ()
