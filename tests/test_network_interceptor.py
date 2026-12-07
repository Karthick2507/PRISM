"""Tests for Network Interceptor (FLAW #11)"""

import json
from datetime import datetime, timedelta
import pytest

from prism.network_interceptor import (
    NetworkInterceptor,
    RequestResponseParser,
    SensitiveDataMasker,
    CapturedHTTPCall,
    UIInteraction,
)


class TestRequestResponseParser:
    """Test request/response parsing"""

    def test_parse_json_request(self):
        """Test parsing JSON request body"""
        parser = RequestResponseParser()
        body = json.dumps({"name": "John", "age": 30})
        info = parser.parse_request_body(body, "application/json")

        assert info.is_valid_json is True
        assert info.parsed["name"] == "John"
        assert info.parsed["age"] == 30

    def test_parse_form_urlencoded(self):
        """Test parsing form-urlencoded body"""
        parser = RequestResponseParser()
        body = "username=john&password=secret"
        info = parser.parse_request_body(body, "application/x-www-form-urlencoded")

        assert info.parsed is not None
        assert "username" in info.parsed

    def test_parse_invalid_json(self):
        """Test parsing invalid JSON"""
        parser = RequestResponseParser()
        body = "not valid json {"
        info = parser.parse_request_body(body, "application/json")

        assert info.is_valid_json is False
        assert info.parsed is None

    def test_extract_query_params(self):
        """Test extracting query parameters"""
        parser = RequestResponseParser()
        url = "https://api.example.com/users?limit=10&offset=0&sort=name"
        params = parser.extract_query_params(url)

        assert params["limit"] == "10"
        assert params["offset"] == "0"
        assert params["sort"] == "name"

    def test_extract_path_from_url(self):
        """Test extracting path from URL"""
        parser = RequestResponseParser()
        url = "https://api.example.com/api/users/123"
        path = parser.extract_path_from_url(url)

        assert path == "/api/users/123"

    def test_extract_base_url(self):
        """Test extracting base URL"""
        parser = RequestResponseParser()
        url = "https://api.example.com/api/users?limit=10"
        base = parser.extract_base_url(url)

        assert base == "https://api.example.com"

    def test_parse_json_response(self):
        """Test parsing JSON response"""
        parser = RequestResponseParser()
        body = json.dumps({"data": [{"id": 1}], "success": True})
        info = parser.parse_response_body(body, "application/json")

        assert info.is_valid_json is True
        assert info.parsed["success"] is True


class TestSensitiveDataMasker:
    """Test sensitive data masking"""

    def test_mask_authorization_header(self):
        """Test masking authorization header"""
        masker = SensitiveDataMasker()
        headers = {"Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"}
        masked = masker._mask_headers(headers)

        assert "***" in masked["Authorization"]
        assert "Bearer" not in masked["Authorization"] or "***" in masked["Authorization"]

    def test_mask_api_key_header(self):
        """Test masking API key header"""
        masker = SensitiveDataMasker()
        headers = {"X-API-Key": "sk_test_123456789abcdef"}
        masked = masker._mask_headers(headers)

        assert "***" in masked["X-API-Key"]

    def test_mask_password_in_json(self):
        """Test masking password in JSON body"""
        masker = SensitiveDataMasker()
        body = json.dumps({"username": "john", "password": "secret123"})
        masked = masker._mask_body(body)

        parsed = json.loads(masked)
        assert parsed["username"] == "john"
        assert parsed["password"] == "***MASKED***"

    def test_mask_nested_sensitive_fields(self):
        """Test masking nested sensitive fields"""
        masker = SensitiveDataMasker()
        body = json.dumps({
            "user": {
                "name": "John",
                "password": "secret123",
                "api_key": "sk_123"
            }
        })
        masked = masker._mask_body(body)

        parsed = json.loads(masked)
        assert parsed["user"]["name"] == "John"
        assert parsed["user"]["password"] == "***MASKED***"
        assert parsed["user"]["api_key"] == "***MASKED***"

    def test_mask_query_params(self):
        """Test masking query parameters"""
        masker = SensitiveDataMasker()
        params = {"api_key": "sk_123", "query": "search"}
        masked = masker._mask_params(params)

        assert masked["api_key"] == "***MASKED***"
        assert masked["query"] == "search"

    def test_mask_captured_call(self):
        """Test masking an entire captured call"""
        masker = SensitiveDataMasker()
        call = CapturedHTTPCall(
            id="1",
            timestamp=datetime.now(),
            method="POST",
            url="https://api.example.com/login",
            headers={"Authorization": "Bearer token123"},
            request_body=json.dumps({"password": "secret"}),
        )

        masked_call = masker.mask_call(call)

        assert "***" in masked_call.headers.get("Authorization", "")
        assert "secret" not in masked_call.request_body


