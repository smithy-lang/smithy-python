#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Any, ClassVar

from smithy_core.client import Client

from ._private.aws_client import (
    install_aws_request_plugin as _install_aws_request_plugin,
)

__all__ = ["AwsClient"]


class AwsClient[C](Client[C]):
    """The base of generated sync AWS clients.

    It adds only the AWS request plugin, which runs before the client's other plugins
    and the caller's. A generated client sets ``_sdk_id`` and ``_sdk_version``.
    """

    _sdk_id: ClassVar[str]
    _sdk_version: ClassVar[str]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        _install_aws_request_plugin(cls)
