from smithy_aws_core.interceptors.user_agent import UserAgentInterceptor

from querycompatible_awsjson10_client import __version__
from querycompatible_awsjson10_client.aio.config import (
    AsyncQueryCompatibleJSONRPC10Config,
)


def aws_request_plugin(config: AsyncQueryCompatibleJSONRPC10Config) -> None:
    "Add the interceptors every AWS client applies to requests."
    config.interceptors.append(
        UserAgentInterceptor(
            ua_suffix=config.user_agent_extra,
            ua_app_id=config.sdk_ua_app_id,
            sdk_version=__version__,
            service_id="Query_Compatible_JSON_RPC_10",
        )
    )
