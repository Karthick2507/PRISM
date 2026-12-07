"""Data models for API Pattern Extractor (FLAW #4)"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class RequestFormat(Enum):
    """Request format types"""
    JSON = "json"
    FORM_DATA = "form_data"
    XML = "xml"
    BINARY = "binary"
    TEXT = "text"
    MIXED = "mixed"


class PaginationStyle(Enum):
    """Pagination strategy types"""
    LIMIT_OFFSET = "limit_offset"
    PAGE_SIZE = "page_size"
    CURSOR = "cursor"
    NONE = "none"


class TimestampFormat(Enum):
    """Timestamp format types"""
    ISO8601 = "iso8601"
    UNIX = "unix"
    UNIX_MS = "unix_ms"
    CUSTOM = "custom"
    MIXED = "mixed"
    NONE = "none"


class NamingStyle(Enum):
    """Parameter naming convention types"""
    SNAKE_CASE = "snake_case"
    CAMEL_CASE = "camel_case"
    PASCAL_CASE = "pascal_case"
    KEBAB_CASE = "kebab_case"
    MIXED = "mixed"


@dataclass
class ResponseWrapperPattern:
    """Detected response wrapper pattern"""
    has_wrapper: bool = False
    wrapper_key: Optional[str] = None
    success_field: Optional[str] = None
    error_field: Optional[str] = None
    data_field: Optional[str] = None
    message_field: Optional[str] = None


@dataclass
class ErrorFormat:
    """Detected error format pattern"""
    uses_error_wrapper: bool = False
    error_field_name: str = "error"
    message_field_name: str = "message"
    includes_error_code: bool = False
    includes_field_errors: bool = False
    error_code_field: Optional[str] = None
    validation_errors_field: Optional[str] = None


@dataclass
class PaginationPattern:
    """Detected pagination pattern"""
    style: PaginationStyle = PaginationStyle.NONE
    limit_param: Optional[str] = None
    offset_param: Optional[str] = None
    page_param: Optional[str] = None
    size_param: Optional[str] = None
    cursor_param: Optional[str] = None
    sort_param: Optional[str] = None
    order_param: Optional[str] = None


@dataclass
class APIConventions:
    """Extracted API conventions and patterns"""
    # Request Conventions
    request_format: RequestFormat = RequestFormat.JSON
    parameter_naming: NamingStyle = NamingStyle.CAMEL_CASE
    required_headers: List[str] = field(default_factory=list)
    common_query_params: List[str] = field(default_factory=list)

    # Response Conventions
    response_wrapper: ResponseWrapperPattern = field(default_factory=ResponseWrapperPattern)
    error_format: ErrorFormat = field(default_factory=ErrorFormat)
    timestamp_format: TimestampFormat = TimestampFormat.ISO8601

    # Pagination
    pagination: PaginationPattern = field(default_factory=PaginationPattern)

    # API Specific
    api_version_location: Optional[str] = None  # header, url path, query param
    rate_limiting_headers: List[str] = field(default_factory=list)
    caching_strategy: Optional[str] = None
    content_type_header: str = "application/json"

    # Analysis metadata
    total_endpoints_analyzed: int = 0
    confidence_score: float = 0.0  # 0.0-1.0 based on how consistent patterns are
    analysis_notes: List[str] = field(default_factory=list)


@dataclass
class NamingAnalysis:
    """Results of naming convention analysis"""
    parameter_style: NamingStyle
    response_field_style: NamingStyle
    path_resource_style: NamingStyle
    consistency_score: float  # 0.0-1.0 (1.0 = all same style)
