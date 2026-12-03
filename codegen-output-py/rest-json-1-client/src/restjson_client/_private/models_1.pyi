from dataclasses import dataclass
from datetime import datetime
from typing import TypedDict

from smithy_core.response import ResponseMetadata

from ..models import (
    PayloadConfig,
    PayloadConfigDict,
    TestConfig,
    TestConfigDict,
    _SerdeShape,  # pyright: ignore[reportPrivateUsage]
)

@dataclass(kw_only=True)
class TestBodyStructureInput(_SerdeShape):
    "Dataclass for TestBodyStructureInput structure."

    test_id: str | None = ...
    test_config: TestConfig | None = ...

class TestBodyStructureInputDict(TypedDict, total=False):
    "Dictionary form of `TestBodyStructureInput`."

    test_id: str | None
    test_config: TestConfig | TestConfigDict | None

@dataclass(kw_only=True)
class TestBodyStructureOutput(_SerdeShape):
    "Dataclass for TestBodyStructureOutput structure."

    test_id: str | None = ...
    test_config: TestConfig | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TestGetNoInputNoPayloadInput(_SerdeShape):
    "Dataclass for TestGetNoInputNoPayloadInput structure."

class TestGetNoInputNoPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `TestGetNoInputNoPayloadInput`."

@dataclass(kw_only=True)
class TestGetNoInputNoPayloadOutput(_SerdeShape):
    "Dataclass for TestGetNoInputNoPayloadOutput structure."

    test_id: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TestGetNoPayloadInput(_SerdeShape):
    "Dataclass for TestGetNoPayloadInput structure."

    test_id: str | None = ...

class TestGetNoPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `TestGetNoPayloadInput`."

    test_id: str | None

@dataclass(kw_only=True)
class TestGetNoPayloadOutput(_SerdeShape):
    "Dataclass for TestGetNoPayloadOutput structure."

    test_id: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TestPayloadBlobInput(_SerdeShape):
    "Dataclass for TestPayloadBlobInput structure."

    content_type: str | None = ...
    data: bytes | None = ...

class TestPayloadBlobInputDict(TypedDict, total=False):
    "Dictionary form of `TestPayloadBlobInput`."

    content_type: str | None
    data: bytes | None

@dataclass(kw_only=True)
class TestPayloadBlobOutput(_SerdeShape):
    "Dataclass for TestPayloadBlobOutput structure."

    content_type: str | None = ...
    data: bytes | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TestPayloadStructureInput(_SerdeShape):
    "Dataclass for TestPayloadStructureInput structure."

    test_id: str | None = ...
    payload_config: PayloadConfig | None = ...

class TestPayloadStructureInputDict(TypedDict, total=False):
    "Dictionary form of `TestPayloadStructureInput`."

    test_id: str | None
    payload_config: PayloadConfig | PayloadConfigDict | None

@dataclass(kw_only=True)
class TestPayloadStructureOutput(_SerdeShape):
    "Dataclass for TestPayloadStructureOutput structure."

    test_id: str | None = ...
    payload_config: PayloadConfig | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TestPostNoInputNoPayloadInput(_SerdeShape):
    "Dataclass for TestPostNoInputNoPayloadInput structure."

class TestPostNoInputNoPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `TestPostNoInputNoPayloadInput`."

@dataclass(kw_only=True)
class TestPostNoInputNoPayloadOutput(_SerdeShape):
    "Dataclass for TestPostNoInputNoPayloadOutput structure."

    test_id: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TestPostNoPayloadInput(_SerdeShape):
    "Dataclass for TestPostNoPayloadInput structure."

    test_id: str | None = ...

class TestPostNoPayloadInputDict(TypedDict, total=False):
    "Dictionary form of `TestPostNoPayloadInput`."

    test_id: str | None

@dataclass(kw_only=True)
class TestPostNoPayloadOutput(_SerdeShape):
    "Dataclass for TestPostNoPayloadOutput structure."

    test_id: str | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class TimestampFormatHeadersInput(_SerdeShape):
    "Dataclass for TimestampFormatHeadersInput structure."

    member_epoch_seconds: datetime | None = ...
    member_http_date: datetime | None = ...
    member_date_time: datetime | None = ...
    default_format: datetime | None = ...
    target_epoch_seconds: datetime | None = ...
    target_http_date: datetime | None = ...
    target_date_time: datetime | None = ...

class TimestampFormatHeadersInputDict(TypedDict, total=False):
    "Dictionary form of `TimestampFormatHeadersInput`."

    member_epoch_seconds: datetime | None
    member_http_date: datetime | None
    member_date_time: datetime | None
    default_format: datetime | None
    target_epoch_seconds: datetime | None
    target_http_date: datetime | None
    target_date_time: datetime | None

@dataclass(kw_only=True)
class TimestampFormatHeadersOutput(_SerdeShape):
    "Dataclass for TimestampFormatHeadersOutput structure."

    member_epoch_seconds: datetime | None = ...
    member_http_date: datetime | None = ...
    member_date_time: datetime | None = ...
    default_format: datetime | None = ...
    target_epoch_seconds: datetime | None = ...
    target_http_date: datetime | None = ...
    target_date_time: datetime | None = ...
    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """

@dataclass(kw_only=True)
class UnitInputAndOutputInput(_SerdeShape):
    "Dataclass for UnitInputAndOutputInput structure."

class UnitInputAndOutputInputDict(TypedDict, total=False):
    "Dictionary form of `UnitInputAndOutputInput`."

@dataclass(kw_only=True)
class UnitInputAndOutputOutput(_SerdeShape):
    "Dataclass for UnitInputAndOutputOutput structure."

    response_metadata: ResponseMetadata = ...
    """
    Metadata about the response that produced this output.

    Use this to recover the request identifiers a service's support team
    needs in order to investigate a call. Members of the metadata are
    individually optional.
    """
