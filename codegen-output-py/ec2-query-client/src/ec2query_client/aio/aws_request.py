from smithy_aws_core.interceptors.user_agent import UserAgentInterceptor

from ec2query_client import __version__
from ec2query_client.aio.config import AsyncEC2ProtocolConfig


def aws_request_plugin(config: AsyncEC2ProtocolConfig) -> None:
    "Add the interceptors every AWS client applies to requests."
    config.interceptors.append(
        UserAgentInterceptor(
            ua_suffix=config.user_agent_extra,
            ua_app_id=config.sdk_ua_app_id,
            sdk_version=__version__,
            service_id="EC2_Protocol",
        )
    )
