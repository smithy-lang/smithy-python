#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
# pyright: reportPrivateUsage=false
from contextlib import nullcontext
from enum import IntEnum, StrEnum
from types import ModuleType
from typing import Any, Protocol, cast

import pytest
from smithy_core import _schema_compact
from smithy_core._dynamic_models import ModelRegistry
from smithy_core._schema_compact import StaticSchema
from smithy_core.deserializers import ShapeDeserializer
from smithy_core.exceptions import ModeledError, SerializationError
from smithy_core.schemas import Schema
from smithy_core.serializers import ShapeSerializer, SpecificShapeSerializer
from smithy_core.shapes import ShapeType
from smithy_core.types import UnknownEnumMixin

NS = "ns.example"


class _UnknownVariant(Protocol):
    def serialize(self, serializer: ShapeSerializer) -> None: ...

    def serialize_members(self, serializer: ShapeSerializer) -> None: ...


class _UnknownVariantClass(Protocol):
    def __call__(self, *, tag: str) -> _UnknownVariant: ...

    def deserialize(self, deserializer: ShapeDeserializer) -> _UnknownVariant: ...


class _ModeledErrorClass(Protocol):
    def __call__(self) -> ModeledError: ...

    def deserialize(self, deserializer: ShapeDeserializer) -> ModeledError: ...


class _Request(Protocol):
    name: str

    def serialize_members(self, serializer: ShapeSerializer) -> None: ...


class _RequestClass(Protocol):
    def __call__(self, *, name: str) -> _Request: ...

    def deserialize(self, deserializer: ShapeDeserializer) -> _Request: ...


def _struct(name: str, members: tuple[tuple[str, object], ...]) -> StaticSchema:
    return (
        ShapeType.STRUCTURE.value,
        NS,
        name,
        0,
        tuple(m[0] for m in members),
        tuple((m[1], 0) for m in members),
    )


_ERROR_TRAIT = "smithy.api#error"
_RETRYABLE_TRAIT = "smithy.api#retryable"


def _error_struct(
    name: str,
    members: tuple[tuple[str, object], ...],
    *,
    fault: str = "client",
    traits: dict[str, object] | None = None,
) -> StaticSchema:
    return (
        ShapeType.STRUCTURE.value,
        NS,
        name,
        {_ERROR_TRAIT: fault, **(traits or {})},
        tuple(m[0] for m in members),
        tuple((m[1], 0) for m in members),
    )


def _union(name: str, members: tuple[tuple[str, object], ...]) -> StaticSchema:
    return (
        ShapeType.UNION.value,
        NS,
        name,
        0,
        tuple(m[0] for m in members),
        tuple((m[1], 0) for m in members),
    )


def _event_stream(name: str, members: tuple[tuple[str, object], ...]) -> StaticSchema:
    return (
        ShapeType.UNION.value,
        NS,
        name,
        {"smithy.api#streaming": {}},
        tuple(m[0] for m in members),
        tuple((m[1], 0) for m in members),
    )


_ENUM_VALUE = "smithy.api#enumValue"


def _enum(
    name: str,
    members: tuple[tuple[str, object | None], ...],
    *,
    int_enum: bool = False,
) -> StaticSchema:
    # Enum members target UNIT (-1); a present enumValue is a valued member-trait dict.
    type_int = (ShapeType.INT_ENUM if int_enum else ShapeType.ENUM).value
    return (
        type_int,
        NS,
        name,
        0,
        tuple(m[0] for m in members),
        tuple((-1, {_ENUM_VALUE: m[1]} if m[1] is not None else 0) for m in members),
    )


def _module(**consts: StaticSchema) -> ModuleType:
    mod = ModuleType("ns.example._private.schemas")
    for const, tup in consts.items():
        setattr(mod, const, tup)
    return mod


def _fields(cls: type) -> list[str]:
    fields: dict[str, object] = getattr(cls, "__dataclass_fields__")
    return list(fields)


def _tracking_module(**consts: StaticSchema) -> tuple[ModuleType, list[str]]:
    """A schemas module that records every attribute read, to detect hydration."""
    touched: list[str] = []

    class _Tracking(ModuleType):
        def __getattribute__(self, name: str) -> object:
            if name.replace("_", "").isupper() and name[:1].isalpha():
                touched.append(name)
            return super().__getattribute__(name)

    mod = _Tracking("ns.example._private.schemas")
    for const, tup in consts.items():
        setattr(mod, const, tup)
    return mod, touched


