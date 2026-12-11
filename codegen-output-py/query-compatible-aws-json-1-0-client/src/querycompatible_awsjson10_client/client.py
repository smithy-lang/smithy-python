from __future__ import annotations

from typing import Any, Unpack, cast, overload

from smithy_aws_core.client import AwsClient
from smithy_aws_core.config.merged_config import MergedConfig
from smithy_aws_core.config.types import ConfigSource
from smithy_aws_core.identity.chain.resolver import IdentityChain
from smithy_aws_core.identity.components import AWSCredentialsIdentity
from smithy_http.interfaces import HTTPClient

from querycompatible_awsjson10_client import __version__, models
from querycompatible_awsjson10_client.config import (
    Plugin,
    QueryCompatibleJSONRPC10Config,
    QueryCompatibleJSONRPC10ConfigOverrides,
)


class QueryCompatibleJSONRPC10Client(AwsClient[QueryCompatibleJSONRPC10Config]):
    "Client for QueryCompatibleJsonRpc10."

    def __init__(
        self,
        config: QueryCompatibleJSONRPC10Config | None = None,
        plugins: list[Plugin] | None = None,
        **inputs: Unpack[QueryCompatibleJSONRPC10ConfigOverrides],
    ) -> None:
        super().__init__(config, plugins, **inputs)

    @overload
    def query_compatible_operation(
        self,
        request: models.QueryCompatibleOperationInput
        | models.QueryCompatibleOperationInputDict,
        /,
        *,
        plugins: list[Plugin] | None = None,
    ) -> models.QueryCompatibleOperationOutput: ...

    @overload
    def query_compatible_operation(
        self,
        /,
        *,
        plugins: list[Plugin] | None = None,
        **kwargs: Unpack[models.QueryCompatibleOperationInputDict],
    ) -> models.QueryCompatibleOperationOutput:
        """
        Invokes the QueryCompatibleOperation operation.

        Args:
            plugins:
                Callables that change the configuration for this call only.

        Returns:
            An instance of `QueryCompatibleOperationOutput`.
        """

    def query_compatible_operation(
        self, /, *args: object, plugins: list[Plugin] | None = None, **kwargs: object
    ) -> models.QueryCompatibleOperationOutput:
        return self._invoke(
            self._select_input(models.QUERY_COMPATIBLE_OPERATION, args, kwargs),
            models.QUERY_COMPATIBLE_OPERATION,
            [],
            plugins,
        )

    def _new_config(self, inputs: dict[str, Any]) -> QueryCompatibleJSONRPC10Config:
        return QueryCompatibleJSONRPC10Config.resolve(**inputs)

    _sdk_id = "Query_Compatible_JSON_RPC_10"
    _sdk_version = __version__

    def _post_setup(self, config: QueryCompatibleJSONRPC10Config) -> None:
        if config.aws_credentials_identity_resolver is None:
            config_file, profile_name = self._profile_overrides(config)
            config.aws_credentials_identity_resolver = IdentityChain.create(
                AWSCredentialsIdentity,
                config_file=config_file,
                profile_name=profile_name,
                region_override=config.region,
                http_client=cast(HTTPClient | None, config.transport),
            )

    def _profile_overrides(
        self, config: QueryCompatibleJSONRPC10Config
    ) -> tuple[MergedConfig | None, str | None]:
        config_context = config.resolution_context()
        config_file = None
        profile_name = None
        if config_context is not None:
            config_file = config_context.parsed_profiles()
            if config_context.profile_source is ConfigSource.OVERRIDE:
                profile_name = config_context.profile_name
        return config_file, profile_name
