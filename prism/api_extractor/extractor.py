"""API Pattern Extractor - Analyzes and extracts API conventions (FLAW #4)"""

import re
import json
from typing import Dict, List, Optional, Any, Set
from collections import defaultdict, Counter

from prism.api_scanner import DiscoveredAPIEndpoint, APIScanResult

from .models import (
    APIConventions,
    RequestFormat,
    PaginationStyle,
    TimestampFormat,
    NamingStyle,
    ResponseWrapperPattern,
    ErrorFormat,
    PaginationPattern,
    NamingAnalysis,
)


class RequestResponseAnalyzer:
    """Analyze request and response formats"""

    def analyze_request_formats(self, endpoints: List[DiscoveredAPIEndpoint]) -> RequestFormat:
        """Determine how requests are formatted"""
        formats: Dict[RequestFormat, int] = defaultdict(int)

        for endpoint in endpoints:
            if endpoint.request_body:
                if isinstance(endpoint.request_body, dict):
                    formats[RequestFormat.JSON] += 1
                elif isinstance(endpoint.request_body, (list, str)):
                    if "form" in str(endpoint.request_body).lower():
                        formats[RequestFormat.FORM_DATA] += 1
                    elif "<" in str(endpoint.request_body):
                        formats[RequestFormat.XML] += 1
                    else:
                        formats[RequestFormat.TEXT] += 1

        if not formats:
            return RequestFormat.JSON

        return max(formats.items(), key=lambda x: x[1])[0]

    def analyze_response_wrapper(
        self, endpoints: List[DiscoveredAPIEndpoint]
    ) -> ResponseWrapperPattern:
        """Detect response wrapper pattern"""
        pattern = ResponseWrapperPattern()
        wrapper_field_counts = Counter()
        success_field_counts = Counter()
        error_field_counts = Counter()
        data_field_counts = Counter()
        message_field_counts = Counter()

        for endpoint in endpoints:
            if endpoint.response_body and isinstance(endpoint.response_body, dict):
                keys = set(endpoint.response_body.keys())

                # Track wrapper patterns
                for key in keys:
                    if key in {"data", "result", "payload", "content", "body"}:
                        wrapper_field_counts[key] += 1
                        pattern.has_wrapper = True

                    if key in {"success", "ok", "status", "code"}:
                        success_field_counts[key] += 1

                    if key in {"error", "err", "exception", "fault"}:
                        error_field_counts[key] += 1

                    if key in {"message", "msg", "description"}:
                        message_field_counts[key] += 1

        # Set most common fields
        if wrapper_field_counts:
            pattern.wrapper_key = wrapper_field_counts.most_common(1)[0][0]
            pattern.data_field = pattern.wrapper_key

        if success_field_counts:
            pattern.success_field = success_field_counts.most_common(1)[0][0]

        if error_field_counts:
            pattern.error_field = error_field_counts.most_common(1)[0][0]

        if message_field_counts:
            pattern.message_field = message_field_counts.most_common(1)[0][0]

        return pattern

    def analyze_error_format(self, endpoints: List[DiscoveredAPIEndpoint]) -> ErrorFormat:
        """Detect error response format"""
        error_format = ErrorFormat()
        has_error_wrapper = 0
        has_error_code = 0
        has_field_errors = 0

        for endpoint in endpoints:
            if endpoint.response_body and isinstance(endpoint.response_body, dict):
                keys = set(endpoint.response_body.keys())

                # Check for error patterns
                if any(k in keys for k in {"error", "err", "exception"}):
                    has_error_wrapper += 1
                    error_format.uses_error_wrapper = True

                if any(k in keys for k in {"code", "error_code", "status"}):
                    has_error_code += 1
                    error_format.includes_error_code = True

                if any(
                    k in keys for k in {"errors", "validation_errors", "field_errors", "details"}
                ):
                    has_field_errors += 1
                    error_format.includes_field_errors = True

        # Set error format details
        if error_format.uses_error_wrapper:
            error_format.error_field_name = "error"
            error_format.message_field_name = "message"

        if error_format.includes_field_errors:
            error_format.validation_errors_field = "errors"

        return error_format

    def analyze_content_types(self, endpoints: List[DiscoveredAPIEndpoint]) -> str:
        """Analyze common Content-Type headers"""
        content_types = Counter()

        for endpoint in endpoints:
            for header_name, header_value in endpoint.headers.items():
                if header_name.lower() == "content-type":
                    content_types[header_value] += 1

        if content_types:
            return content_types.most_common(1)[0][0]

        return "application/json"