def test_supplied_index_resolves_without_scanning_module() -> None:
    # Two structs, but the index names only one. With a supplied index the registry
    # must resolve it without reading the other schema constant at all.
    mod, touched = _tracking_module(
        FOO=_struct("Foo", (("a", ShapeType.STRING.value),)),
        BAR=_struct("Bar", (("b", ShapeType.STRING.value),)),
    )
    registry = ModelRegistry(mod, index={"Foo": "FOO"}, shape_names={"Foo", "Bar"})
    foo = registry.build("Foo")
    assert foo.__name__ == "Foo"
    assert touched == ["FOO"]  # BAR never read


def test_supplied_index_matches_scanning_fallback() -> None:
    consts = {
        "FOO": _struct("Foo", (("a", ShapeType.STRING.value),)),
        "BAR": _struct("Bar", (("b", ShapeType.INTEGER.value),)),
    }
    scanned = ModelRegistry(_module(**consts)).build("Foo")
    supplied = ModelRegistry(
        _module(**consts),
        index={"Foo": "FOO", "Bar": "BAR"},
        shape_names={"Foo", "Bar"},
    ).build("Foo")
    assert _fields(scanned) == _fields(supplied)


def test_event_stream_member_is_not_a_model_field_or_serde_member() -> None:
    _schema_compact._cache.clear()
    events = _event_stream("Events", (("message", ShapeType.STRING.value),))
    request = _struct(
        "Request",
        (
            ("name", ShapeType.STRING.value),
            ("events", lambda: events),
        ),
    )
    registry = ModelRegistry(
        _module(EVENTS=events, REQUEST=request),
        index={
            "Events": "EVENTS",
            "EventsMessage": "EVENTS",
            "EventsUnknown": "EVENTS",
            "Request": "REQUEST",
        },
        shape_names={"Events", "Request"},
    )
    request_type = registry.build("Request")
    request_cls = cast(_RequestClass, request_type)
    assert _fields(request_type) == ["name"]
    assert registry.build("EventsMessage").__name__ == "EventsMessage"

    class _Serializer:
        def __init__(self) -> None:
            self.values: list[object] = []

        def write_string(self, schema: Schema, value: object) -> None:
            self.values.append(value)

    value = request_cls(name="test")
    serializer = _Serializer()
    value.serialize_members(cast(ShapeSerializer, serializer))
    assert serializer.values == ["test"]

    class _Deserializer:
        def read_struct(self, schema: Schema, consumer: Any) -> None:
            for member in schema.members_by_index:
                consumer(member, self)

        def read_string(self, schema: Schema) -> str:
            if schema.id.name == "events":
                pytest.fail("event stream member should not be deserialized")
            return "test"

    decoded = request_cls.deserialize(cast(ShapeDeserializer, _Deserializer()))
    assert decoded.name == "test"
    assert not hasattr(decoded, "events")


def test_supplied_index_preserves_distinct_same_named_structures() -> None:
    first = (
        ShapeType.STRUCTURE.value,
        "a.example",
        "Thing",
        0,
        ("first",),
        ((ShapeType.STRING.value, 0),),
    )
    second = (
        ShapeType.STRUCTURE.value,
        "b.example",
        "Thing",
        0,
        ("second",),
        ((ShapeType.STRING.value, 0),),
    )
    registry = ModelRegistry(
        _module(FIRST=first, SECOND=second),
        index={"FirstThing": "FIRST", "SecondThing": "SECOND"},
    )

    first_cls = registry.build("FirstThing")
    second_cls = registry.build("SecondThing")
    assert first_cls is not second_cls
    assert first_cls.__name__ == "FirstThing"
    assert second_cls.__name__ == "SecondThing"
    assert _fields(first_cls) == ["first"]
    assert _fields(second_cls) == ["second"]


def test_registry_copies_supplied_name_maps() -> None:
    renames = {"Alias": "FOO"}
    index = {"Alias": "FOO"}
    registry = ModelRegistry(
        _module(FOO=_struct("Foo", ())),
        renames=renames,
        index=index,
    )
    renames.clear()
    index.clear()

    assert registry.build("Alias").__name__ == "Alias"


