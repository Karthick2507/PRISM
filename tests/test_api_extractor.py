"""Tests for API Pattern Extractor (FLAW #4)"""

import pytest

from prism.api_scanner import DiscoveredAPIEndpoint, APIParameter, APIScanResult
from prism.api_extractor import (
    APIPatternExtractor,
    RequestResponseAnalyzer,
    PaginationDetector,
    NamingConventionDetector,
    HeaderAnalyzer,
    RequestFormat,
    PaginationStyle,
    NamingStyle,
    TimestampFormat,
)


@pytest.fixture
def sample_endpoints():
    """Create sample endpoints for testing"""
    endpoints = [
        DiscoveredAPIEndpoint(
            method="GET",
            path="/api/users",
            parameters=[
                APIParameter("limit", "query", "integer"),
                APIParameter("offset", "query", "integer"),
            ],
            response_body={"data": [{"id": 1, "user_name": "john"}], "success": True},
            headers={"Authorization": "Bearer", "Content-Type": "application/json"},
        ),
        DiscoveredAPIEndpoint(
            method="POST",
            path="/api/users",
            parameters=[
                APIParameter("user_name", "body", "string"),
                APIParameter("email_address", "body", "string"),
            ],
            request_body={"user_name": "jane", "email_address": "jane@example.com"},
            response_body={"data": {"id": 2, "user_name": "jane"}, "success": True},
            headers={"Authorization": "Bearer", "Content-Type": "application/json"},
        ),
        DiscoveredAPIEndpoint(
            method="GET",
            path="/api/users/{id}",
            parameters=[APIParameter("id", "path", "string")],
            response_body={"data": {"id": 1, "user_name": "john"}},
            headers={"Authorization": "Bearer", "Content-Type": "application/json"},
        ),
    ]
    return endpoints


class TestRequestResponseAnalyzer:
    """Test request/response format analysis"""

    def test_analyze_json_format(self, sample_endpoints):
        """Test detecting JSON request format"""
        analyzer = RequestResponseAnalyzer()
        fmt = analyzer.analyze_request_formats(sample_endpoints)
        assert fmt == RequestFormat.JSON

    def test_analyze_response_wrapper(self, sample_endpoints):
        """Test detecting response wrapper pattern"""
        analyzer = RequestResponseAnalyzer()
        wrapper = analyzer.analyze_response_wrapper(sample_endpoints)

        assert wrapper.has_wrapper is True
        assert wrapper.wrapper_key == "data"
        assert wrapper.success_field == "success"

    def test_analyze_error_format(self, sample_endpoints):
        """Test error format analysis"""
        analyzer = RequestResponseAnalyzer()
        error_format = analyzer.analyze_error_format(sample_endpoints)

        assert error_format.uses_error_wrapper is not None
        assert error_format.error_field_name is not None

    def test_analyze_content_types(self, sample_endpoints):
        """Test content type analysis"""
        analyzer = RequestResponseAnalyzer()
        content_type = analyzer.analyze_content_types(sample_endpoints)
        assert "application/json" in content_type or content_type == "application/json"


class TestPaginationDetector:
    """Test pagination detection"""

    def test_detect_limit_offset_pagination(self):
        """Test detecting limit/offset pagination"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                parameters=[
                    APIParameter("limit", "query", "integer"),
                    APIParameter("offset", "query", "integer"),
                ],
            )
        ]

        detector = PaginationDetector()
        style = detector.detect_pagination_style(endpoints)
        assert style == PaginationStyle.LIMIT_OFFSET

    def test_detect_page_size_pagination(self):
        """Test detecting page/size pagination"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                parameters=[
                    APIParameter("page", "query", "integer"),
                    APIParameter("size", "query", "integer"),
                ],
            )
        ]

        detector = PaginationDetector()
        style = detector.detect_pagination_style(endpoints)
        assert style == PaginationStyle.PAGE_SIZE

    def test_detect_cursor_pagination(self):
        """Test detecting cursor-based pagination"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                parameters=[APIParameter("cursor", "query", "string")],
            )
        ]

        detector = PaginationDetector()
        style = detector.detect_pagination_style(endpoints)
        assert style == PaginationStyle.CURSOR

    def test_detect_no_pagination(self):
        """Test when no pagination detected"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/status",
                parameters=[],
            )
        ]

        detector = PaginationDetector()
        style = detector.detect_pagination_style(endpoints)
        assert style == PaginationStyle.NONE

    def test_extract_pagination_params(self, sample_endpoints):
        """Test extracting pagination parameter names"""
        detector = PaginationDetector()
        pattern = detector.extract_pagination_params(sample_endpoints)

        assert pattern.style == PaginationStyle.LIMIT_OFFSET
        assert pattern.limit_param == "limit"
        assert pattern.offset_param == "offset"


