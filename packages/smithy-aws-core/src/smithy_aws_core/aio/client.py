#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Any, ClassVar

from smithy_http.aio.client import AsyncHttpClient

from .._private.aws_client import (
    install_aws_request_plugin as _install_aws_request_plugin,
)

__all__ = ["AsyncAwsClient"]


class AsyncAwsClient[C](AsyncHttpClient[C]):
    """The base of generated async AWS clients.

    It adds the AWS request plugin before the client's other plugins. The Smithy HTTP
    base adds its request plugin after those and before the caller's. A generated
    client sets ``_sdk_id`` and ``_sdk_version``.
    """

    _sdk_id: ClassVar[str]
    _sdk_version: ClassVar[str]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        _install_aws_request_plugin(cls)
