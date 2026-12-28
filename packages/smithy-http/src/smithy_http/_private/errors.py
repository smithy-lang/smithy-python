#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from smithy_core.exceptions import ClientTransportError


def transport_error[E: ClientTransportError](
    error_type: type[E], cause: BaseException
) -> E:
    """Create a transport error whose message names the library error it maps."""
    detail = str(cause)
    name = type(cause).__name__
    return error_type(message=f"{name}: {detail}" if detail else name)
