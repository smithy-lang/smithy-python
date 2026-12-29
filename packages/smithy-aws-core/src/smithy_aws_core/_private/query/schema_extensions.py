#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Query metadata cached on schemas, computed once per schema instead of per value."""

from smithy_core.schemas import Schema, SchemaExtension
from smithy_core.traits import TimestampFormatTrait, XMLFlattenedTrait, XMLNameTrait
from smithy_core.types import TimestampFormat

from ...traits import Ec2QueryNameTrait


def query_key(schema: Schema) -> str:
    """Resolve the awsQuery key segment of a member.

    Args:
        schema: The member schema.

    Returns:
        `@xmlName` when present, otherwise the member name.
    """
    if (xml_name := schema.get_trait(XMLNameTrait)) is not None:
        return xml_name.value
    return schema.expect_member_name()


def ec2_query_key(schema: Schema) -> str:
    """Resolve the ec2Query key segment of a member.

    Args:
        schema: The member schema.

    Returns:
        `@ec2QueryName`, else the capitalized `@xmlName`, else the
        capitalized member name.
    """
    if (ec2_name := schema.get_trait(Ec2QueryNameTrait)) is not None:
        return ec2_name.value
    if (xml_name := schema.get_trait(XMLNameTrait)) is not None:
        return _capitalize(xml_name.value)
    return _capitalize(schema.expect_member_name())


def is_flattened(schema: Schema) -> bool:
    """Whether a list or map is `@xmlFlattened`.

    Args:
        schema: The collection schema, or a member targeting one.

    Returns:
        True when the schema has `@xmlFlattened`.
    """
    return schema.get_trait(XMLFlattenedTrait) is not None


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


def _capitalize(value: str) -> str:
    return value[:1].upper() + value[1:] if value else value


QUERY_KEY = SchemaExtension(query_key)
"""The awsQuery key segment of a member schema."""

EC2_QUERY_KEY = SchemaExtension(ec2_query_key)
"""The ec2Query key segment of a member schema."""

FLATTENED = SchemaExtension(is_flattened)
"""Whether a list or map schema is `@xmlFlattened`."""

TIMESTAMP_FORMAT = SchemaExtension(timestamp_format)
"""The modeled `@timestampFormat` of a schema, or None."""
