# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Internal helpers shared by serializers."""

from .exceptions import SerializationError
from .types import UnknownEnumMixin

__all__ = ["reject_corrected_enum"]


def reject_corrected_enum(value: object) -> None:
    """Reject error-corrected enum placeholders during serialization."""
    if type(value) is str or type(value) is int or type(value) is float:
        return
    if isinstance(value, UnknownEnumMixin) and getattr(
        value, "_smithy_corrected", False
    ):
        raise SerializationError("Error-corrected enum values may not be serialized.")