class PaginationDetector:
    """Detect pagination strategies"""

    def detect_pagination_style(self, endpoints: List[DiscoveredAPIEndpoint]) -> PaginationStyle:
        """Detect pagination strategy used"""
        for endpoint in endpoints:
            # Check for limit/offset parameters
            if self._has_param(endpoint, "limit") and self._has_param(endpoint, "offset"):
                return PaginationStyle.LIMIT_OFFSET

            # Check for page/size parameters
            if self._has_param(endpoint, "page") and self._has_param(endpoint, "size"):
                return PaginationStyle.PAGE_SIZE

            # Check for cursor
            if self._has_param(endpoint, "cursor") or self._has_param(endpoint, "next_token"):
                return PaginationStyle.CURSOR

        return PaginationStyle.NONE

    @staticmethod
    def _has_param(endpoint: DiscoveredAPIEndpoint, param_name: str) -> bool:
        """Check if endpoint has a parameter"""
        return any(param.name == param_name for param in endpoint.parameters)

    def extract_pagination_params(self, endpoints: List[DiscoveredAPIEndpoint]) -> PaginationPattern:
        """Extract actual parameter names used for pagination"""
        pattern = PaginationPattern()

        for endpoint in endpoints:
            for param in endpoint.parameters:
                name_lower = param.name.lower()

                if "limit" in name_lower:
                    pattern.limit_param = param.name
                elif "offset" in name_lower:
                    pattern.offset_param = param.name
                elif "page" in name_lower:
                    pattern.page_param = param.name
                elif "size" in name_lower or "per_page" in name_lower:
                    pattern.size_param = param.name
                elif "cursor" in name_lower:
                    pattern.cursor_param = param.name
                elif "sort" in name_lower:
                    pattern.sort_param = param.name
                elif "order" in name_lower:
                    pattern.order_param = param.name

        # Set pagination style based on detected parameters
        if pattern.limit_param and pattern.offset_param:
            pattern.style = PaginationStyle.LIMIT_OFFSET
        elif pattern.page_param and pattern.size_param:
            pattern.style = PaginationStyle.PAGE_SIZE
        elif pattern.cursor_param:
            pattern.style = PaginationStyle.CURSOR

        return pattern


class NamingConventionDetector:
    """Detect naming conventions in API"""

    def detect_parameter_naming(self, endpoints: List[DiscoveredAPIEndpoint]) -> NamingStyle:
        """Detect parameter naming convention"""
        naming_styles = {
            NamingStyle.SNAKE_CASE: 0,
            NamingStyle.CAMEL_CASE: 0,
            NamingStyle.PASCAL_CASE: 0,
            NamingStyle.KEBAB_CASE: 0,
        }

        total_params = 0
        for endpoint in endpoints:
            for param in endpoint.parameters:
                total_params += 1
                style = self._classify_name_style(param.name)
                naming_styles[style] += 1

        if total_params == 0:
            return NamingStyle.CAMEL_CASE

        # Return most common (need majority for consistency)
        most_common_style = max(naming_styles.items(), key=lambda x: x[1])[0]
        most_common_count = naming_styles[most_common_style]

        # If no clear winner (less than 60%), return MIXED
        if most_common_count < total_params * 0.6:
            return NamingStyle.MIXED

        return most_common_style

    def analyze_response_field_naming(
        self, endpoints: List[DiscoveredAPIEndpoint]
    ) -> NamingStyle:
        """Detect naming convention in response fields"""
        field_names = set()

        for endpoint in endpoints:
            if endpoint.response_body and isinstance(endpoint.response_body, dict):
                field_names.update(endpoint.response_body.keys())

        if not field_names:
            return NamingStyle.CAMEL_CASE

        naming_styles = defaultdict(int)
        for field_name in field_names:
            style = self._classify_name_style(field_name)
            naming_styles[style] += 1

        return max(naming_styles.items(), key=lambda x: x[1])[0]

    def analyze_path_resource_naming(self, endpoints: List[DiscoveredAPIEndpoint]) -> NamingStyle:
        """Detect naming convention in path resources"""
        resource_names = set()

        for endpoint in endpoints:
            # Extract resource names from path
            parts = endpoint.path.split("/")
            for part in parts:
                if part and not part.startswith("{"):
                    resource_names.add(part)

        if not resource_names:
            return NamingStyle.SNAKE_CASE

        naming_styles = defaultdict(int)
        for name in resource_names:
            style = self._classify_name_style(name)
            naming_styles[style] += 1

        return max(naming_styles.items(), key=lambda x: x[1])[0]

    def analyze_all_naming(self, endpoints: List[DiscoveredAPIEndpoint]) -> NamingAnalysis:
        """Analyze naming conventions across all aspects"""
        param_style = self.detect_parameter_naming(endpoints)
        response_style = self.analyze_response_field_naming(endpoints)
        path_style = self.analyze_path_resource_naming(endpoints)

        # Calculate consistency
        consistency = 0.0
        if param_style == response_style == path_style:
            consistency = 1.0
        elif param_style == response_style or param_style == path_style:
            consistency = 0.66
        else:
            consistency = 0.33

        return NamingAnalysis(
            parameter_style=param_style,
            response_field_style=response_style,
            path_resource_style=path_style,
            consistency_score=consistency,
        )

    @staticmethod
    def _classify_name_style(name: str) -> NamingStyle:
        """Classify a single name's style"""
        if "-" in name:
            return NamingStyle.KEBAB_CASE
        elif "_" in name:
            return NamingStyle.SNAKE_CASE
        elif name and name[0].isupper():
            return NamingStyle.PASCAL_CASE
        else:
            return NamingStyle.CAMEL_CASE


