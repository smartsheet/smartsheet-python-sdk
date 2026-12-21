"""Tests for error responses whose body is not JSON."""

import json
import uuid

import pytest

from smartsheet.models import Error
from tests.mock_api.mock_api_test_helper import get_mock_api_client


def test_html_429_returns_error():
    request_id = uuid.uuid4().hex
    client = get_mock_api_client(
        "/errors/429-html-response", request_id
    )

    response = client.Sheets.list_sheets()

    assert isinstance(response, Error)
    assert response.result.to_dict() == {
        "name": "ApiError",
        "statusCode": 429,
        "code": 0,
        "errorCode": 0,
        "recommendation": "Do not retry without fixing the problem. ",
        "shouldRetry": False,
    }


def test_invalid_json_429_raises():
    """A body labelled application/json that does not parse is an API bug and must raise.

    _log_request raises it, before the error handling sees the response.
    """
    request_id = uuid.uuid4().hex
    client = get_mock_api_client(
        "/errors/429-invalid-json-response", request_id
    )

    with pytest.raises(json.JSONDecodeError):
        client.Sheets.list_sheets()