class TestNetworkInterceptor:
    """Test main Network Interceptor"""

    def test_create_session(self):
        """Test creating a network capture session"""
        interceptor = NetworkInterceptor()
        interceptor.start_session(base_url="https://api.example.com")

        assert interceptor.session.session_id is not None
        assert interceptor.session.base_url == "https://api.example.com"

    def test_capture_request(self):
        """Test capturing a request"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        call_id = interceptor.capture_request(
            method="GET",
            url="https://api.example.com/users",
            headers={"Authorization": "Bearer token"},
        )

        assert call_id is not None
        assert len(interceptor.session.http_calls) == 1
        assert interceptor.session.http_calls[0].method == "GET"

    def test_capture_request_and_response(self):
        """Test capturing request and response"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        # Capture request
        call_id = interceptor.capture_request(
            method="POST",
            url="https://api.example.com/users",
            headers={"Content-Type": "application/json"},
            body=json.dumps({"name": "John"}),
        )

        # Capture response
        interceptor.capture_response(
            request_method="POST",
            request_url="https://api.example.com/users",
            status=201,
            headers={"Content-Type": "application/json"},
            body=json.dumps({"id": 1, "name": "John"}),
            duration_ms=150,
        )

        call = interceptor.session.http_calls[0]
        assert call.response_status == 201
        assert call.duration_ms == 150

    def test_capture_error(self):
        """Test capturing a failed request"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        error_id = interceptor.capture_error(
            method="GET",
            url="https://api.example.com/nonexistent",
            error="404 Not Found",
        )

        assert error_id is not None
        call = interceptor.session.http_calls[0]
        assert call.error == "404 Not Found"

    def test_set_ui_action(self):
        """Test setting current UI action"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        action = UIInteraction(
            id="action_1",
            type="click",
            selector="[data-testid='submit']",
            timestamp=datetime.now(),
        )

        interceptor.set_current_ui_action(action)

        # Capture a request while action is active
        interceptor.capture_request(
            method="POST",
            url="https://api.example.com/users",
        )

        call = interceptor.session.http_calls[0]
        assert call.triggered_by == "action_1"

    def test_get_calls_for_ui_action(self):
        """Test filtering calls by UI action"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        action = UIInteraction(
            id="action_1",
            type="click",
            selector="[data-testid='submit']",
        )

        interceptor.set_current_ui_action(action)
        interceptor.capture_request("GET", "https://api.example.com/users")
        interceptor.capture_request("POST", "https://api.example.com/data")

        interceptor.clear_current_ui_action()
        interceptor.capture_request("GET", "https://api.example.com/other")

        calls = interceptor.get_calls_for_ui_action("action_1")
        assert len(calls) == 2

    def test_filter_by_method(self):
        """Test filtering calls by HTTP method"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        interceptor.capture_request("GET", "https://api.example.com/users")
        interceptor.capture_request("POST", "https://api.example.com/users")
        interceptor.capture_request("GET", "https://api.example.com/posts")

        get_calls = interceptor.filter_by_method("GET")
        assert len(get_calls) == 2

    def test_filter_by_path(self):
        """Test filtering calls by path pattern"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        interceptor.capture_request("GET", "https://api.example.com/users")
        interceptor.capture_request("GET", "https://api.example.com/users/123")
        interceptor.capture_request("GET", "https://api.example.com/posts")

        user_calls = interceptor.filter_by_path(r"^/users")
        assert len(user_calls) == 2

    def test_get_successful_calls(self):
        """Test getting successful calls"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        # Successful call
        interceptor.capture_request("GET", "https://api.example.com/users")
        interceptor.capture_response("GET", "https://api.example.com/users", status=200)

        # Failed call
        interceptor.capture_request("GET", "https://api.example.com/notfound")
        interceptor.capture_response("GET", "https://api.example.com/notfound", status=404)

        successful = interceptor.get_successful_calls()
        assert len(successful) == 1

    def test_get_failed_calls(self):
        """Test getting failed calls"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        # Successful call
        interceptor.capture_request("GET", "https://api.example.com/users")
        interceptor.capture_response("GET", "https://api.example.com/users", status=200)

        # Failed call
        interceptor.capture_request("GET", "https://api.example.com/error")
        interceptor.capture_response("GET", "https://api.example.com/error", status=500)

        failed = interceptor.get_failed_calls()
        assert len(failed) == 1

    def test_get_timing_summary(self):
        """Test getting timing summary"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        interceptor.capture_request("GET", "https://api.example.com/users")
        interceptor.capture_response("GET", "https://api.example.com/users", status=200, duration_ms=100)

        interceptor.capture_request("POST", "https://api.example.com/users")
        interceptor.capture_response("POST", "https://api.example.com/users", status=201, duration_ms=200)

        summary = interceptor.get_timing_summary()

        assert summary["total_calls"] == 2
        assert summary["successful_calls"] == 2
        assert summary["average_duration_ms"] == 150

    def test_query_params_extraction(self):
        """Test that query params are properly extracted"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        interceptor.capture_request(
            "GET",
            "https://api.example.com/users?limit=10&offset=5",
        )

        call = interceptor.session.http_calls[0]
        assert call.query_params["limit"] == "10"
        assert call.query_params["offset"] == "5"

    def test_path_extraction(self):
        """Test that path is properly extracted"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        interceptor.capture_request(
            "GET",
            "https://api.example.com/api/v1/users/123?limit=10",
        )

        call = interceptor.session.http_calls[0]
        assert call.path == "/api/v1/users/123"

    def test_session_timing(self):
        """Test that session timing is recorded"""
        interceptor = NetworkInterceptor()
        interceptor.start_session()

        interceptor.capture_request("GET", "https://api.example.com/users")

        session = interceptor.end_session()

        assert session.end_time is not None
        assert session.total_duration_ms >= 0


