# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
import re
from collections.abc import Collection
from typing import cast, get_args

from smithy_core.retries import RetryStrategyType

from ._defaults_mode import MODES
from .exceptions import ConfigValidationError, ProfileNotFoundError
from .types import (
    ConfigSource,
    RequestChecksumCalculation,
    ResponseChecksumValidation,
)

__all__ = [
    "validate_account_id_endpoint_mode",
    "validate_auth_scheme_preference",
    "validate_connect_timeout",
    "validate_defaults_mode",
    "validate_disable_request_compression",
    "validate_ignore_configured_endpoint_urls",
    "validate_max_attempts",
    "validate_profile",
    "validate_region",
    "validate_request_checksum_calculation",
    "validate_request_min_compression_size_bytes",
    "validate_response_checksum_validation",
    "validate_retry_mode",
    "validate_sdk_ua_app_id",
    "validate_sigv4a_signing_region_set",
]

logger: logging.Logger = logging.getLogger(__name__)

_SDK_UA_APP_ID_MAX_LENGTH = 50

_REGION_PATTERN = re.compile(r"^(?![0-9]+$)(?!-)[a-zA-Z0-9-]{1,63}(?<!-)$")

_ACCOUNT_ID_ENDPOINT_MODES = ("preferred", "disabled", "required")


def validate_region(value: object) -> None:
    """Validate that region is a non-empty string matching AWS region format.

    Region is required and must be explicitly set via env var, config file,
    or override.

    :param value: The resolved region value.
    :raises ConfigValidationError: If the value is None or doesn't match the pattern.
    """
    if value is None:
        raise ConfigValidationError(
            "Invalid value for 'region': None. Region is required and must be set."
        )
    if not isinstance(value, str) or not _REGION_PATTERN.match(value):
        raise ConfigValidationError(
            f"Invalid value for 'region': {value!r}. "
            "Must be a valid AWS region identifier."
        )


def validate_ignore_configured_endpoint_urls(value: object) -> None:
    """Validate that ignore_configured_endpoint_urls is a boolean."""
    if not isinstance(value, bool):
        raise ConfigValidationError(
            f"Invalid value for 'ignore_configured_endpoint_urls': {value!r}. "
            "Must be True or False."
        )


def validate_auth_scheme_preference(value: object) -> None:
    """Validate that the auth scheme preference is None or a list of names."""
    if value is None:
        return
    if not isinstance(value, list) or not all(
        isinstance(name, str) for name in cast(list[object], value)
    ):
        raise ConfigValidationError(
            f"Invalid value for 'auth_scheme_preference': {value!r}. "
            "Must be a list of auth scheme names."
        )


def validate_sigv4a_signing_region_set(value: object) -> None:
    """Validate that the SigV4a signing region set is None or a list of regions.

    :param value: The resolved region set.
    :raises ConfigValidationError: If the value is an empty list, isn't a list, or
        holds a value that isn't a non-empty string.
    """
    if value is None:
        return
    if (
        not isinstance(value, list)
        or not value
        or not all(
            isinstance(region, str) and region for region in cast(list[object], value)
        )
    ):
        raise ConfigValidationError(
            f"Invalid value for 'sigv4a_signing_region_set': {value!r}. "
            "Must be a non-empty list of non-empty region names."
        )


def validate_defaults_mode(value: object) -> None:
    """Validate that the defaults mode is a supported mode."""
    if value not in MODES:
        raise ConfigValidationError(
            f"Invalid value for 'defaults_mode': {value!r}. Must be one of {MODES}."
        )


def validate_connect_timeout(value: object) -> None:
    """Validate that the connect timeout is None or a positive number of seconds."""
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
        raise ConfigValidationError(
            f"Invalid value for 'connect_timeout': {value!r}. "
            "Must be a positive number of seconds."
        )


def validate_retry_mode(retry_mode: str) -> None:
    """Validate retry mode.

    Valid values: 'standard', 'adaptive'

    :param retry_mode: The retry mode value to validate
    :raises: ConfigValidationError: If the retry mode is invalid
    """
    # NOTE: RetryStrategyType includes 'simple' for direct config use, but it isn't a
    # valid string mode here. 'legacy' is intentionally rejected as a direct override
    # (it is not recommended and never will be). When 'legacy' comes from the
    # environment or a config file, resolve_retry_mode() warns and maps it to 'standard'.

    all_modes = list(get_args(RetryStrategyType))
    if "simple" in all_modes:
        all_modes.remove("simple")
    valid_modes = tuple(all_modes)

    if retry_mode not in valid_modes:
        raise ConfigValidationError(
            f"Invalid value for 'retry_mode': {retry_mode!r}. "
            f"Must be one of {valid_modes}."
        )


