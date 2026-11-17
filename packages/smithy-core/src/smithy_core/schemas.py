#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cached_property
from itertools import count
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    NotRequired,
    Required,
    Self,
    TypedDict,
    overload,
)

from .exceptions import ExpectationNotMetError, SmithyError
from .shapes import ShapeID, ShapeType
from .traits import (
    DynamicTrait,
    EndpointTrait,
    IdempotencyTokenTrait,
    LongPollTrait,
    StreamingTrait,
    Trait,
)

if sys.version_info >= (3, 12):
    from typing import TypeVar
else:
    from typing_extensions import TypeVar


if TYPE_CHECKING:
    from ._schema_compact import StaticOperationSchema
    from .deserializers import DeserializeableShape
    from .documents import TypeRegistry
    from .serializers import SerializeableShape


__all__ = ["APIOperation", "MemberSchema", "Schema", "SchemaExtension"]

_I = TypeVar("_I", bound="SerializeableShape", infer_variance=True)
_O = TypeVar("_O", bound="DeserializeableShape", infer_variance=True)
_T = TypeVar("_T", infer_variance=True)
_TraitT = TypeVar("_TraitT", bound=Trait)


@dataclass(kw_only=True, frozen=True, init=False)
class Schema:
    """Describes a shape, its traits, and its members."""

    id: ShapeID
    shape_type: ShapeType
    traits: dict[ShapeID, "Trait | DynamicTrait"] = field(
        default_factory=dict[ShapeID, "Trait | DynamicTrait"]
    )
    members: dict[str, "Schema"] = field(default_factory=dict[str, "Schema"])
    member_target: "Schema | None" = None
    member_index: int | None = None
    if TYPE_CHECKING:
        _extensions: list[Any] | tuple[Any, ...]
        _members_by_index: tuple["Schema", ...] | None

    def __init__(
        self,
        *,
        id: ShapeID,
        shape_type: ShapeType,
        traits: list["Trait | DynamicTrait"]
        | dict[ShapeID, "Trait | DynamicTrait"]
        | None = None,
        members: list["Schema"] | dict[str, "Schema"] | None = None,
        member_target: "Schema | None" = None,
        member_index: int | None = None,
    ) -> None:
        """Initialize a schema.

        :param id: The ID of the shape.
        :param shape_type: The type of the shape.
        :param traits: Traits applied to the shape, which describe additional metadata.
        :param members: Members of the shape. These correspond to list contents,
            dataclass properties, map keys/values, and union variants.
        :param member_target: The schema that the member points to, if the shape is the
            MEMBER type.
        :param member_index: The index of the member, if the shape is the MEMBER type.
            This is used for faster match checks when all members of a shape are known.
        """
        _member_props = [
            id.member is not None,
            member_target is not None,
            member_index is not None,
        ]
        if any(_member_props) and not all(_member_props):
            raise SmithyError(
                "If any member property is set, all member properties must be set. "
                f"member_name: {id.member!r}, member_target: "
                f"{member_target!r}, member_index: {member_index!r}"
            )

        # setattr is required because the class is frozen
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "shape_type", shape_type)

        if traits:
            if isinstance(traits, list):
                traits = {t.id: t for t in traits}
        else:
            traits = {}
        object.__setattr__(self, "traits", traits)

        if members is None:
            members = {}
        elif isinstance(members, list):
            m: dict[str, Schema] = {}
            for member in sorted(members, key=lambda m: m.expect_member_index()):
                m[member.expect_member_name()] = member
            members = m
        object.__setattr__(self, "members", members)

        if member_target is not None:
            object.__setattr__(self, "member_target", member_target)

        if member_index is not None:
            object.__setattr__(self, "member_index", member_index)

        object.__setattr__(self, "_extensions", _EMPTY_SCHEMA_EXTENSIONS)
        object.__setattr__(self, "_members_by_index", None)

    def __contains__(self, item: Any) -> bool:
        """Returns whether the schema has the given member or trait."""
        match item:
            case type():
                if issubclass(item, Trait):
                    return item.id in self.traits
                return False
            case ShapeID():
                if (member := item.member) is not None:
                    if self.id.with_member(member) == item:
                        return member in self.members
                    return False
                return item in self.traits
            case str():
                return item in self.members
            case _:
                return False

    @property
    def member_name(self) -> str | None:
        """The name of the member, if the shape is the MEMBER type."""
        return self.id.member

    @property
    def members_by_index(self) -> tuple["Schema", ...]:
        """Return members in dense member-index order.

        The tuple is built lazily so recursive schemas can finish populating their
        member map during module initialization. Like schema extension values, it
        assumes the schema is not mutated after its runtime metadata is first used.
        """
        members = self._members_by_index
        if members is None:
            members = tuple(
                sorted(
                    self.members.values(),
                    key=lambda member: member.expect_member_index(),
                )
            )
            for index, member in enumerate(members):
                if member.expect_member_index() != index:
                    raise SmithyError(
                        "Schema member indices must be dense and zero-based."
                    )
            object.__setattr__(self, "_members_by_index", members)
        return members

    def expect_member_name(self) -> str:
        """Assert the schema is a member schema and return its member name.

        :raises ExpectationNotMetError: If member_name wasn't set.
        :returns: Returns the member name.
        """
        return self.id.expect_member()

    def expect_member_target(self) -> "Schema":
        """Assert the schema is a member schema and return its target.

        If the target is a class containing a schema, the schema is extracted and
        returned.

        :raises ExpectationNotMetError: If member_target wasn't set.
        :returns: Returns the target schema.
        """
        if self.member_target is None:
            raise ExpectationNotMetError(
                "Expected member_target to be set, but was None."
            )
        return self.member_target

    def expect_member_index(self) -> int:
        """Assert the schema is a member schema and return its member index.

        :raises ExpectationNotMetError: If member_index wasn't set.
        :returns: Returns the member index.
        """
        if self.member_index is None:
            raise ExpectationNotMetError(
                "Expected member_index to be set, but was None."
            )
        return self.member_index

    @overload
    def get_trait(self, t: type[_TraitT]) -> _TraitT | None: ...

    @overload
    def get_trait(self, t: ShapeID) -> "Trait | DynamicTrait | None": ...

    def get_trait(self, t: "type[Trait] | ShapeID") -> "Trait | DynamicTrait | None":
        """Get a trait based on its ShapeID or class.

        :returns: A Trait if the trait class is known, a DynamicTrait if it isn't, or
            None if the trait is not present on the Schema.
        """
        if isinstance(t, ShapeID):
            return self.traits.get(t)

        result = self.traits.get(t.id)

        # If the trait wasn't known when the schema was created, but is known now, go
        # ahead and convert it.
        if isinstance(result, DynamicTrait):
            result = t(result)
            self.traits[t.id] = result

        return result

    @overload
    def expect_trait(self, t: type[_TraitT]) -> _TraitT: ...

    @overload
    def expect_trait(self, t: ShapeID) -> "Trait | DynamicTrait": ...

    def expect_trait(self, t: "type[Trait] | ShapeID") -> "Trait | DynamicTrait":
        """Get a trait based on its ShapeID or class.

        :returns: A Trait if the trait class is known, a DynamicTrait if it isn't.
        """
        id = t if isinstance(t, ShapeID) else t.id
        return self.traits[id]

    def get_extension(self, extension: "SchemaExtension[_T]") -> _T:
        """Get or lazily build metadata associated with this schema.

        Extension descriptors are intended to be shared across all codec and protocol
        instances. Values are cached per schema after construction. Concurrent cache
        misses may construct the same value more than once, but subsequent calls return
        the published cached value.

        :param extension: The shared extension descriptor.
        :returns: The cached extension value for this schema.
        """
        try:
            value = self._extensions[extension.id]
        except IndexError:
            return self._compute_extension(extension)

        if value is _SCHEMA_EXTENSION_NOT_COMPUTED:
            return self._compute_extension(extension)
        return value

    @classmethod
    def collection(
        cls,
        *,
        id: ShapeID,
        shape_type: ShapeType = ShapeType.STRUCTURE,
        traits: list["Trait | DynamicTrait"] | None = None,
        members: Mapping[str, "MemberSchema | None"] | None = None,
    ) -> Self:
        """Create a schema for a collection shape.

        :param id: The ID of the shape.
        :param shape_type: The type of the shape. Defaults to STRUCTURE.
        :param traits: Traits applied to the shape, which describe additional metadata.
        :param members: Members of the shape. These correspond to list contents, dataclass
            properties, map keys/values, and union variants. In contrast to the main
            constructor, this is a dict of member names to a simplified dict containing
            only ``traits`` and a ``target``. Member schemas will be generated from this.

            If the value is None, it MUST be populated later. This is to allow a preservation
            of modeled order without having to explicitly provide it and therefore generate
            a ton of boilerplate.
        """
        struct_members: dict[str, Schema] = {}
        if members:
            for i, (k, member) in enumerate(members.items()):
                if member is None:
                    struct_members[k] = None  # type: ignore
                    continue

                struct_members[k] = cls.member(
                    id=id.with_member(k),
                    target=member["target"],
                    index=i,
                    member_traits=member.get("traits"),
                )

        result = cls(
            id=id,
            shape_type=shape_type,
            traits=traits,
            members=struct_members,
        )
        return result

    @classmethod
    def member(
        cls,
        id: ShapeID,
        target: "Schema",
        index: int,
        member_traits: list["Trait | DynamicTrait"] | None = None,
    ) -> "Schema":
        """Create a schema for a member shape.

        Member schemas are largely copies of the schemas they target to make it easier
        to use them. They contain all the members of the target and all of the traits of
        the target. Any traits provided to this method, will override traits of the same
        type on the member schema.

        :param id: The member's id.
        :param target: The schema the member is targeting.
        :param index: The member's index.
        """
        id.expect_member()
        if target.member_target is not None:
            raise ExpectationNotMetError("Member targets must not be members.")
        resolved_traits = target.traits.copy()
        if member_traits:
            resolved_traits.update({t.id: t for t in member_traits})
        return replace(
            target,
            id=id,
            traits=resolved_traits,
            member_target=target,
            member_index=index,
        )

    def _compute_extension(self, extension: "SchemaExtension[_T]") -> _T:
        """Grow an extension array or populate an uncomputed extension slot."""
        extensions = self._extensions
        extension_id = extension.id
        if isinstance(extensions, tuple):
            extensions = [_SCHEMA_EXTENSION_NOT_COMPUTED] * (extension_id + 1)
            object.__setattr__(self, "_extensions", extensions)
        elif extension_id >= len(extensions):
            extensions.extend(
                [_SCHEMA_EXTENSION_NOT_COMPUTED] * (extension_id + 1 - len(extensions))
            )

        value = extension.provider(self)
        extensions[extension_id] = value
        return value


