#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
import pytest

pytest.importorskip("restxml")

from restxml.aio.client import AsyncRestXmlProtocolClient
from restxml.aio.config import AsyncRestXmlProtocolConfig
from restxml.client import RestXmlProtocolClient
from restxml.config import RestXmlProtocolConfig
from restxml.models import SimpleScalarPropertiesInput
from smithy_test import HTTPMockController, mock
from smithy_test.aio import mock_async

VALUE = "a\r\nb\nc\rd\u0085e\u2028f"
ESCAPED = b"<stringValue>a&#xD;&#xA;b&#xA;c&#xD;d&#x85;e&#x2028;f</stringValue>"
OUTPUT = (
    "<SimpleScalarPropertiesResponse>"
    "<stringValue>a&#xD;&#xA;b&#xA;c&#xD;d&#x85;e&#x2028;f</stringValue>"
    "</SimpleScalarPropertiesResponse>"
)

_CREDENTIALS = {
    "region": "us-west-2",
    "aws_access_key_id": "test-access-key-id",
    "aws_secret_access_key": "test-secret-access-key",
}


def test_line_endings_round_trip_through_a_request_and_response() -> None:
    client = RestXmlProtocolClient(RestXmlProtocolConfig.resolve(**_CREDENTIALS))
    with mock(client) as controller:
        _expect(controller)

        output = client.simple_scalar_properties(
            SimpleScalarPropertiesInput(string_value=VALUE)
        )

    assert output.string_value == VALUE


async def test_async_line_endings_round_trip_through_a_request_and_response() -> None:
    config = await AsyncRestXmlProtocolConfig.resolve(**_CREDENTIALS)
    async with AsyncRestXmlProtocolClient(config) as client:
        with await mock_async(client) as controller:
            _expect(controller)

            output = await client.simple_scalar_properties(
                SimpleScalarPropertiesInput(string_value=VALUE)
            )

    assert output.string_value == VALUE


def _expect(controller: HTTPMockController) -> None:
    controller.expect_request(
        method="PUT",
        path="/SimpleScalarProperties",
        body=lambda body: ESCAPED in body,
    ).respond_with(headers={"Content-Type": "application/xml"}, body=OUTPUT)
