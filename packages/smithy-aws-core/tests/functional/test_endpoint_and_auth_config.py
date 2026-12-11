#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import os
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

pytest.importorskip("awsjson10")

from awsjson10.client import JSONRPC10Client
from awsjson10.config import JSONRPC10Config
from smithy_core.auth import AuthOption, AuthParams
from smithy_core.interfaces.auth import AuthOption as AuthOptionInterface
from smithy_core.shapes import ShapeID
from smithy_http import Field
from smithy_http.identity import TokenIdentity
from smithy_http.identity.token import StaticTokenResolver
from smithy_test import mock

_JSON = {"Content-Type": "application/x-amz-json-1.0"}
_FIELDS: dict[str, Any] = {
    "region": "us-west-2",
    "aws_access_key_id": "test-access-key-id",
    "aws_secret_access_key": "test-secret-access-key",
}


@pytest.fixture(autouse=True)
def environment(tmp_path: Path) -> Iterator[Path]:
    config_file = tmp_path / "config"
    config_file.write_text("")
    with patch.dict(
        os.environ,
        {
            "AWS_CONFIG_FILE": str(config_file),
            "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
        },
        clear=True,
    ):
        yield config_file


@pytest.mark.parametrize(
    "ignore",
    [
        {"AWS_IGNORE_CONFIGURED_ENDPOINT_URLS": "True"},
        {"profile": "ignore_configured_endpoint_urls = true\n"},
        {"override": True},
    ],
    ids=["environment", "profile", "code"],
)
def test_configured_endpoint_urls_can_be_ignored(
    ignore: dict[str, Any], environment: Path
) -> None:
    overrides: dict[str, Any] = {}
    if "profile" in ignore:
        environment.write_text(
            f"[default]\nendpoint_url = https://profile.example\n{ignore['profile']}"
        )
    elif "override" in ignore:
        overrides["ignore_configured_endpoint_urls"] = True
    else:
        os.environ.update(ignore)
    os.environ["AWS_ENDPOINT_URL_JSON_RPC_10"] = "https://service.example"

    config = JSONRPC10Config.resolve(**_FIELDS, **overrides)

    assert config.endpoint_uri is None
    assert _hostname(config) != "service.example"


def test_configured_endpoint_url_applies_by_default() -> None:
    os.environ["AWS_ENDPOINT_URL_JSON_RPC_10"] = "https://service.example"

    assert _hostname(JSONRPC10Config.resolve(**_FIELDS)) == "service.example"


def test_endpoint_set_in_code_applies_when_ignoring_configured_ones() -> None:
    os.environ["AWS_IGNORE_CONFIGURED_ENDPOINT_URLS"] = "true"

    config = JSONRPC10Config.resolve(**_FIELDS, endpoint_uri="https://code.example")

    assert _hostname(config) == "code.example"


_CUSTOM = ShapeID("example.auth#custom")


class _CustomSigner:
    def sign(self, *, request: Any, identity: Any, properties: Any) -> Any:
        request.fields.set_field(Field(name="X-Custom-Auth", values=["yes"]))
        return request


class _CustomScheme:
    scheme_id = _CUSTOM

    def identity_properties(self, *, context: Any) -> Any:
        return {}

    def identity_resolver(self, *, context: Any) -> Any:
        return StaticTokenResolver(TokenIdentity(token="token"))

    def signer_properties(self, *, context: Any) -> Any:
        return {}

    def signer(self) -> _CustomSigner:
        return _CustomSigner()


class _Resolver:
    def resolve_auth_scheme(
        self, auth_parameters: AuthParams[Any, Any]
    ) -> Sequence[AuthOptionInterface]:
        return [
            AuthOption(scheme_id=ShapeID("aws.auth#sigv4")),
            AuthOption(scheme_id=_CUSTOM),
        ]


@pytest.mark.parametrize(
    ("environment_value", "custom"),
    [(None, False), ("custom", True), ("sigv3, \tcustom", True), ("sigv3", False)],
    ids=["unset", "preferred", "unsupported-first", "unsupported-only"],
)
def test_auth_scheme_preference_reorders_supported_schemes(
    environment_value: str | None, custom: bool
) -> None:
    if environment_value is not None:
        os.environ["AWS_AUTH_SCHEME_PREFERENCE"] = environment_value
    config = JSONRPC10Config.resolve(**_FIELDS, auth_scheme_resolver=_Resolver())
    config.auth_schemes = {**(config.auth_schemes or {}), _CUSTOM: _CustomScheme()}
    client = JSONRPC10Client(config=config)
    with mock(client) as controller:
        controller.expect_request().respond_with(headers=_JSON, body="{}")

        client.empty_input_and_empty_output()

    (request,) = controller.requests
    assert ("x-custom-auth" in request.fields) is custom
    assert ("authorization" in request.fields) is not custom


def test_auth_scheme_preference_set_in_code_ignores_spaces_and_tabs() -> None:
    config = JSONRPC10Config.resolve(
        **_FIELDS,
        auth_scheme_resolver=_Resolver(),
        auth_scheme_preference=["sigv3", " cus\ttom "],
    )
    config.auth_schemes = {**(config.auth_schemes or {}), _CUSTOM: _CustomScheme()}
    client = JSONRPC10Client(config=config)
    with mock(client) as controller:
        controller.expect_request().respond_with(headers=_JSON, body="{}")

        client.empty_input_and_empty_output()

    assert config.auth_scheme_preference == ["sigv3", "custom"]
    (request,) = controller.requests
    assert "x-custom-auth" in request.fields


def _hostname(config: JSONRPC10Config) -> str:
    client = JSONRPC10Client(config=config)
    with mock(client) as controller:
        controller.expect_request().respond_with(headers=_JSON, body="{}")

        client.empty_input_and_empty_output()

    (request,) = controller.requests
    return request.destination.host