class HeaderAnalyzer:
    """Analyze HTTP headers"""

    def extract_required_headers(self, endpoints: List[DiscoveredAPIEndpoint]) -> List[str]:
        """Extract headers that appear in all/most endpoints"""
        header_frequency = Counter()

        for endpoint in endpoints:
            for header_name in endpoint.headers.keys():
                header_frequency[header_name] += 1

        if not endpoints:
            return []

        # Headers present in 70%+ of endpoints are "required"
        threshold = len(endpoints) * 0.7
        required = [
            header for header, count in header_frequency.items() if count >= threshold
        ]

        return required

    def extract_common_query_params(self, endpoints: List[DiscoveredAPIEndpoint]) -> List[str]:
        """Extract query parameters that appear frequently"""
        query_param_frequency = Counter()

        for endpoint in endpoints:
            for param in endpoint.parameters:
                if param.param_type == "query":
                    query_param_frequency[param.name] += 1

        if not endpoints:
            return []

        # Params present in 50%+ of endpoints are "common"
        threshold = len(endpoints) * 0.5
        common = [param for param, count in query_param_frequency.items() if count >= threshold]

        return common

    def extract_rate_limiting_headers(self, endpoints: List[DiscoveredAPIEndpoint]) -> List[str]:
        """Extract rate limiting headers"""
        rate_limiting_headers = set()
        common_rate_limit_headers = {
            "x-ratelimit-limit",
            "x-ratelimit-remaining",
            "x-ratelimit-reset",
            "ratelimit-limit",
            "ratelimit-remaining",
            "ratelimit-reset",
            "x-rate-limit-limit",
            "x-rate-limit-remaining",
            "x-rate-limit-reset",
            "retry-after",
        }

        for endpoint in endpoints:
            for header_name in endpoint.headers.keys():
                if header_name.lower() in common_rate_limit_headers:
                    rate_limiting_headers.add(header_name)

        return list(rate_limiting_headers)


class TimestampFormatDetector:
    """Detect timestamp format used in API"""

    def detect_timestamp_format(self, endpoints: List[DiscoveredAPIEndpoint]) -> TimestampFormat:
        """Detect timestamp format"""
        timestamp_formats = Counter()

        for endpoint in endpoints:
            if endpoint.response_body and isinstance(endpoint.response_body, dict):
                for field_name, field_value in endpoint.response_body.items():
                    if isinstance(field_value, (int, str)):
                        fmt = self._classify_timestamp_format(field_value)
                        if fmt != TimestampFormat.NONE:
                            timestamp_formats[fmt] += 1

        if timestamp_formats:
            return timestamp_formats.most_common(1)[0][0]

        return TimestampFormat.ISO8601

    @staticmethod
    def _classify_timestamp_format(value: Any) -> TimestampFormat:
        """Classify a timestamp value's format"""
        if isinstance(value, int):
            if value > 1000000000 and value < 9999999999:
                return TimestampFormat.UNIX
            elif value > 1000000000000:
                return TimestampFormat.UNIX_MS

        elif isinstance(value, str):
            # ISO8601 format
            if re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", value):
                return TimestampFormat.ISO8601
            # Custom formats
            elif re.match(r"\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}", value):
                return TimestampFormat.CUSTOM

        return TimestampFormat.NONE


