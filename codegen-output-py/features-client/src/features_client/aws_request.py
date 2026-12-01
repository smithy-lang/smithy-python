from smithy_aws_core.interceptors.user_agent import UserAgentInterceptor

from features_client import __version__
from features_client.config import FieldNotesConfig


def aws_request_plugin(config: FieldNotesConfig) -> None:
    "Add the interceptors every AWS client applies to requests."
    config.interceptors.append(
        UserAgentInterceptor(
            ua_suffix=config.user_agent_extra,
            ua_app_id=config.sdk_ua_app_id,
            sdk_version=__version__,
            service_id="Field_Notes",
        )
    )