_SCHEMA_EXTENSION_IDS = count()
_SCHEMA_EXTENSION_NOT_COMPUTED = object()
_EMPTY_SCHEMA_EXTENSIONS: tuple[Any, ...] = ()


@dataclass(frozen=True, slots=True, eq=False)
class SchemaExtension(Generic[_T]):
    """An integer-indexed provider of lazily cached schema metadata."""

    provider: Callable[[Schema], _T]
    """Build the extension value for a schema."""

    id: int = field(init=False)
    """Unique integer used for direct extension-slot lookup."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", next(_SCHEMA_EXTENSION_IDS))


class MemberSchema(TypedDict):
    """A simplified schema for members.

    This is only used for :ref:`Schema.collection`.

    :param target: The target of the member.
    :param traits: An optional list of traits for the member.
    """

    target: Required[Schema]
    traits: NotRequired[list["Trait | DynamicTrait"]]


@dataclass(kw_only=True, frozen=True)
class APIOperation(Generic[_I, _O]):
    """A modeled Smithy operation.

    Input, output, and error types are resolved lazily from ``static_schema`` via
    ``model_registry`` on first access, so importing a client's operation table
    builds no model classes until an operation is actually used. Static typing is
    carried by the generated ``.pyi`` (operation constants are declared with concrete
    ``APIOperation[Input, Output]`` type arguments).
    """

    static_schema: "StaticOperationSchema" = field(repr=False)
    """The operation's compact schema tuple.

    An operation tuple carries its input, output, and error schema references in its
    trailing slots, so this single symbol is the whole operation. The schema
    properties hydrate from it and cache in place on first access.
    """

    model_registry: "Any" = field(default=None, repr=False)
    """The client's ModelRegistry, used to build input/output/error types on demand.

    Hand-built operations supply a registry whose ``build(name)`` returns the
    types for the shape names carried in ``static_schema``.
    """

    error_ids: Sequence[ShapeID] = ()
    """Shape ids of the operation's modeled errors, resolved to types on demand."""

    effective_auth_schemes: Sequence[ShapeID] = ()
    """A list of effective auth schemes for the operation."""

    type_names: Mapping[ShapeID, str] = field(
        default_factory=dict[ShapeID, str], repr=False
    )
    """Model names for input, output, and error shapes, keyed by shape ID.

    Types are built by their shape ID name when absent. Generators supply names
    for declarations they renamed, such as through a service ``rename``.
    """

    @cached_property
    def input(self) -> type[_I]:
        """The input type of the operation (built on first access)."""
        return self._build(self.input_schema.id)

    @cached_property
    def output(self) -> type[_O]:
        """The output type of the operation (built on first access)."""
        return self._build(self.output_schema.id)

    @cached_property
    def error_registry(self) -> "TypeRegistry":
        """A TypeRegistry of modeled error types, built on first access.

        Only touched on an error path, so success calls never build error classes.
        """
        from .documents import TypeRegistry

        return TypeRegistry(
            {error_id: self._build(error_id) for error_id in self.error_ids}
        )

    @cached_property
    def schema(self) -> Schema:
        """The schema of the operation."""
        from ._schema_compact import hydrate

        return hydrate(self.static_schema)

    @cached_property
    def input_schema(self) -> Schema:
        """The schema of the operation's input shape."""
        from ._schema_compact import operation_input_schema

        return operation_input_schema(self.static_schema)

    @cached_property
    def output_schema(self) -> Schema:
        """The schema of the operation's output shape."""
        from ._schema_compact import operation_output_schema

        return operation_output_schema(self.static_schema)

    @cached_property
    def error_schemas(self) -> Sequence[Schema]:
        """The operation's modeled error schemas."""
        from ._schema_compact import operation_error_schemas

        return operation_error_schemas(self.static_schema)

    @cached_property
    def idempotency_token_member(self) -> Schema | None:
        """The input schema member that serves as the idempotency token."""
        for member in self.input_schema.members.values():
            if member.get_trait(IdempotencyTokenTrait) is not None:
                return member
        return None

    @cached_property
    def input_stream_member(self) -> Schema | None:
        """The input schema member that contains an event stream or data stream."""
        for member in self.input_schema.members.values():
            if member.get_trait(StreamingTrait) is not None:
                return member
        return None

    @cached_property
    def output_stream_member(self) -> Schema | None:
        """The output schema member that contains an event stream or data stream."""
        for member in self.output_schema.members.values():
            if member.get_trait(StreamingTrait) is not None:
                return member
        return None

    @cached_property
    def long_polling(self) -> bool:
        """Whether the service may hold the request open until information is
        available."""
        return self.schema.get_trait(LongPollTrait) is not None

    def _build(self, shape_id: ShapeID) -> Any:
        return self.model_registry.build(self.type_names.get(shape_id, shape_id.name))

    @cached_property
    def _idempotency_token_field(self) -> str | None:
        """Python attribute name of the idempotency token member, or None.

        Cached because the client reads it on every call.
        """
        token = self.idempotency_token_member
        if token is None:
            return None

        # Imported here so that importing schemas doesn't load the naming module.
        from ._model_naming import escape_input_member_names, member_field_name

        # Same derivation the generated input dataclass used for its field names.
        # Operation inputs are never errors, enums or outputs.
        input_schema = self.input_schema
        members = tuple(input_schema.members.values())
        names = tuple(
            member_field_name(
                member.expect_member_name(),
                is_error=False,
                carries_response_metadata=False,
                is_enum=False,
            )
            for member in members
        )
        # A member named like one of the client method's own parameters is escaped
        # past its siblings, so the token's name depends on every member's.
        # CAUTION: ModelRegistry._compute_field_names escapes on the same condition.
        if input_schema.get_trait(ShapeID("smithy.api#input")) is not None:
            names = escape_input_member_names(names)
        return next(
            name for member, name in zip(members, names, strict=True) if member is token
        )

    @cached_property
    def _host_prefix(self) -> tuple[str, tuple[tuple[str, str], ...]] | None:
        """The endpoint trait's host prefix, and the label and Python attribute name
        of each input member it reads, or None.

        Cached because the client reads it on every call.
        """
        trait = self.schema.get_trait(EndpointTrait)
        if trait is None:
            return None

        from string import Formatter

        from ._model_naming import escape_input_member_names, member_field_name

        # Same derivation the generated input dataclass used for its field names.
        # Operation inputs are never errors, enums or outputs.
        input_schema = self.input_schema
        member_names = tuple(input_schema.members)
        names = tuple(
            member_field_name(
                name,
                is_error=False,
                carries_response_metadata=False,
                is_enum=False,
            )
            for name in member_names
        )
        # A member named like one of the client method's own parameters is escaped
        # past its siblings, so a label's name depends on every member's.
        # CAUTION: ModelRegistry._compute_field_names escapes on the same condition.
        if input_schema.get_trait(ShapeID("smithy.api#input")) is not None:
            names = escape_input_member_names(names)
        field_names = dict(zip(member_names, names, strict=True))

        # Labels are member names, which are valid format fields. A label that names
        # no member keeps its plain derivation, so expansion reports it as invalid.
        labels = tuple(
            (
                label,
                field_names.get(label)
                or member_field_name(
                    label,
                    is_error=False,
                    carries_response_metadata=False,
                    is_enum=False,
                ),
            )
            for _, label, _, _ in Formatter().parse(trait.host_prefix)
            if label
        )
        return trait.host_prefix, labels
