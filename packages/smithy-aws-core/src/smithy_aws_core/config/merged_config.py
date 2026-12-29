# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from .file_parser import (
    Section,
    SectionMap,
    StandardizedOutput,
)

__all__ = ["MergedConfig"]


class MergedConfig:
    """A merged representation of AWS config and credentials files.

    Provides lookup access to profile properties after merging both files
    with the correct precedence rules (credentials wins for duplicates).
    """

    def __init__(
        self,
        config_data: StandardizedOutput,
        credentials_data: StandardizedOutput,
    ):
        """Initialize with standardized data from both files.

        Args:
            config_data: Standardized output from the config file.
            credentials_data: Standardized output from the credentials file.
        """
        self._profiles = self._merge_profiles(
            config_data.profiles,
            credentials_data.profiles,
        )
        self._sso_sessions = config_data.sso_sessions
        self._services = config_data.services

    def get(self, profile_name: str, key: str) -> str | None:
        """Get a property value for a specific profile.

        Args:
            profile_name: The profile name to look up.
            key: The property key (case-insensitive, stored lowercase).

        Returns:
            The property value, or None if not found.
        """
        profile = self._profiles.get(profile_name)
        if profile is None:
            return None
        val = profile.properties.get(key.lower())
        return val if isinstance(val, str) else None

    def get_sub_property(self, profile_name: str, key: str, sub_key: str) -> str | None:
        """Get a sub-property value for a specific profile.

        For properties like:

        ```ini
        s3 =
          max_concurrent_requests = 20
        ```

        Usage: `get_sub_property("default", "s3", "max_concurrent_requests")`

        Args:
            profile_name: The profile name.
            key: The parent property key.
            sub_key: The sub-property key.

        Returns:
            The sub-property value, or None if not found.
        """
        profile = self._profiles.get(profile_name)
        if profile is None:
            return None
        val = profile.properties.get(key.lower())
        if isinstance(val, dict):
            return val.get(sub_key.lower())
        return None

    def get_profile(self, profile_name: str) -> Section | None:
        """Get all properties for a profile.

        Args:
            profile_name: The profile name.

        Returns:
            Section object, or None if profile doesn't exist.
        """
        return self._profiles.get(profile_name)

    def get_sso_session(self, session_name: str) -> Section | None:
        """Get properties for an SSO session.

        Args:
            session_name: The SSO session name.

        Returns:
            Section object, or None if session doesn't exist.
        """
        return self._sso_sessions.get(session_name)

    @property
    def profiles(self) -> SectionMap:
        """All merged profiles."""
        return self._profiles

    @property
    def sso_sessions(self) -> SectionMap:
        """All SSO sessions from config file."""
        return self._sso_sessions

    @property
    def services(self) -> SectionMap:
        """All services sections from config file."""
        return self._services

    def get_service_config(
        self, profile_name: str, service_id: str, key: str
    ) -> str | None:
        """Get a config value from the services section for a specific service.

        Looks up the services section referenced by the profile, then finds
        the service-specific sub-property within it.

        For a config file like:

        ```ini
        [profile default]
        services = my-services

        [services my-services]
        bedrock_runtime =
          endpoint_url = http://localhost:5678
        ```

        Usage: `get_service_config("default", "bedrock_runtime", "endpoint_url")`

        Args:
            profile_name: The profile name to look up.
            service_id: The service identifier (lowercase, underscored).
            key: The property key within the service section.

        Returns:
            The value, or None if not found.
        """
        # Get the services section name from the profile
        profile = self._profiles.get(profile_name)
        if profile is None:
            return None
        services_name = profile.properties.get("services")
        if not services_name or not isinstance(services_name, str):
            return None

        # Look up the services section
        services_section = self._services.get(services_name)
        if services_section is None:
            return None

        # Get the service-specific sub-property
        service_props = services_section.properties.get(service_id)
        if not isinstance(service_props, dict):
            return None

        return service_props.get(key.lower())

    @staticmethod
    def _merge_profiles(
        config_profiles: SectionMap,
        credentials_profiles: SectionMap,
    ) -> SectionMap:
        """Merge profiles from config and credentials files. Credentials wins for duplicates."""
        merged: SectionMap = {}
        for name, section in config_profiles.items():
            merged[name] = Section(properties=dict(section.properties))
        for name, section in credentials_profiles.items():
            if name in merged:
                merged[name].properties.update(section.properties)
            else:
                merged[name] = Section(properties=dict(section.properties))
        return merged
