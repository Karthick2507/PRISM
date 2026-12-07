"""Network Interceptor - Captures HTTP calls during shadow coding (FLAW #11)"""

import json
import re
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
from urllib.parse import urlparse, parse_qs, unquote
from pathlib import Path

from .models import (
    CapturedHTTPCall,
    NetworkCaptureSession,
    UIInteraction,
    HTTPMethod,
    ContentType,
    RequestBodyInfo,
    ResponseBodyInfo,
)


class RequestResponseParser:
    """Parse captured requests and responses"""

    def parse_request_body(self, raw_body: Optional[str], content_type: str) -> RequestBodyInfo:
        """Parse request body based on content type"""
        if not raw_body:
            return RequestBodyInfo(content_type=content_type, raw="")

        info = RequestBodyInfo(content_type=content_type, raw=raw_body)

        if "json" in content_type.lower():
            try:
                info.parsed = json.loads(raw_body)
                info.is_valid_json = True
            except (json.JSONDecodeError, ValueError):
                info.parsed = None
                info.is_valid_json = False

        elif "form-urlencoded" in content_type.lower():
            try:
                info.parsed = dict(item.split("=", 1) for item in raw_body.split("&") if "=" in item)
            except Exception:
                info.parsed = None

        elif "xml" in content_type.lower():
            # Keep as string for now
            info.parsed = None

        elif "multipart" in content_type.lower():
            # Multipart is complex, keep as string
            info.parsed = None

        return info

    def parse_response_body(
        self, raw_body: Optional[str], content_type: str
    ) -> ResponseBodyInfo:
        """Parse response body based on content type"""
        if not raw_body:
            return ResponseBodyInfo(content_type=content_type, raw="", size_bytes=0)

        info = ResponseBodyInfo(content_type=content_type, raw=raw_body, size_bytes=len(raw_body))

        if "json" in content_type.lower():
            try:
                info.parsed = json.loads(raw_body)
                info.is_valid_json = True
            except (json.JSONDecodeError, ValueError):
                info.parsed = None
                info.is_valid_json = False

        elif "xml" in content_type.lower():
            # Keep as string for now
            info.parsed = None

        return info

    @staticmethod
    def extract_query_params(url: str) -> Dict[str, str]:
        """Extract query parameters from URL"""
        parsed = urlparse(url)
        params = {}
        for key, values in parse_qs(parsed.query).items():
            # parse_qs returns lists, we want single values
            params[key] = values[0] if values else ""
        return params

    @staticmethod
    def extract_path_from_url(url: str) -> str:
        """Extract path from URL"""
        parsed = urlparse(url)
        return parsed.path

    @staticmethod
    def extract_base_url(url: str) -> str:
        """Extract base URL (scheme + netloc)"""
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"


