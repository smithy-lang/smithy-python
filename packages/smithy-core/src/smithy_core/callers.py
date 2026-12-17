#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""What made an operation call on the user's behalf.

Paginators and waiters record themselves in the request properties of each call they
make, so other components, such as an AWS client's User-Agent, can tell those calls
apart.
"""

from enum import StrEnum, unique

from .types import PropertyKey

__all__ = ["CALLER", "Caller"]


@unique
class Caller(StrEnum):
    """Components that make operation calls on the user's behalf."""

    PAGINATOR = "paginator"
    """A paginator, which makes one call per page."""

    WAITER = "waiter"
    """A waiter, which makes one call per attempt."""


CALLER = PropertyKey(key="caller", value_type=Caller)
"""What made the call, when it wasn't made by the user directly."""