def test_alias_and_canonical_struct_lookups_share_class_identity() -> None:
    registry = ModelRegistry(
        _module(FOO=_struct("Foo", ())),
        renames={"Alias": "FOO"},
    )

    alias = registry.build("Alias")
    assert registry.build("Foo") is alias
    assert registry.build("Alias") is alias


def test_alias_and_canonical_union_lookups_share_class_identity() -> None:
    registry = ModelRegistry(
        _module(FOO=_union("Foo", (("value", ShapeType.STRING.value),))),
        renames={"Alias": "FOO"},
    )

    alias = registry.build("Alias")
    variant = registry.build("AliasValue")
    unknown = registry.build("AliasUnknown")
    assert registry.build("Foo") is alias
    assert registry.build("Alias") is alias
    assert registry.build("AliasValue") is variant
    assert registry.build("FooValue") is variant
    assert registry.build("FooUnknown") is unknown

    class _De:
        def read_struct(self, schema: Schema, consumer: Any) -> None:
            consumer(schema.members_by_index[0], self)

        def read_string(self, schema: Schema) -> str:
            return "value"

    alias_deserializer = registry.build("_AliasDeserializer")()
    original_deserializer = registry.build("_FooDeserializer")()
    alias_value = alias_deserializer.deserialize(cast(ShapeDeserializer, _De()))
    original_value = original_deserializer.deserialize(cast(ShapeDeserializer, _De()))
    assert type(alias_value) is variant
    assert type(original_value) is variant
    assert alias_value.value == original_value.value == "value"


def test_renamed_union_does_not_replace_same_named_shape() -> None:
    renamed = (
        ShapeType.UNION.value,
        "a.example",
        "Thing",
        0,
        ("value",),
        ((ShapeType.STRING.value, 0),),
    )
    other = (
        ShapeType.STRUCTURE.value,
        "b.example",
        "Thing",
        0,
        ("other",),
        ((ShapeType.STRING.value, 0),),
    )
    registry = ModelRegistry(
        _module(A_OTHER=other, Z_RENAMED=renamed),
        renames={"FirstThing": "Z_RENAMED"},
    )

    first = registry.build("FirstThing")
    thing = registry.build("Thing")
    assert first is not thing
    assert _fields(thing) == ["other"]


def test_supplied_union_names_override_original_shape_names() -> None:
    union = (
        ShapeType.UNION.value,
        "a.example",
        "Foo",
        0,
        ("item",),
        ((ShapeType.STRING.value, 0),),
    )
    item = (
        ShapeType.STRUCTURE.value,
        "b.example",
        "OldItem",
        0,
        ("item",),
        ((ShapeType.STRING.value, 0),),
    )
    unknown = (
        ShapeType.STRUCTURE.value,
        "b.example",
        "OldUnknown",
        0,
        ("unknown",),
        ((ShapeType.STRING.value, 0),),
    )
    registry = ModelRegistry(
        _module(FOO=union, ITEM=item, UNKNOWN=unknown),
        renames={
            "Choice": "FOO",
            "ChoiceItem": "ITEM",
            "ChoiceUnknown": "UNKNOWN",
        },
        index={
            "Foo": "FOO",
            "Choice_Item": "FOO",
            "Choice_Unknown": "FOO",
            "OldItem": "ITEM",
            "OldUnknown": "UNKNOWN",
        },
        shape_names={"Foo", "OldItem", "OldUnknown"},
    )

    item_cls = registry.build("ChoiceItem")
    unknown_cls = registry.build("ChoiceUnknown")
    registry.build("Choice")
    assert registry.build("Choice_Item") is not item_cls
    assert registry.build("Choice_Unknown") is not unknown_cls
    assert registry.build("ChoiceItem") is item_cls
    assert registry.build("ChoiceUnknown") is unknown_cls


def test_renamed_union_aliases_do_not_replace_renamed_models() -> None:
    registry = ModelRegistry(
        _module(
            FOO=_union("Foo", (("value", ShapeType.STRING.value),)),
            VALUE=_struct("ValueModel", (("value", ShapeType.STRING.value),)),
            UNKNOWN=_struct("UnknownModel", (("value", ShapeType.STRING.value),)),
        ),
        renames={
            "Alias": "FOO",
            "FooValue": "VALUE",
            "FooUnknown": "UNKNOWN",
        },
    )

    registry.build("Alias")
    assert _fields(registry.build("FooValue")) == ["value"]
    assert _fields(registry.build("FooUnknown")) == ["value"]
    assert registry.build("FooValue") is not registry.build("AliasValue")
    assert registry.build("FooUnknown") is not registry.build("AliasUnknown")