class SensitiveDataMasker:
    """Mask sensitive data in captured calls"""

    # Patterns for sensitive data
    SENSITIVE_PATTERNS = {
        "api_key": r"[Aa]pi[_-]?[Kk]ey",
        "bearer_token": r"[Bb]earer\s+[A-Za-z0-9\-._~+/]+=*",
        "password": r"[Pp]assword",
        "secret": r"[Ss]ecret",
        "credit_card": r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
        "ssn": r"\d{3}-\d{2}-\d{4}",
    }

    # Sensitive headers
    SENSITIVE_HEADERS = {
        "authorization",
        "x-api-key",
        "x-auth-token",
        "cookie",
        "x-csrf-token",
        "x-access-token",
        "x-token",
        "api-key",
    }

    # Sensitive JSON fields
    SENSITIVE_FIELDS = {
        "password",
        "token",
        "secret",
        "api_key",
        "apikey",
        "private_key",
        "access_token",
        "refresh_token",
        "auth_token",
        "ssn",
        "credit_card",
        "creditcard",
    }

    def mask_call(self, call: CapturedHTTPCall) -> CapturedHTTPCall:
        """Mask sensitive data in HTTP call"""
        # Mask headers
        call.headers = self._mask_headers(call.headers)
        call.response_headers = self._mask_headers(call.response_headers)

        # Mask request body
        if call.request_body:
            call.request_body = self._mask_body(call.request_body)

        # Mask response body
        if call.response_body:
            call.response_body = self._mask_body(call.response_body)

        # Mask URL parameters
        call.query_params = self._mask_params(call.query_params)

        return call

    def _mask_headers(self, headers: Dict[str, str]) -> Dict[str, str]:
        """Mask sensitive headers"""
        masked = {}
        for key, value in headers.items():
            if key.lower() in self.SENSITIVE_HEADERS:
                masked[key] = self._mask_value(value)
            else:
                masked[key] = value
        return masked

    def _mask_params(self, params: Dict[str, str]) -> Dict[str, str]:
        """Mask sensitive query parameters"""
        masked = {}
        for key, value in params.items():
            if key.lower() in {
                "token",
                "api_key",
                "apikey",
                "password",
                "secret",
                "auth",
            }:
                masked[key] = "***MASKED***"
            else:
                masked[key] = value
        return masked

    def _mask_body(self, body_str: str) -> str:
        """Mask sensitive data in request/response body"""
        try:
            obj = json.loads(body_str)
            obj = self._mask_object(obj)
            return json.dumps(obj)
        except (json.JSONDecodeError, ValueError, TypeError):
            # If not valid JSON, try regex masking
            return self._mask_with_regex(body_str)

    def _mask_object(self, obj: Any) -> Any:
        """Recursively mask sensitive fields in object"""
        if isinstance(obj, dict):
            return {
                key: (
                    "***MASKED***"
                    if key.lower() in self.SENSITIVE_FIELDS
                    else self._mask_object(value)
                )
                for key, value in obj.items()
            }
        elif isinstance(obj, list):
            return [self._mask_object(item) for item in obj]
        return obj

    def _mask_with_regex(self, text: str) -> str:
        """Mask sensitive data using regex patterns"""
        result = text
        for pattern_name, pattern in self.SENSITIVE_PATTERNS.items():
            result = re.sub(pattern, "***MASKED***", result)
        return result

    @staticmethod
    def _mask_value(value: str) -> str:
        """Mask a single sensitive value"""
        if not value:
            return "***"
        if len(value) <= 4:
            return "***"
        return value[:4] + "*" * (len(value) - 8) + value[-4:]


