from smithy_aws_core.interceptors.user_agent import UserAgentInterceptor

from awsquery_client import __version__
from awsquery_client.aio.config import AsyncQueryProtocolConfig


def aws_request_plugin(config: AsyncQueryProtocolConfig) -> None:
    "Add the interceptors every AWS client applies to requests."
    config.interceptors.append(
        UserAgentInterceptor(
            ua_suffix=config.user_agent_extra,
            ua_app_id=config.sdk_ua_app_id,
            sdk_version=__version__,
            service_id="Query_Protocol",
        )
    )