class TestNamingConventionDetector:
    """Test naming convention detection"""

    def test_detect_snake_case(self):
        """Test detecting snake_case naming"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                parameters=[
                    APIParameter("user_id", "query", "string"),
                    APIParameter("first_name", "query", "string"),
                ],
            )
        ]

        detector = NamingConventionDetector()
        style = detector.detect_parameter_naming(endpoints)
        assert style == NamingStyle.SNAKE_CASE

    def test_detect_camel_case(self):
        """Test detecting camelCase naming"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                parameters=[
                    APIParameter("userId", "query", "string"),
                    APIParameter("firstName", "query", "string"),
                ],
            )
        ]

        detector = NamingConventionDetector()
        style = detector.detect_parameter_naming(endpoints)
        assert style == NamingStyle.CAMEL_CASE

    def test_detect_mixed_naming(self):
        """Test detecting mixed naming convention"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                parameters=[
                    APIParameter("userId", "query", "string"),
                    APIParameter("first_name", "query", "string"),
                    APIParameter("LastName", "query", "string"),
                ],
            )
        ]

        detector = NamingConventionDetector()
        style = detector.detect_parameter_naming(endpoints)
        assert style == NamingStyle.MIXED

    def test_analyze_response_field_naming(self, sample_endpoints):
        """Test analyzing response field naming"""
        detector = NamingConventionDetector()
        style = detector.analyze_response_field_naming(sample_endpoints)

        # Should detect snake_case from user_name, etc.
        assert style in {NamingStyle.SNAKE_CASE, NamingStyle.CAMEL_CASE}

    def test_analyze_path_resource_naming(self, sample_endpoints):
        """Test analyzing path resource naming"""
        detector = NamingConventionDetector()
        style = detector.analyze_path_resource_naming(sample_endpoints)

        # Should detect lowercase (users, api)
        assert style is not None

    def test_analyze_all_naming(self, sample_endpoints):
        """Test comprehensive naming analysis"""
        detector = NamingConventionDetector()
        analysis = detector.analyze_all_naming(sample_endpoints)

        assert analysis.parameter_style is not None
        assert analysis.response_field_style is not None
        assert analysis.path_resource_style is not None
        assert 0 <= analysis.consistency_score <= 1.0


class TestHeaderAnalyzer:
    """Test header analysis"""

    def test_extract_required_headers(self, sample_endpoints):
        """Test extracting required headers"""
        analyzer = HeaderAnalyzer()
        headers = analyzer.extract_required_headers(sample_endpoints)

        assert isinstance(headers, list)
        # Authorization and Content-Type should be present in all endpoints
        assert len(headers) > 0

    def test_extract_common_query_params(self, sample_endpoints):
        """Test extracting common query parameters"""
        analyzer = HeaderAnalyzer()
        params = analyzer.extract_common_query_params(sample_endpoints)

        assert isinstance(params, list)

    def test_extract_rate_limiting_headers(self):
        """Test extracting rate limiting headers"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/users",
                headers={
                    "X-RateLimit-Limit": "100",
                    "X-RateLimit-Remaining": "99",
                    "X-RateLimit-Reset": "1234567890",
                },
            )
        ]

        analyzer = HeaderAnalyzer()
        headers = analyzer.extract_rate_limiting_headers(endpoints)

        assert len(headers) > 0
        assert any("ratelimit" in h.lower() or "rate-limit" in h.lower() for h in headers)


