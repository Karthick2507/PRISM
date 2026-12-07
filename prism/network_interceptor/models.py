"""Data models for Network Interceptor (FLAW #11)"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class HTTPMethod(Enum):
    """HTTP request methods"""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class ContentType(Enum):
    """Content type constants"""
    JSON = "application/json"
    FORM_URLENCODED = "application/x-www-form-urlencoded"
    MULTIPART = "multipart/form-data"
    XML = "application/xml"
    TEXT = "text/plain"
    HTML = "text/html"


@dataclass
class CapturedHTTPCall:
    """Represents a captured HTTP request/response pair"""
    id: str  # Unique ID for correlation
    timestamp: datetime
    method: str  # GET, POST, etc.
    url: str  # Full URL
    path: str = ""  # /api/users
    query_params: Dict[str, str] = field(default_factory=dict)
    path_params: Dict[str, str] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    request_body: Optional[str] = None  # JSON/form data
    request_body_parsed: Optional[Dict[str, Any]] = None

    # Response details
    response_status: int = 0
    response_headers: Dict[str, str] = field(default_factory=dict)
    response_body: Optional[str] = None
    response_body_parsed: Optional[Dict[str, Any]] = None

    # Timing
    duration_ms: int = 0

    # Error handling
    error: Optional[str] = None

    # Correlation metadata
    triggered_by: Optional[str] = None  # UI action ID that triggered this
    ui_selector: Optional[str] = None  # Element clicked/filled

    # Additional metadata
    is_api_call: bool = True
    is_xhr: bool = False
    is_fetch: bool = False
    tags: List[str] = field(default_factory=list)


@dataclass
class UIInteraction:
    """Represents a user interaction in the UI"""
    id: str
    type: str  # click, fill, navigate, select, etc.
    selector: str  # CSS selector or XPath
    value: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    success: bool = True
    description: Optional[str] = None


@dataclass
class Correlation:
    """Links UI action to API calls"""
    ui_action_id: str  # Which UI action
    api_call_ids: List[str] = field(default_factory=list)  # Which API calls it triggered
    causality_confidence: float = 0.0  # 0.0-1.0 confidence score
    execution_order: List[str] = field(default_factory=list)  # Order of API calls
    delay_ms: int = 0  # Time between UI action and first API call
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NetworkCaptureSession:
    """Complete network capture session"""
    session_id: str
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    http_calls: List[CapturedHTTPCall] = field(default_factory=list)
    ui_interactions: List[UIInteraction] = field(default_factory=list)
    correlations: List[Correlation] = field(default_factory=list)

    # Metadata
    browser_type: str = "chromium"  # chromium, firefox, webkit
    base_url: str = ""
    total_requests: int = 0
    total_responses: int = 0
    total_errors: int = 0
    total_duration_ms: int = 0


@dataclass
class RequestBodyInfo:
    """Information about parsed request body"""
    content_type: str
    raw: str
    parsed: Optional[Dict[str, Any]] = None
    is_valid_json: bool = False
    encoding: str = "utf-8"


@dataclass
class ResponseBodyInfo:
    """Information about parsed response body"""
    content_type: str
    raw: str
    parsed: Optional[Dict[str, Any]] = None
    is_valid_json: bool = False
    size_bytes: int = 0
    encoding: str = "utf-8"