def test_renamed_union_original_alias_does_not_replace_renamed_model() -> None:
    registry = ModelRegistry(
        _module(
            FOO=_union("Foo", (("value", ShapeType.STRING.value),)),
            MODEL=_struct("Model", (("value", ShapeType.STRING.value),)),
        ),
        renames={"Alias": "FOO", "Foo": "MODEL"},
    )

    registry.build("Alias")
    assert _fields(registry.build("Foo")) == ["value"]
    assert registry.build("Foo") is not registry.build("Alias")


def test_target_names_resolve_renames_by_full_shape_id() -> None:
    _schema_compact._cache.clear()
    first = (
        ShapeType.STRUCTURE.value,
        "a.example",
        "Thing",
        0,
    )
    second = (
        ShapeType.STRUCTURE.value,
        "b.example",
        "Thing",
        0,
    )
    container = _struct("Container", (("value", lambda: second),))
    registry = ModelRegistry(
        _module(FIRST=first, SECOND=second, CONTAINER=container),
        renames={"FirstThing": "FIRST", "SecondThing": "SECOND"},
        index={
            "FirstThing": "FIRST",
            "SecondThing": "SECOND",
            "Container": "CONTAINER",
        },
        target_names={
            "a.example#Thing": "FirstThing",
            "b.example#Thing": "SecondThing",
            f"{NS}#Container": "Container",
        },
        shape_names={"FirstThing", "SecondThing", "Container"},
    )
    schema = _schema_compact.hydrate(container)
    member = schema.members_by_index[0]
    _, reader = member.get_extension(registry._codec)

    class _De:
        def read_struct(self, schema: object, consumer: object) -> None:
            pass

    result = reader(cast(ShapeDeserializer, _De()), member)
    assert type(result).__name__ == "SecondThing"


def test_supplied_index_disambiguated_union_variant() -> None:
    # Union FooWarning.message collides with struct FooWarningMessage; codegen emits
    # the "_"-disambiguated variant name in the index. The real struct must still
    # build with its modeled field, not the union variant's "value".
    _schema_compact._cache.clear()
    union = _union("FooWarning", (("message", ShapeType.STRING.value),))
    struct = _struct("FooWarningMessage", (("text", ShapeType.STRING.value),))
    mod = _module(FOOWARNING=union, FOOWARNINGMESSAGE=struct)
    registry = ModelRegistry(
        mod,
        index={
            "FooWarning": "FOOWARNING",
            "FooWarning_Message": "FOOWARNING",
            "FooWarningUnknown": "FOOWARNING",
            "FooWarningMessage": "FOOWARNINGMESSAGE",
        },
        shape_names={"FooWarning", "FooWarningMessage"},
    )
    struct_cls = registry.build("FooWarningMessage")
    assert _fields(struct_cls) == ["text"]
    variant_cls = registry.build("FooWarning_Message")
    assert _fields(variant_cls) == ["value"]


def test_str_enum_uses_wire_value_not_member_name() -> None:
    # The member name (EN_US) differs from the wire value (en-US); the built enum must
    # carry the wire value so serialization sends en-US, not EN_US.
    _schema_compact._cache.clear()
    mod = _module(
        LANG=_enum("Lang", (("EN_US", "en-US"), ("MULTI", "multi"))),
    )
    registry = ModelRegistry(mod, index={"Lang": "LANG"}, shape_names={"Lang"})
    cls = cast("type[StrEnum]", registry.build("Lang"))
    assert cls["EN_US"].value == "en-US"
    assert cls["EN_US"] == "en-US"
    assert list(cls.__members__) == ["EN_US", "MULTI"]
    unknown = cast(UnknownEnumMixin, cls("xx-YY"))
    assert unknown.is_unknown  # UnknownEnumMixin: unknown value, no raise


def test_int_enum_builds_with_values() -> None:
    _schema_compact._cache.clear()
    mod = _module(CODE=_enum("Code", (("A", 1), ("B", 2)), int_enum=True))
    registry = ModelRegistry(mod, index={"Code": "CODE"}, shape_names={"Code"})
    cls = cast("type[IntEnum]", registry.build("Code"))
    assert cls["A"].value == 1
    assert int(cls["A"]) == 1


