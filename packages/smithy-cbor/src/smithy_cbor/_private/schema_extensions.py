#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""CBOR metadata cached on schemas, computed once per schema instead of per value."""

from collections.abc import Mapping

from smithy_core.schemas import Schema, SchemaExtension

_MAJOR_TEXT = 3 << 5
_W_1BYTE = 24


def encode_text_head(length: int) -> bytes:
    """Encode the head of a definite-length text string.

    Args:
        length: The UTF-8 byte length of the string.

    Returns:
        The smallest CBOR head for that length.
    """
    if length < _W_1BYTE:
        return bytes((_MAJOR_TEXT | length,))
    if length < 0x100:
        return bytes((_MAJOR_TEXT | _W_1BYTE, length))
    if length < 0x10000:
        return bytes((_MAJOR_TEXT | 25,)) + length.to_bytes(2, "big")
    return bytes((_MAJOR_TEXT | 26,)) + length.to_bytes(4, "big")


def encoded_member_key(schema: Schema) -> bytes:
    """Encode a member's name as a CBOR text string, head included.

    Args:
        schema: The member schema.

    Returns:
        The CBOR bytes of the member's map key.
    """
    encoded = schema.expect_member_name().encode("utf-8")
    return encode_text_head(len(encoded)) + encoded


def members_by_encoded_key(schema: Schema) -> Mapping[bytes, Schema]:
    """Index a structure's members by the CBOR bytes of their map keys.

    Args:
        schema: The structure or union schema, or a member targeting one.

    Returns:
        The member schemas keyed by their encoded keys, head included.
    """
    members = (schema.member_target or schema).members
    return {member.get_extension(MEMBER_KEY): member for member in members.values()}


MEMBER_KEY = SchemaExtension(encoded_member_key)
"""The CBOR map key of a member schema, head included."""

MEMBERS_BY_KEY = SchemaExtension(members_by_encoded_key)
"""The members of a structure schema keyed by their encoded CBOR map keys."""
