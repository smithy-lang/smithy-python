#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
from dataclasses import fields
from typing import TypeVar

from ..interfaces import HTTPClientConfiguration

_C = TypeVar("_C", bound=HTTPClientConfiguration)


def specialize(config: HTTPClientConfiguration | None, cls: type[_C]) -> _C:
    """Convert a base client configuration to a client's own configuration type."""
    if config is None:
        return cls()
    if isinstance(config, cls):
        return config
    # CAUTION: a None in the base configuration means "unset", which some clients'
    # own configurations read as "no limit", so None values aren't copied.
    values = {
        field.name: value
        for field in fields(HTTPClientConfiguration)
        if (value := getattr(config, field.name)) is not None
    }
    return cls(**values)