def validate_max_attempts(
    max_attempts: object,
) -> None:
    """Validate max_attempts

    :param max_attempts: The max attempts value.

    :raises ConfigValidationError: If the value is not an integer or is less than 1.
    """
    if max_attempts is None:
        return

    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool):
        raise ConfigValidationError(
            f"max_attempts must be an integer, got {type(max_attempts).__name__}",
        )

    if max_attempts < 1:
        raise ConfigValidationError(
            f"max_attempts must be a positive integer, got {max_attempts}",
        )


def validate_profile(
    profile_name: str,
    available_profiles: Collection[str],
    source: ConfigSource,
) -> None:
    """Validate that a requested profile exists in the config files.

    :param profile_name: The active profile name to check.
    :param available_profiles: Profile names defined in the config files.
    :param source: Where the profile name came from, used to format the error.
    :raises ProfileNotFoundError: If the profile is not defined.
    """
    if profile_name not in available_profiles:
        # Only OVERRIDE and ENV reach here; a DEFAULT profile is never validated.
        source_str = (
            "profile argument"
            if source is ConfigSource.OVERRIDE
            else "AWS_PROFILE environment variable"
        )
        raise ProfileNotFoundError(
            f"Profile {profile_name!r} from {source_str} was not found in config file."
        )


def validate_sdk_ua_app_id(value: object) -> None:
    """Warn when the SDK user agent app ID is longer than recommended.

    The app ID is still used. Config is resolved once, so the warning is logged once.

    :param value: The resolved app ID value.
    """
    if isinstance(value, str) and len(value) > _SDK_UA_APP_ID_MAX_LENGTH:
        logger.warning(
            "The configured value for sdk_ua_app_id exceeds the recommended maximum "
            "length of %d characters.",
            _SDK_UA_APP_ID_MAX_LENGTH,
        )


def validate_request_checksum_calculation(value: object) -> None:
    """Validate when request checksums are calculated.

    Valid values: 'when_supported', 'when_required', or None for the default. The
    resolver lowercases values from the environment and shared config files.

    :param value: The value to validate.
    :raises ConfigValidationError: If the value is invalid.
    """
    _validate_choice(
        "request_checksum_calculation", value, RequestChecksumCalculation.__value__
    )


def validate_response_checksum_validation(value: object) -> None:
    """Validate when response checksums are validated.

    Valid values: 'when_supported', 'when_required', or None for the default. The
    resolver lowercases values from the environment and shared config files.

    :param value: The value to validate.
    :raises ConfigValidationError: If the value is invalid.
    """
    _validate_choice(
        "response_checksum_validation", value, ResponseChecksumValidation.__value__
    )


def validate_account_id_endpoint_mode(value: object) -> None:
    """Validate the account ID endpoint mode.

    Valid values: 'preferred', 'disabled', 'required', or None.

    :param value: The resolved account ID endpoint mode value.
    :raises ConfigValidationError: If the value is not a valid mode.
    """
    if value is not None and value not in _ACCOUNT_ID_ENDPOINT_MODES:
        raise ConfigValidationError(
            f"Invalid value for 'account_id_endpoint_mode': {value!r}. "
            f"Must be one of {_ACCOUNT_ID_ENDPOINT_MODES}."
        )


def validate_disable_request_compression(value: object) -> None:
    """Require an explicit boolean for the compression disable switch."""
    if not isinstance(value, bool):
        raise ConfigValidationError("disable_request_compression must be a boolean")


def validate_request_min_compression_size_bytes(value: object) -> None:
    """Validate the standard inclusive compression threshold range."""
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 0 <= value <= 10485760
    ):
        raise ConfigValidationError(
            "request_min_compression_size_bytes must be an integer between 0 and 10485760"
        )


def _validate_choice(name: str, value: object, choices: object) -> None:
    if value is None:
        return
    valid = get_args(choices)
    if value not in valid:
        raise ConfigValidationError(
            f"Invalid value for {name!r}: {value!r}. Must be one of {valid}."
        )