def test_enum_defaults_value_to_member_name_when_trait_absent() -> None:
    _schema_compact._cache.clear()
    mod = _module(STATUS=_enum("Status", (("ACTIVE", None), ("DELETED", None))))
    registry = ModelRegistry(mod, index={"Status": "STATUS"}, shape_names={"Status"})
    cls = cast("type[StrEnum]", registry.build("Status"))
    assert cls["ACTIVE"].value == "ACTIVE"


def test_modeled_error_extends_injected_service_error() -> None:
    import sys

    _schema_compact._cache.clear()

    class ServiceError(ModeledError):
        pass

    models = ModuleType("ns.example.models")
    models.ServiceError = ServiceError  # type: ignore[attr-defined]
    sys.modules["ns.example.models"] = models
    try:
        mod = _module(BOOM=_error_struct("Boom", (("reason", ShapeType.STRING.value),)))
        registry = ModelRegistry(
            mod,
            index={"Boom": "BOOM"},
            shape_names={"Boom"},
            service_error="ServiceError",
        )
        cls = registry.build("Boom")
        assert issubclass(cls, ServiceError)
        assert issubclass(cls, ModeledError)
    finally:
        del sys.modules["ns.example.models"]


def test_modeled_error_falls_back_to_modeled_error_without_service_error() -> None:
    _schema_compact._cache.clear()
    mod = _module(BOOM=_error_struct("Boom", (("reason", ShapeType.STRING.value),)))
    registry = ModelRegistry(mod, index={"Boom": "BOOM"}, shape_names={"Boom"})
    cls = registry.build("Boom")
    assert issubclass(cls, ModeledError)
    assert cls.__mro__[1] is ModeledError


def test_modeled_error_uses_modeled_fault() -> None:
    _schema_compact._cache.clear()
    mod = _module(BOOM=_error_struct("Boom", (), fault="server"))
    registry = ModelRegistry(mod, index={"Boom": "BOOM"}, shape_names={"Boom"})
    cls = cast(_ModeledErrorClass, registry.build("Boom"))

    class _De:
        def read_struct(self, schema: Schema, consumer: Any) -> None:
            pass

    assert cls().fault == "server"
    assert cls.deserialize(cast(ShapeDeserializer, _De())).fault == "server"


@pytest.mark.parametrize(
    "traits, is_retry_safe, is_throttling_error",
    [
        ({}, None, False),
        ({_RETRYABLE_TRAIT: None}, True, False),
        ({_RETRYABLE_TRAIT: {"throttling": True}}, True, True),
        ({_RETRYABLE_TRAIT: {"throttling": False}}, True, False),
    ],
)
def test_modeled_error_uses_modeled_retry_info(
    traits: dict[str, object], is_retry_safe: bool | None, is_throttling_error: bool
) -> None:
    _schema_compact._cache.clear()
    mod = _module(BOOM=_error_struct("Boom", (), traits=traits))
    registry = ModelRegistry(mod, index={"Boom": "BOOM"}, shape_names={"Boom"})
    cls = cast(_ModeledErrorClass, registry.build("Boom"))

    class _De:
        def read_struct(self, schema: Schema, consumer: Any) -> None:
            pass

    for error in (cls(), cls.deserialize(cast(ShapeDeserializer, _De()))):
        assert error.is_retry_safe is is_retry_safe
        assert error.is_throttling_error is is_throttling_error


def test_enum_member_deserialize_coerces_to_enum_class() -> None:
    # A member whose target is an enum must deserialize to the enum class, not the
    # raw wire string (the eager generator wrapped it as EnumClass(read_string(...))).
    _schema_compact._cache.clear()
    lang = _enum("Lang", (("EN_US", "en-US"), ("MULTI", "multi")))
    req = (
        ShapeType.STRUCTURE.value,
        NS,
        "Req",
        0,
        ("lang",),
        ((lambda: lang, 0),),
    )
    mod = _module(LANG=lang, REQ=req)
    registry = ModelRegistry(
        mod,
        index={"Lang": "LANG", "Req": "REQ"},
        shape_names={"Lang", "Req"},
    )
    req_schema = _schema_compact.hydrate(req)
    member = req_schema.members_by_index[0]
    _, reader = member.get_extension(registry._codec)

    class _De:
        def read_string(self, schema: object) -> str:
            return "en-US"

    result = reader(cast(ShapeDeserializer, _De()), member)
    lang = cast("type[StrEnum]", registry.build("Lang"))
    assert result is lang["EN_US"]