class NetworkInterceptor:
    """Main Network Interceptor - Captures HTTP calls from Playwright"""

    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or str(uuid.uuid4())
        self.session = NetworkCaptureSession(session_id=self.session_id)
        self.parser = RequestResponseParser()
        self.masker = SensitiveDataMasker()
        self.current_ui_action: Optional[UIInteraction] = None
        self.call_map: Dict[str, CapturedHTTPCall] = {}  # Map URL+method to call for response matching

    def start_session(self, base_url: str = "") -> None:
        """Start a network capture session"""
        self.session = NetworkCaptureSession(
            session_id=self.session_id,
            start_time=datetime.now(),
            base_url=base_url,
        )

    def end_session(self) -> NetworkCaptureSession:
        """End capture session and return results"""
        self.session.end_time = datetime.now()
        self.session.total_requests = len([c for c in self.session.http_calls if c.response_status > 0])
        self.session.total_responses = len([c for c in self.session.http_calls if c.response_status > 0])
        self.session.total_errors = len([c for c in self.session.http_calls if c.error])
        self.session.total_duration_ms = int(
            (self.session.end_time - self.session.start_time).total_seconds() * 1000
        )
        return self.session

    def set_current_ui_action(self, action: UIInteraction) -> None:
        """Set the current UI action being performed"""
        self.current_ui_action = action
        self.session.ui_interactions.append(action)

    def clear_current_ui_action(self) -> None:
        """Clear current UI action"""
        self.current_ui_action = None

    def capture_request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
    ) -> str:
        """Capture an outgoing request"""
        call = CapturedHTTPCall(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            method=method.upper(),
            url=url,
            path=self.parser.extract_path_from_url(url),
            query_params=self.parser.extract_query_params(url),
            headers=headers or {},
            request_body=body,
            triggered_by=self.current_ui_action.id if self.current_ui_action else None,
        )

        # Parse request body
        content_type = headers.get("Content-Type", "text/plain") if headers else "text/plain"
        body_info = self.parser.parse_request_body(body, content_type)
        call.request_body_parsed = body_info.parsed

        # Store for response matching
        self.call_map[f"{method.upper()}:{url}"] = call
        self.session.http_calls.append(call)

        return call.id

    def capture_response(
        self,
        request_method: str,
        request_url: str,
        status: int,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
        duration_ms: int = 0,
    ) -> None:
        """Capture response for a request"""
        # Find matching request
        key = f"{request_method.upper()}:{request_url}"
        call = self.call_map.get(key)

        if call:
            call.response_status = status
            call.response_headers = headers or {}
            call.response_body = body
            call.duration_ms = duration_ms

            # Parse response body
            content_type = (headers or {}).get("Content-Type", "text/plain")
            body_info = self.parser.parse_response_body(body, content_type)
            call.response_body_parsed = body_info.parsed

            # Mask sensitive data
            call = self.masker.mask_call(call)

    def capture_error(
        self,
        method: str,
        url: str,
        error: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> str:
        """Capture a failed request"""
        call = CapturedHTTPCall(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            method=method.upper(),
            url=url,
            path=self.parser.extract_path_from_url(url),
            query_params=self.parser.extract_query_params(url),
            headers=headers or {},
            error=error,
            response_status=0,
            triggered_by=self.current_ui_action.id if self.current_ui_action else None,
        )

        self.session.http_calls.append(call)
        return call.id

    def get_calls_for_ui_action(self, ui_action_id: str) -> List[CapturedHTTPCall]:
        """Get all API calls triggered by a specific UI action"""
        return [c for c in self.session.http_calls if c.triggered_by == ui_action_id]

    def get_successful_calls(self) -> List[CapturedHTTPCall]:
        """Get all successful API calls"""
        return [c for c in self.session.http_calls if 200 <= c.response_status < 300]

    def get_failed_calls(self) -> List[CapturedHTTPCall]:
        """Get all failed API calls"""
        return [c for c in self.session.http_calls if c.response_status >= 400 or c.error]

    def filter_by_path(self, path_pattern: str) -> List[CapturedHTTPCall]:
        """Filter calls by path pattern"""
        import re

        pattern = re.compile(path_pattern)
        return [c for c in self.session.http_calls if pattern.search(c.path)]

    def filter_by_method(self, method: str) -> List[CapturedHTTPCall]:
        """Filter calls by HTTP method"""
        return [c for c in self.session.http_calls if c.method == method.upper()]

    def get_timing_summary(self) -> Dict[str, Any]:
        """Get timing summary for all calls"""
        calls = self.session.http_calls
        if not calls:
            return {}

        durations = [c.duration_ms for c in calls if c.duration_ms > 0]

        return {
            "total_calls": len(calls),
            "successful_calls": len(self.get_successful_calls()),
            "failed_calls": len(self.get_failed_calls()),
            "average_duration_ms": sum(durations) / len(durations) if durations else 0,
            "min_duration_ms": min(durations) if durations else 0,
            "max_duration_ms": max(durations) if durations else 0,
            "total_duration_ms": sum(durations),
        }

    def export_to_json(self, file_path: str) -> None:
        """Export captured session to JSON file"""
        from dataclasses import asdict

        data = {
            "session_id": self.session.session_id,
            "start_time": self.session.start_time.isoformat(),
            "end_time": self.session.end_time.isoformat() if self.session.end_time else None,
            "calls": [
                {
                    **asdict(call),
                    "timestamp": call.timestamp.isoformat(),
                }
                for call in self.session.http_calls
            ],
            "ui_interactions": [
                {
                    **asdict(ui),
                    "timestamp": ui.timestamp.isoformat(),
                }
                for ui in self.session.ui_interactions
            ],
        }

        Path(file_path).write_text(json.dumps(data, indent=2), encoding="utf-8")
