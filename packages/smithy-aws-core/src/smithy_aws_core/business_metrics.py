#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Business metrics (feature ID) tracking for the User-Agent header.

Features are recorded in the request properties of each call, where they are used.
When the request is sent, their metric values are added to the ``m/`` section of the
User-Agent header.
"""

import logging
from collections.abc import Iterable
from enum import StrEnum, unique
from typing import cast

from smithy_core.interfaces import TypedProperties
from smithy_core.types import PropertyKey

__all__ = [
    "FEATURE_IDS",
    "MAX_ENCODED_FEATURE_IDS_BYTES",
    "AwsFeatureId",
    "add_feature_id",
    "encode_feature_ids",
    "get_feature_ids",
    "normalize_feature_ids",
    "register_feature_id",
]

logger: logging.Logger = logging.getLogger(__name__)


@unique
class AwsFeatureId(StrEnum):
    """Features that can be tracked.

    Each member is named after the feature ID, and its value is the
    feature's metric value, which is what is sent in the User-Agent header. Only
    features this SDK tracks are listed.
    """

    WAITER = "B"
    PAGINATOR = "C"
    RETRY_MODE_STANDARD = "E"
    RETRY_MODE_ADAPTIVE = "F"
    GZIP_REQUEST_COMPRESSION = "L"
    PROTOCOL_RPC_V2_CBOR = "M"
    ENDPOINT_OVERRIDE = "N"
    ACCOUNT_ID_MODE_PREFERRED = "P"
    ACCOUNT_ID_MODE_DISABLED = "Q"
    ACCOUNT_ID_MODE_REQUIRED = "R"
    SIGV4A_SIGNING = "S"
    RESOLVED_ACCOUNT_ID = "T"
    FLEXIBLE_CHECKSUMS_REQ_CRC32 = "U"
    FLEXIBLE_CHECKSUMS_REQ_CRC32C = "V"
    FLEXIBLE_CHECKSUMS_REQ_CRC64 = "W"
    FLEXIBLE_CHECKSUMS_REQ_SHA1 = "X"
    FLEXIBLE_CHECKSUMS_REQ_SHA256 = "Y"
    FLEXIBLE_CHECKSUMS_REQ_WHEN_SUPPORTED = "Z"
    FLEXIBLE_CHECKSUMS_REQ_WHEN_REQUIRED = "a"
    FLEXIBLE_CHECKSUMS_RES_WHEN_SUPPORTED = "b"
    FLEXIBLE_CHECKSUMS_RES_WHEN_REQUIRED = "c"
    CREDENTIALS_CODE = "e"
    CREDENTIALS_ENV_VARS = "g"
    CREDENTIALS_ENV_VARS_STS_WEB_ID_TOKEN = "h"  # noqa: S105
    CREDENTIALS_STS_ASSUME_ROLE = "i"
    CREDENTIALS_STS_ASSUME_ROLE_WEB_ID = "k"
    CREDENTIALS_PROFILE = "n"
    CREDENTIALS_PROFILE_SOURCE_PROFILE = "o"
    CREDENTIALS_PROFILE_NAMED_PROVIDER = "p"
    CREDENTIALS_PROFILE_STS_WEB_ID_TOKEN = "q"  # noqa: S105
    CREDENTIALS_PROFILE_SSO = "r"
    CREDENTIALS_SSO = "s"
    CREDENTIALS_PROFILE_PROCESS = "v"
    CREDENTIALS_PROCESS = "w"
    CREDENTIALS_HTTP = "z"
    CREDENTIALS_IMDS = "0"
    FLEXIBLE_CHECKSUMS_REQ_MD5 = "AE"
    FLEXIBLE_CHECKSUMS_REQ_SHA512 = "AF"
    FLEXIBLE_CHECKSUMS_REQ_XXHASH3 = "AG"
    FLEXIBLE_CHECKSUMS_REQ_XXHASH64 = "AH"
    FLEXIBLE_CHECKSUMS_REQ_XXHASH128 = "AI"


FEATURE_IDS = PropertyKey(key="feature_ids", value_type=dict[AwsFeatureId, None])
"""Features recorded for the current call, in the order they were registered."""


def register_feature_id(properties: TypedProperties, feature_id: AwsFeatureId) -> None:
    """Record that the current call used a feature.

    Registering a feature that is already recorded has no effect. Features must be
    registered in ``read_after_signing`` or earlier. Features registered later in an
    attempt aren't sent with that attempt. Values that aren't ``AwsFeatureId``
    members are ignored, so that tracking never fails a request.

    :param properties: The request properties of the current call.
    :param feature_id: The feature that was used.
    """
    if _is_feature_id(feature_id):
        get_feature_ids(properties)[feature_id] = None


def get_feature_ids(properties: TypedProperties) -> dict[AwsFeatureId, None]:
    """Return the current call's feature record, creating it if needed.

    Returns the record itself, not a copy, so features added to it are sent.

    :param properties: The request properties of the current call.
    """
    features = properties.get(FEATURE_IDS)
    if features is None:
        features = {}
        properties[FEATURE_IDS] = features
    return features


def add_feature_id(
    features: dict[AwsFeatureId, None], feature_id: AwsFeatureId
) -> None:
    """Record that the current call used a feature, in the call's feature record.

    :param features: The current call's feature record, from ``get_feature_ids``.
    :param feature_id: The feature that was used.
    """
    if _is_feature_id(feature_id):
        features[feature_id] = None


def normalize_feature_ids(value: object) -> tuple[AwsFeatureId, ...]:
    """Turn a ``feature_ids`` value into a tuple of feature IDs.

    Accepts a single feature ID, any iterable of them, or None (no features). Values
    that aren't ``AwsFeatureId`` members, and values that aren't iterable, are
    dropped. Errors raised by the value itself, such as from a failing generator, are
    not caught.

    :param value: The ``feature_ids`` value to normalize.
    """
    if value is None:
        return ()
    if isinstance(value, AwsFeatureId):
        return (value,)
    if isinstance(value, str):
        return ()
    try:
        items = list(cast(Iterable[object], value))
    except TypeError:
        return ()
    return tuple(item for item in items if isinstance(item, AwsFeatureId))


MAX_ENCODED_FEATURE_IDS_BYTES = 1024
"""The maximum size of the encoded feature ID list."""


def encode_feature_ids(feature_ids: Iterable[AwsFeatureId]) -> str:
    """Encode features as a comma separated list of metric values of at most 1024 bytes.

    Values are kept in the given order. If the list is too long, values are dropped
    from the end so that no value is ever partially included.

    :param feature_ids: The features to encode, without duplicates.
    """
    encoded = ""
    for feature_id in feature_ids:
        candidate = f"{encoded},{feature_id.value}" if encoded else feature_id.value
        if len(candidate.encode("utf-8")) > MAX_ENCODED_FEATURE_IDS_BYTES:
            break
        encoded = candidate
    return encoded


def _is_feature_id(value: AwsFeatureId) -> bool:
    if not isinstance(value, AwsFeatureId):  # pyright: ignore[reportUnnecessaryIsInstance]
        logger.debug("Ignoring unknown feature ID: %r", value)
        return False
    return True
