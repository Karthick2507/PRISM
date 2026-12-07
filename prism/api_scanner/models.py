"""Data models for API Scanner (FLAW #3)"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class AuthScheme(Enum):
    """Authentication scheme types"""
    NONE = "none"
    BEARER_TOKEN = "bearer"
    API_KEY = "api_key"
    BASIC_AUTH = "basic"
    OAUTH2 = "oauth2"
    CUSTOM = "custom"


@dataclass
class APIParameter:
    """Represents an API parameter (query, path, body, header)"""
    name: str
    param_type: str  # query, path, body, header
    data_type: str  # string, integer, boolean, object, array
    required: bool = False
    description: Optional[str] = None
    example: Optional[Any] = None


@dataclass
class DiscoveredAPIEndpoint:
    """Represents a discovered API endpoint"""
    method: str  # GET, POST, PUT, DELETE, PATCH
    path: str  # /api/users, /api/users/{id}
    description: Optional[str] = None
    parameters: List[APIParameter] = field(default_factory=list)
    request_body: Optional[Dict] = None
    response_body: Optional[Dict] = None
    headers: Dict[str, str] = field(default_factory=dict)
    auth_type: str = "none"  # Bearer, ApiKey, OAuth2, Basic
    frequency: int = 1  # How many times in codebase
    source_files: List[str] = field(default_factory=list)  # Files where found
    line_numbers: List[int] = field(default_factory=list)  # Line numbers


@dataclass
class AuthSource:
    """Where authentication credentials come from"""
    env_var: Optional[str] = None
    config_file: Optional[str] = None
    hardcoded: bool = False
    variable_name: Optional[str] = None


@dataclass
class APIScanResult:
    """Complete result of API scanning"""
    endpoints: List[DiscoveredAPIEndpoint] = field(default_factory=list)
    base_urls: List[str] = field(default_factory=list)
    client_libraries: Dict[str, List[str]] = field(default_factory=dict)  # {library: [files]}
    auth_schemes: Dict[str, AuthScheme] = field(default_factory=dict)  # {endpoint: scheme}
    auth_sources: Dict[str, AuthSource] = field(default_factory=dict)  # {endpoint: source}
    common_patterns: Dict[str, Any] = field(default_factory=dict)
    total_endpoints: int = 0
    languages_found: List[str] = field(default_factory=list)
    scan_timestamp: datetime = field(default_factory=datetime.now)
    codebase_root: Optional[str] = None