class APIPatternExtractor:
    """Main API Pattern Extractor - extracts all API conventions"""

    def __init__(self):
        self.request_analyzer = RequestResponseAnalyzer()
        self.pagination_detector = PaginationDetector()
        self.naming_detector = NamingConventionDetector()
        self.header_analyzer = HeaderAnalyzer()
        self.timestamp_detector = TimestampFormatDetector()

    def extract_conventions(self, scan_result: APIScanResult) -> APIConventions:
        """Extract all API conventions from scan results"""
        endpoints = scan_result.endpoints

        if not endpoints:
            return APIConventions()

        # Extract all conventions
        request_format = self.request_analyzer.analyze_request_formats(endpoints)
        response_wrapper = self.request_analyzer.analyze_response_wrapper(endpoints)
        error_format = self.request_analyzer.analyze_error_format(endpoints)

        naming_analysis = self.naming_detector.analyze_all_naming(endpoints)
        pagination = self.pagination_detector.extract_pagination_params(endpoints)

        required_headers = self.header_analyzer.extract_required_headers(endpoints)
        common_query_params = self.header_analyzer.extract_common_query_params(endpoints)
        rate_limiting_headers = self.header_analyzer.extract_rate_limiting_headers(endpoints)

        timestamp_format = self.timestamp_detector.detect_timestamp_format(endpoints)
        content_type = self.request_analyzer.analyze_content_types(endpoints)

        # Determine API version location
        api_version_location = self._detect_version_location(endpoints)

        # Build conventions object
        conventions = APIConventions(
            request_format=request_format,
            parameter_naming=naming_analysis.parameter_style,
            required_headers=required_headers,
            common_query_params=common_query_params,
            response_wrapper=response_wrapper,
            error_format=error_format,
            timestamp_format=timestamp_format,
            pagination=pagination,
            api_version_location=api_version_location,
            rate_limiting_headers=rate_limiting_headers,
            content_type_header=content_type,
            total_endpoints_analyzed=len(endpoints),
            confidence_score=self._calculate_confidence(
                naming_analysis, response_wrapper, pagination
            ),
        )

        # Add analysis notes
        conventions.analysis_notes = self._generate_analysis_notes(
            conventions, naming_analysis
        )

        return conventions

    def _detect_version_location(self, endpoints: List[DiscoveredAPIEndpoint]) -> Optional[str]:
        """Detect where API version is specified"""
        version_in_path = 0
        version_in_header = 0

        for endpoint in endpoints:
            if re.search(r"/v\d+/", endpoint.path):
                version_in_path += 1

            for header_name in endpoint.headers.keys():
                if "version" in header_name.lower():
                    version_in_header += 1

        if version_in_path > 0:
            return "url_path"
        elif version_in_header > 0:
            return "header"

        return None

    @staticmethod
    def _calculate_confidence(
        naming_analysis: NamingAnalysis,
        response_wrapper: ResponseWrapperPattern,
        pagination: PaginationPattern,
    ) -> float:
        """Calculate confidence score for extracted conventions"""
        confidence = 0.5  # Base confidence

        # Add points for naming consistency
        confidence += naming_analysis.consistency_score * 0.25

        # Add points for wrapper consistency
        if response_wrapper.has_wrapper:
            confidence += 0.15

        # Add points for pagination detection
        if pagination.style != PaginationStyle.NONE:
            confidence += 0.1

        return min(confidence, 1.0)

    @staticmethod
    def _generate_analysis_notes(
        conventions: APIConventions, naming_analysis: NamingAnalysis
    ) -> List[str]:
        """Generate human-readable analysis notes"""
        notes = []

        # Naming notes
        if naming_analysis.consistency_score < 0.7:
            notes.append(
                f"Inconsistent naming conventions detected: params use "
                f"{naming_analysis.parameter_style.value}, responses use "
                f"{naming_analysis.response_field_style.value}"
            )

        # Wrapper notes
        if conventions.response_wrapper.has_wrapper:
            notes.append(
                f"Responses are wrapped with '{conventions.response_wrapper.wrapper_key}' field"
            )

        # Pagination notes
        if conventions.pagination.style != PaginationStyle.NONE:
            notes.append(f"Uses {conventions.pagination.style.value} pagination strategy")

        # Version notes
        if conventions.api_version_location:
            notes.append(f"API version specified in {conventions.api_version_location}")

        return notes