class TestAPIPatternExtractor:
    """Test main API Pattern Extractor"""

    def test_extract_conventions_basic(self, sample_endpoints):
        """Test extracting conventions from endpoints"""
        scan_result = APIScanResult(endpoints=sample_endpoints)
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.total_endpoints_analyzed == len(sample_endpoints)
        assert conventions.request_format == RequestFormat.JSON
        assert conventions.response_wrapper.has_wrapper is True
        assert 0 <= conventions.confidence_score <= 1.0

    def test_extract_pagination_conventions(self, sample_endpoints):
        """Test extracting pagination conventions"""
        scan_result = APIScanResult(endpoints=sample_endpoints)
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.pagination.style == PaginationStyle.LIMIT_OFFSET
        assert conventions.pagination.limit_param == "limit"
        assert conventions.pagination.offset_param == "offset"

    def test_extract_naming_conventions(self, sample_endpoints):
        """Test extracting naming conventions"""
        scan_result = APIScanResult(endpoints=sample_endpoints)
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.parameter_naming in {
            NamingStyle.SNAKE_CASE,
            NamingStyle.CAMEL_CASE,
            NamingStyle.MIXED,
        }

    def test_extract_header_conventions(self, sample_endpoints):
        """Test extracting header conventions"""
        scan_result = APIScanResult(endpoints=sample_endpoints)
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert isinstance(conventions.required_headers, list)
        assert isinstance(conventions.common_query_params, list)

    def test_detect_version_location(self, sample_endpoints):
        """Test detecting API version location"""
        # Add version to path
        endpoints = sample_endpoints.copy()
        endpoints[0].path = "/api/v1/users"

        scan_result = APIScanResult(endpoints=endpoints)
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.api_version_location == "url_path"

    def test_analysis_notes_generation(self, sample_endpoints):
        """Test that analysis notes are generated"""
        scan_result = APIScanResult(endpoints=sample_endpoints)
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert isinstance(conventions.analysis_notes, list)

    def test_empty_endpoints(self):
        """Test with empty endpoints"""
        scan_result = APIScanResult(endpoints=[])
        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.total_endpoints_analyzed == 0
        assert conventions.request_format == RequestFormat.JSON


class TestTimestampFormatDetection:
    """Test timestamp format detection"""

    def test_detect_iso8601_timestamp(self):
        """Test detecting ISO8601 timestamps"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/events",
                response_body={"created_at": "2024-01-15T10:30:00Z"},
            )
        ]

        extractor = APIPatternExtractor()
        scan_result = APIScanResult(endpoints=endpoints)
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.timestamp_format in {
            TimestampFormat.ISO8601,
            TimestampFormat.CUSTOM,
        }

    def test_detect_unix_timestamp(self):
        """Test detecting Unix timestamps"""
        endpoints = [
            DiscoveredAPIEndpoint(
                method="GET",
                path="/api/events",
                response_body={"created_at": 1705316400},
            )
        ]

        extractor = APIPatternExtractor()
        scan_result = APIScanResult(endpoints=endpoints)
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.timestamp_format in {
            TimestampFormat.UNIX,
            TimestampFormat.UNIX_MS,
        }


class TestIntegrationWithScanner:
    """Test integration with API Scanner output"""

    def test_extract_conventions_from_scan_result(self, sample_endpoints):
        """Test extracting conventions from full scan result"""
        scan_result = APIScanResult(
            endpoints=sample_endpoints,
            languages_found=["Python", "JavaScript"],
            client_libraries={"requests": ["api.py"], "axios": ["api.js"]},
            total_endpoints=len(sample_endpoints),
        )

        extractor = APIPatternExtractor()
        conventions = extractor.extract_conventions(scan_result)

        assert conventions.total_endpoints_analyzed == len(sample_endpoints)
        assert conventions.response_wrapper.has_wrapper is True