class TestNetworkInterceptorIntegration:
    """Integration tests for Network Interceptor"""

    def test_full_workflow(self):
        """Test complete capture workflow"""
        interceptor = NetworkInterceptor("session_123")
        interceptor.start_session(base_url="https://api.example.com")

        # UI interaction 1
        action1 = UIInteraction(id="action_1", type="click", selector="[data-testid='btn']")
        interceptor.set_current_ui_action(action1)

        # API calls
        interceptor.capture_request("POST", "https://api.example.com/users", body='{"name":"John"}')
        interceptor.capture_response("POST", "https://api.example.com/users", status=201, duration_ms=50)

        interceptor.capture_request("GET", "https://api.example.com/users/1")
        interceptor.capture_response("GET", "https://api.example.com/users/1", status=200, duration_ms=30)

        # UI interaction 2
        interceptor.clear_current_ui_action()
        action2 = UIInteraction(id="action_2", type="fill", selector="[name='email']", value="john@example.com")
        interceptor.set_current_ui_action(action2)

        interceptor.capture_request("PUT", "https://api.example.com/users/1")
        interceptor.capture_response("PUT", "https://api.example.com/users/1", status=200, duration_ms=40)

        session = interceptor.end_session()

        assert session.session_id == "session_123"
        assert len(session.http_calls) == 3
        assert len(session.ui_interactions) == 2
        assert session.total_requests == 3
