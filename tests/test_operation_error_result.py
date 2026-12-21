"""Unit tests for mapping API error codes to error results in smartsheet/smartsheet.py"""

import json

import pytest
import requests

import smartsheet
from smartsheet import exceptions
from smartsheet.models import Error
from smartsheet.smartsheet import OperationErrorResult


def _error_response(status_code, body):
    resp = requests.Response()
    resp.status_code = status_code
    resp._content = json.dumps(body).encode("utf-8")  # pylint: disable=W0212
    return resp


class TestInsufficientScope:
    """Error code 4008: the access token lacks scopes the operation requires"""

    def test_maps_to_insufficient_scope_error(self):
        resp = _error_response(
            403,
            {
                "errorCode": 4008,
                "message": "The access token provided does not contain the required scopes: READ_SHEETS.",
                "refId": "abc123",
            },
        )

        result = OperationErrorResult(None, resp).native(None).result

        assert result.to_dict() == {
            "name": "InsufficientScopeError",
            "statusCode": 403,
            "code": 4008,
            "errorCode": 4008,
            "message": "The access token provided does not contain the required scopes: READ_SHEETS.",
            "refId": "abc123",
            "recommendation": "Do not retry. Re-authorize the access token with the scopes named in the error message.",
            "shouldRetry": False,
        }

    def test_raised_exception_is_a_non_retryable_api_error(self):
        resp = _error_response(403, {"errorCode": 4008, "message": "m"})
        native = OperationErrorResult(None, resp).native(None)

        # The same lookup Smartsheet.request() does when raise_exceptions is on.
        error = getattr(exceptions, native.result.name)(native, "4008: m")

        assert isinstance(error, exceptions.ApiError)
        assert error.should_retry is False
        assert repr(error) == "InsufficientScopeError('4008: m')"

    def test_not_authorized_still_maps_to_api_error(self):
        resp = _error_response(403, {"errorCode": 1004, "message": "You are not authorized to perform this action."})

        result = OperationErrorResult(None, resp).native(None).result

        assert result.name == "ApiError"
        assert result.should_retry is False


class TestNonObjectErrorBodies:
    """Error responses whose body is not a JSON object must not raise"""

    @staticmethod
    def _raw_response(status_code, content):
        resp = requests.Response()
        resp.status_code = status_code
        resp._content = content  # pylint: disable=W0212
        return resp

    def test_html_body_maps_to_api_error(self):
        resp = self._raw_response(502, b"<html><body>502 Bad Gateway</body></html>")

        result = OperationErrorResult(None, resp).native(None).result

        assert result.name == "ApiError"
        assert result.status_code == 502
        assert result.code == 0

    def test_json_body_that_is_not_an_object_maps_to_api_error(self):
        for content in (b"null", b"[1, 2]", b'"oops"'):
            resp = self._raw_response(500, content)

            result = OperationErrorResult(None, resp).native(None).result

            assert result.name == "ApiError"
            assert result.status_code == 500


class TestMalformedJsonErrorBodiesThroughClient:
    """A body labelled application/json that does not decode must still give an ApiError"""

    @staticmethod
    def _client_returning(monkeypatch, content):
        client = smartsheet.Smartsheet(access_token="abc123")

        def send(prepped_request, **_kwargs):
            resp = requests.Response()
            resp.status_code = 500
            resp.headers["Content-Type"] = "application/json;charset=UTF-8"
            resp._content = content  # pylint: disable=W0212
            resp.request = prepped_request
            return resp

        monkeypatch.setattr(client._session, "send", send)  # pylint: disable=W0212
        return client

    @pytest.mark.parametrize("content", [b"", b"Too Many Requests", b"\xff\xfe{}"])
    def test_returns_api_error_and_logs_placeholder(self, monkeypatch, caplog, content):
        client = self._client_returning(monkeypatch, content)

        response = client.Sheets.get_sheet(1)

        assert isinstance(response, Error)
        assert response.result.name == "ApiError"
        assert response.result.status_code == 500
        assert "<< invalid application/json content suppressed >>" in caplog.text

    def test_raises_api_error_when_errors_are_exceptions(self, monkeypatch):
        client = self._client_returning(monkeypatch, b"Too Many Requests")
        client.errors_as_exceptions()

        with pytest.raises(exceptions.ApiError):
            client.Sheets.get_sheet(1)