_REQUIRED = {"smithy.api#required": None}
_CLIENT_OPTIONAL = {"smithy.api#required": None, "smithy.api#clientOptional": None}


def _nullability_struct() -> StaticSchema:
    return (
        ShapeType.STRUCTURE.value,
        NS,
        "Account",
        0,
        ("uid", "name"),
        (
            (ShapeType.STRING.value, _CLIENT_OPTIONAL),
            (ShapeType.STRING.value, _REQUIRED),
        ),
    )


def test_required_client_optional_member_is_optional() -> None:
    # A client treats a @required @clientOptional member as nullable, so it may be
    # left unset; a @required member alone stays mandatory.
    cls = ModelRegistry(_module(ACCOUNT=_nullability_struct())).build("Account")

    instance = cls(name="n")

    assert instance.uid is None
    with pytest.raises(TypeError, match="name"):
        cls(uid="u")


def test_error_correction_skips_client_optional_member() -> None:
    # Client error correction fills only members a client can't treat as null.
    cls = ModelRegistry(_module(ACCOUNT=_nullability_struct())).build("Account")

    corrected: Any = getattr(cls, "_smithy_default")()

    assert corrected.uid is None
    assert corrected.name == ""


def test_union_classes_report_models_module() -> None:
    # The union parent, each variant, and the Unknown class must carry the client
    # models module, not smithy_core._dynamic_models.
    _schema_compact._cache.clear()
    mod = _module(
        FOO=_union("Foo", (("a", ShapeType.STRING.value),)),
    )
    registry = ModelRegistry(mod, index={"Foo": "FOO"}, shape_names={"Foo"})
    registry.build("Foo")
    for name in ("Foo", "FooA", "FooUnknown"):
        assert registry.build(name).__module__ == "ns.example.models"


def test_unknown_union_variant_rejects_serde() -> None:
    _schema_compact._cache.clear()
    mod = _module(FOO=_union("Foo", (("a", ShapeType.STRING.value),)))
    registry = ModelRegistry(mod, index={"Foo": "FOO"}, shape_names={"Foo"})
    registry.build("Foo")
    unknown = cast(_UnknownVariantClass, registry.build("FooUnknown"))
    value = unknown(tag="future")

    with pytest.raises(SerializationError):
        value.serialize(cast(ShapeSerializer, object()))
    with pytest.raises(SerializationError):
        value.serialize_members(cast(ShapeSerializer, object()))
    with pytest.raises(NotImplementedError):
        unknown.deserialize(cast(ShapeDeserializer, object()))


def test_concurrent_build_returns_one_class() -> None:
    import threading

    _schema_compact._cache.clear()
    mod = _module(FOO=_struct("Foo", (("a", ShapeType.STRING.value),)))
    registry = ModelRegistry(mod, index={"Foo": "FOO"}, shape_names={"Foo"})
    start = threading.Barrier(8)
    results: list[type] = []
    lock = threading.Lock()

    def worker() -> None:
        start.wait()
        built = registry.build("Foo")
        with lock:
            results.append(built)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len({id(r) for r in results}) == 1


def _operation(name: str, input_ref: object, output_ref: object) -> StaticSchema:
    # Operation tuple: shape header (0-3) then input (4), output (5), errors (6).
    return (
        ShapeType.OPERATION.value,
        NS,
        name,
        0,
        input_ref,
        output_ref,
        (),
    )


