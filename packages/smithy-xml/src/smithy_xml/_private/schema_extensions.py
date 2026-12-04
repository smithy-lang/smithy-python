#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""XML data computed once per schema and cached on it.

The codec reads XML traits through these instead of once per value: element and
attribute names, whether a member is an attribute or flattened, and a member's
timestamp format.
"""

from dataclasses import dataclass

from smithy_core.schemas import Schema, SchemaExtension
from smithy_core.traits import (
    TimestampFormatTrait,
    XMLAttributeTrait,
    XMLFlattenedTrait,
)
from smithy_core.types import TimestampFormat

from .traits import member_xml_name


@dataclass(frozen=True, slots=True)
class XMLStructInfo:
    """How a struct or union's members appear in XML."""

    elements: dict[str, Schema]
    """Each element member by its local XML name."""

    flattened: frozenset[str]
    """The local names of flattened element members."""

    attributes: tuple[tuple[str, Schema], ...]
    """Each attribute member with its local attribute name."""


@dataclass(frozen=True, slots=True)
class XMLMemberInfo:
    """XML traits of a member, list, or map schema."""

    flattened: bool
    """Whether the schema has ``@xmlFlattened``."""

    timestamp_format: TimestampFormat | None
    """The ``@timestampFormat`` format, or None when the schema has none."""


@dataclass(frozen=True, slots=True)
class XMLMapInfo:
    """The element names of a map's entries."""

    key_name: str
    value_name: str


def _local_attr_name(name: str) -> str:
    return name.rpartition(":")[2]


def _struct_info(schema: Schema) -> XMLStructInfo:
    elements: dict[str, Schema] = {}
    flattened: set[str] = set()
    attributes: list[tuple[str, Schema]] = []
    for member in schema.members.values():
        name = member_xml_name(member)
        if XMLAttributeTrait in member:
            attributes.append((_local_attr_name(name), member))
            continue
        elements[name] = member
        if XMLFlattenedTrait in member:
            flattened.add(name)
    return XMLStructInfo(
        elements=elements,
        flattened=frozenset(flattened),
        attributes=tuple(attributes),
    )


def _member_info(schema: Schema) -> XMLMemberInfo:
    trait = schema.get_trait(TimestampFormatTrait)
    return XMLMemberInfo(
        flattened=XMLFlattenedTrait in schema,
        timestamp_format=trait.format if trait is not None else None,
    )


def _map_info(schema: Schema) -> XMLMapInfo:
    return XMLMapInfo(
        key_name=member_xml_name(schema.members["key"]),
        value_name=member_xml_name(schema.members["value"]),
    )


XML_STRUCT_EXTENSION = SchemaExtension(_struct_info)
"""The ``XMLStructInfo`` of a struct or union schema."""

XML_MEMBER_EXTENSION = SchemaExtension(_member_info)
"""The ``XMLMemberInfo`` of a member, list, or map schema."""

XML_MAP_EXTENSION = SchemaExtension(_map_info)
"""The ``XMLMapInfo`` of a map schema."""
