#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from typing import Any, ClassVar, TypeVar

from smithy_http.client import HttpClient

from ._private.aws_client import (
    install_aws_request_plugin as _install_aws_request_plugin,
)

__all__ = ["AwsClient"]

_C = TypeVar("_C")


class AwsClient(HttpClient[_C]):
    """The base of generated sync AWS clients.

    It adds the AWS request plugin before the client's other plugins. The Smithy HTTP
    base adds its request plugin after those and before the caller's. A generated
    client sets ``_sdk_id`` and ``_sdk_version``.
    """

    _sdk_id: ClassVar[str]
    _sdk_version: ClassVar[str]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        _install_aws_request_plugin(cls)
