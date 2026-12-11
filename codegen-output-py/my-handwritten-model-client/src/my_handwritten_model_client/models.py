from smithy_core._dynamic_models import ModelRegistry
from smithy_core.exceptions import ModeledError

from ._private import schemas


class ServiceError(ModeledError):
    """
    Base error for all errors in the service.

    Some exceptions do not extend from this class, including synthetic,
    implicit, and shared exception types.
    """


_MODEL_INDEX = {
    "GetItemInput": "GET_ITEM_INPUT",
    "GetItemOutput": "GET_ITEM_OUTPUT",
    "ItemNotFound": "ITEM_NOT_FOUND",
    "ItemStatus": "ITEM_STATUS",
    "ListItemsInput": "LIST_ITEMS_INPUT",
    "ListItemsOutput": "LIST_ITEMS_OUTPUT",
}

_RENAMES: dict[str, str] = {}

_TARGET_NAMES: dict[str, str] = {}

_OPERATIONS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "GET_ITEM": (
        ("smithy.python.tests.handwritten#ItemNotFound",),
        ("smithy.api#noAuth",),
    ),
    "LIST_ITEMS": (
        (),
        ("smithy.api#noAuth",),
    ),
}

_MODEL_NAMES = tuple(_MODEL_INDEX)
__all__ = ("ServiceError", *_MODEL_NAMES, *_OPERATIONS)  # pyright: ignore[reportUnsupportedDunderAll]


_registry = ModelRegistry(
    schemas,
    renames=_RENAMES,
    index=_MODEL_INDEX,
    target_names=_TARGET_NAMES,
    shape_names=frozenset(
        {
            "GetItemInput",
            "GetItemOutput",
            "ItemNotFound",
            "ItemStatus",
            "ListItemsInput",
            "ListItemsOutput",
        }
    ),
    service_error="ServiceError",
)
del schemas, ModelRegistry, ModeledError


def __getattr__(name: str):
    if (data := _OPERATIONS.get(name)) is not None:
        return globals().setdefault(name, _registry.build_operation(name, *data))
    value = _registry.build(name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