def test_import_and_one_operation_does_not_build_every_shape(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Importing the operation table (constructing APIOperation objects) must build no
    # model classes and hydrate no schemas; using one operation must build only that
    # operation's input, leaving sibling operations' shapes and unrelated shapes alone.
    import smithy_core._dynamic_models as dm
    from smithy_core.schemas import APIOperation

    _schema_compact._cache.clear()
    a_in = _struct("AInput", (("a", ShapeType.STRING.value),))
    a_out = _struct("AOutput", (("a", ShapeType.STRING.value),))
    b_in = _struct("BInput", (("b", ShapeType.STRING.value),))
    b_out = _struct("BOutput", (("b", ShapeType.STRING.value),))
    unrelated = _struct("Unrelated", (("c", ShapeType.STRING.value),))
    mod = _module(
        AINPUT=a_in,
        AOUTPUT=a_out,
        BINPUT=b_in,
        BOUTPUT=b_out,
        UNRELATED=unrelated,
        OP_A=_operation("OpA", lambda: a_in, lambda: a_out),
        OP_B=_operation("OpB", lambda: b_in, lambda: b_out),
    )
    registry = ModelRegistry(
        mod,
        index={
            "AInput": "AINPUT",
            "AOutput": "AOUTPUT",
            "BInput": "BINPUT",
            "BOutput": "BOUTPUT",
            "Unrelated": "UNRELATED",
        },
        shape_names={"AInput", "AOutput", "BInput", "BOutput", "Unrelated"},
    )

    hydrations: list[object] = []
    original = _schema_compact.hydrate

    def _counting(tup: StaticSchema) -> object:
        hydrations.append(tup)
        return original(tup)

    monkeypatch.setattr(dm, "hydrate", _counting)
    # Construct the operation table the way generated models.py does.
    op_a: APIOperation[Any, Any] = APIOperation(
        static_schema=mod.OP_A, model_registry=registry
    )
    APIOperation(static_schema=mod.OP_B, model_registry=registry)
    assert registry._classes == {}  # no class built by constructing the table
    assert hydrations == []  # no schema hydrated by constructing the table

    built: type = op_a.input  # using one operation
    assert built.__name__ == "AInput"
    # Only AInput was built; sibling and unrelated shapes stayed lazy.
    assert set(registry._classes) == {"AInput"}


class _RecordingSerializer(SpecificShapeSerializer):
    """Minimal serializer that never inspects _smithy_corrected itself."""

    def __init__(self) -> None:
        self.written: list[object] = []

    def _ctx(self, *_: Any, **__: Any) -> Any:
        return nullcontext(self)

    def entry(self, key: str, value_writer: Any) -> None:
        self.written.append(key)
        value_writer(self)

    def _rec(self, schema: Schema, value: Any) -> None:
        self.written.append(value)

    begin_struct = begin_list = begin_map = _ctx
    write_byte = write_short = write_integer = write_long = write_big_integer = _rec
    write_float = write_double = write_string = _rec


_NUM_SCALARS = (
    ShapeType.BYTE,
    ShapeType.SHORT,
    ShapeType.INTEGER,
    ShapeType.LONG,
    ShapeType.BIG_INTEGER,
    ShapeType.FLOAT,
    ShapeType.DOUBLE,
)


def _enum_serde_models() -> tuple[Any, ...]:
    _schema_compact._cache.clear()
    color = _enum("Color", (("RED", "RED"), ("GREEN", "GREEN")))
    code = _enum("Code", (("ONE", 1), ("TWO", 2)), int_enum=True)
    c_list = (ShapeType.LIST.value, NS, "Colors", 0, ("member",), ((lambda: color, 0),))
    e_map = (
        ShapeType.MAP.value,
        NS,
        "EnumMap",
        0,
        ("key", "value"),
        ((lambda: color, 0), (lambda: code, 0)),
    )
    choice = _union("Choice", (("color", lambda: color), ("code", lambda: code)))
    inner = (
        ShapeType.STRUCTURE.value,
        NS,
        "Inner",
        0,
        ("color", "code"),
        ((lambda: color, _REQUIRED), (lambda: code, _REQUIRED)),
    )
    fields: list[tuple[str, object, object]] = [
        ("color", lambda: color, _REQUIRED),
        ("code", lambda: code, _REQUIRED),
        ("inner", lambda: inner, _REQUIRED),
        ("colors", lambda: c_list, 0),
        ("enumMap", lambda: e_map, 0),
        ("choice", lambda: choice, 0),
        ("v_string", ShapeType.STRING.value, 0),
        *((f"v_{st.name.lower()}", st.value, 0) for st in _NUM_SCALARS),
    ]
    record = (
        ShapeType.STRUCTURE.value,
        NS,
        "Record",
        0,
        tuple(f[0] for f in fields),
        tuple((f[1], f[2]) for f in fields),
    )
    reg = ModelRegistry(
        _module(C=color, N=code, L=c_list, M=e_map, U=choice, I=inner, R=record)
    )
    return tuple(
        reg.build(n)
        for n in ("Color", "Code", "Inner", "Record", "ChoiceColor", "ChoiceCode")
    )


def test_error_correction_and_serialization_rejection() -> None:
    color_cls, code_cls, inner_cls, record_cls, choice_color, choice_code = (
        _enum_serde_models()
    )

    class _EmptyDe:
        def read_struct(self, schema: Schema, consumer: Any) -> None:
            pass

    deserialized = record_cls.deserialize(cast(ShapeDeserializer, _EmptyDe()))
    defaulted = record_cls._smithy_default()
    for inst in (deserialized, defaulted):
        for t in (inst, inst.inner):
            assert isinstance(t.color, color_cls) and t.color.is_unknown
            assert (
                t.color._smithy_corrected and t.color != "" and t.color != color_cls.RED
            )
            assert isinstance(t.code, code_cls) and t.code.is_unknown
            assert t.code._smithy_corrected and t.code != -1 and t.code != code_cls.ONE

    bad_color, bad_code = color_cls._corrected(""), code_cls._corrected(-1)
    good_inner = inner_cls(color=color_cls.RED, code=code_cls.ONE)

    def make(**kw: Any) -> Any:
        kw.setdefault("color", color_cls.RED)
        kw.setdefault("code", code_cls.ONE)
        kw.setdefault("inner", good_inner)
        return record_cls(**kw)

    cases: list[Any] = [
        deserialized,
        defaulted,
        make(color=bad_color),
        make(code=bad_code),
        make(inner=inner_cls(color=bad_color, code=code_cls.ONE)),
        make(inner=inner_cls(color=color_cls.RED, code=bad_code)),
        make(colors=[color_cls.RED, bad_color]),
        make(enum_map={bad_color: code_cls.ONE}),
        make(enum_map={color_cls.RED: bad_code}),
        choice_color(value=bad_color),
        choice_code(value=bad_code),
        make(choice=choice_color(value=bad_color)),
        make(v_string=bad_color),
        *(make(**{f"v_{st.name.lower()}": bad_code}) for st in _NUM_SCALARS),
    ]
    for shape in cases:
        ser = _RecordingSerializer()
        with pytest.raises(
            SerializationError,
            match=r"Error-corrected enum values may not be serialized\.",
        ):
            shape.serialize(ser)
        assert not any(getattr(v, "_smithy_corrected", False) for v in ser.written)


def test_wire_unknown_and_plain_enum_values_serialize_normally() -> None:
    color_cls, code_cls, inner_cls, record_cls, choice_color, _ = _enum_serde_models()
    w_color, w_empty = color_cls("BLUE"), color_cls("")
    w_code, w_neg = code_cls(418), code_cls(-1)
    assert all(
        v.is_unknown and not v._smithy_corrected
        for v in (w_color, w_empty, w_code, w_neg)
    )

    record = record_cls(
        color=w_color,
        code=w_code,
        inner=inner_cls(color=w_empty, code=w_neg),
        colors=[color_cls.GREEN, ""],
        enum_map={w_color: -1, "": code_cls.ONE},
        choice=choice_color(value=w_color),
        v_string="",
        v_integer=-1,
        v_float=-1.0,
        v_double=-1,
    )
    ser = _RecordingSerializer()
    record.serialize(ser)
    assert ser.written[:6] == ["BLUE", 418, "", -1, "GREEN", ""]
    assert ser.written[6:] == ["BLUE", -1, "", 1, "BLUE", "", -1, -1.0, -1]

    class _FallbackText(str):
        def __getattr__(self, name: str) -> str:
            return "fallback"

    class _FallbackInt(int):
        def __getattr__(self, name: str) -> str:
            return "fallback"

    app_record = record_cls(
        color=color_cls.RED,
        code=code_cls.ONE,
        inner=inner_cls(color=color_cls.GREEN, code=code_cls.TWO),
        enum_map={_FallbackText("k"): _FallbackInt(7)},
        v_string=_FallbackText("ok"),
        v_integer=_FallbackInt(7),
        v_float=_FallbackInt(7),
    )
    app_ser = _RecordingSerializer()
    app_record.serialize(app_ser)
    assert app_ser.written == ["RED", 1, "GREEN", 2, "k", 7, "ok", 7, 7]
