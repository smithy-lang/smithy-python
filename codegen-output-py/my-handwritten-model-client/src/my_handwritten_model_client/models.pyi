from dataclasses import dataclass
from enum import StrEnum
from typing import Required, Self, TypedDict

from smithy_core.deserializers import ShapeDeserializer
from smithy_core.exceptions import ModeledError
from smithy_core.response import ErrorResponseMetadata, ResponseMetadata
from smithy_core.schemas import APIOperation
from smithy_core.serializers import ShapeSerializer
from smithy_core.types import UnknownEnumMixin

__all__ = [
    "GET_ITEM",
    "LIST_ITEMS",
    "GetItemInput",
    "GetItemOutput",
    "ItemNotFound",
    "ItemStatus",
    "ListItemsInput",
    "ListItemsOutput",
    "ServiceError",
]

class _SerdeShape:
    def serialize(self, serializer: ShapeSerializer) -> None: ...
    def serialize_members(self, serializer: ShapeSerializer) -> None: ...
    @classmethod
    def deserialize(cls, deserializer: ShapeDeserializer) -> Self: ...

class ServiceError(ModeledError):
    """
    Base error for all errors in the service.

    Some exceptions do not extend from this class, including synthetic,
    implicit, and shared exception types.
    """

@dataclass(kw_only=True)
class GetItemInput(_SerdeShape):
    "Dataclass for GetItemInput structure."

    id: str | None = ...

class GetItemInputDict(TypedDict, total=False):
    "Dictionary form of `GetItemInput`."

    id: Required[str]

@dataclass(kw_only=True)
class GetItemOutput(_SerdeShape):
    "Dataclass for GetItemOutput structure."

    id: str | None = ...
    status: str | None = ...
    reason: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class ItemNotFound(ServiceError, _SerdeShape):
    "Dataclass for ItemNotFound structure."

    response_metadata: ErrorResponseMetadata = ...
    """
    Metadata about the response that produced this error.

    Use this to read the error code or to recover the request identifiers a
    service's support team needs in order to investigate a call. Members of
    the metadata are individually optional.
    """

class ItemStatus(UnknownEnumMixin, StrEnum):
    PENDING = "PENDING"
    READY = "READY"
    FAILED = "FAILED"

@dataclass(kw_only=True)
class ListItemsInput(_SerdeShape):
    "Dataclass for ListItemsInput structure."

    next_token: str | None = ...
    page_size: int | None = ...

class ListItemsInputDict(TypedDict, total=False):
    "Dictionary form of `ListItemsInput`."

    next_token: str | None
    page_size: int | None

@dataclass(kw_only=True)
class ListItemsOutput(_SerdeShape):
    "Dataclass for ListItemsOutput structure."

    items: list[str] | None = ...
    next_token: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

GET_ITEM: APIOperation[GetItemInput, GetItemOutput]
LIST_ITEMS: APIOperation[ListItemsInput, ListItemsOutput]
