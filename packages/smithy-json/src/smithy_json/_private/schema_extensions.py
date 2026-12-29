#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""JSON metadata cached on schemas, computed once per schema instead of per value."""

from collections.abc import Mapping
from json.encoder import encode_basestring

from smithy_core.schemas import Schema, SchemaExtension
from smithy_core.traits import JSONNameTrait, TimestampFormatTrait
from smithy_core.types import TimestampFormat


def json_name_key(schema: Schema) -> str:
    """Build the encoded object key of a member, using `@jsonName` when present.

    Args:
        schema: The member schema.

    Returns:
        The JSON-encoded key followed by a colon, e.g. `"name":`.
    """
    json_name = schema.get_trait(JSONNameTrait)
    name = json_name.value if json_name is not None else schema.expect_member_name()
    return f"{encode_basestring(name)}:"


def member_name_key(schema: Schema) -> str:
    """Build the encoded object key of a member, using the member name.

    Args:
        schema: The member schema.

    Returns:
        The JSON-encoded key followed by a colon, e.g. `"name":`.
    """
    return f"{encode_basestring(schema.expect_member_name())}:"


def members_by_json_name(schema: Schema) -> Mapping[str, Schema]:
    """Index a structure's members by `@jsonName`, falling back to member name.

    Args:
        schema: The structure or union schema, or a member targeting one.

    Returns:
        The member schemas keyed by their JSON object key.
    """
    members: dict[str, Schema] = {}
    for member_name, member in (schema.member_target or schema).members.items():
        json_name = member.get_trait(JSONNameTrait)
        members[json_name.value if json_name is not None else member_name] = member
    return members


def members_by_member_name(schema: Schema) -> Mapping[str, Schema]:
    """Get a structure's members keyed by member name.

    Args:
        schema: The structure or union schema, or a member targeting one.

    Returns:
        The member schemas keyed by member name.
    """
    return (schema.member_target or schema).members


def member_names_by_json_name(schema: Schema) -> Mapping[str, str]:
    """Map each `@jsonName` of a structure's members to its member name.

    Args:
        schema: The structure or union schema.

    Returns:
        The member names keyed by `@jsonName`, only for members that have
        one.
    """
    names: dict[str, str] = {}
    for member_name, member in schema.members.items():
        if (json_name := member.get_trait(JSONNameTrait)) is not None:
            names[json_name.value] = member_name
    return names


def timestamp_format(schema: Schema) -> TimestampFormat | None:
    """Get the modeled timestamp format of a schema.

    Args:
        schema: The timestamp schema, or a member targeting one.

    Returns:
        The `@timestampFormat` value, or None when it is not modeled.
    """
    if (trait := schema.get_trait(TimestampFormatTrait)) is not None:
        return trait.format
    return None


JSON_NAME_KEY = SchemaExtension(json_name_key)
"""The encoded object key of a member schema, using `@jsonName` when present."""

MEMBER_NAME_KEY = SchemaExtension(member_name_key)
"""The encoded object key of a member schema, using the member name."""

JSON_NAME_MEMBERS = SchemaExtension(members_by_json_name)
"""The members of a structure, or a member targeting one, keyed by `@jsonName`."""

MEMBER_NAME_MEMBERS = SchemaExtension(members_by_member_name)
"""The members of a structure, or a member targeting one, keyed by member name."""

JSON_NAME_TO_MEMBER_NAME = SchemaExtension(member_names_by_json_name)
"""The member names of a structure schema keyed by `@jsonName`."""

TIMESTAMP_FORMAT = SchemaExtension(timestamp_format)
"""The modeled `@timestampFormat` of a schema, or None."""
