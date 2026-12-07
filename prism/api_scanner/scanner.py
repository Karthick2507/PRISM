"""API Scanner - Discovers and analyzes API implementations in codebase (FLAW #3)"""

import ast
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from collections import defaultdict

from .models import (
    DiscoveredAPIEndpoint,
    APIParameter,
    APIScanResult,
    AuthScheme,
    AuthSource,
)


class APILibraryDetector:
    """Detect HTTP client libraries in codebase"""

    PATTERNS = {
        "python": {
            "requests": r"import requests|from requests",
            "httpx": r"import httpx|from httpx",
            "aiohttp": r"import aiohttp|from aiohttp",
            "urllib3": r"from urllib3|import urllib3",
            "urllib": r"import urllib|from urllib",
        },
        "javascript": {
            "axios": r"import axios|require.*axios",
            "fetch": r"fetch\s*\(",
            "node-fetch": r"require.*fetch",
            "got": r"require.*got|import.*got",
        },
        "java": {
            "HttpClient": r"HttpClient|RestTemplate",
            "OkHttp": r"OkHttpClient|from okhttp",
            "Retrofit": r"Retrofit|@GET|@POST",
        },
        "csharp": {
            "HttpClient": r"HttpClient|new HttpClient",
            "RestSharp": r"RestClient|from RestSharp",
        },
    }

    def detect_clients(self, codebase: Path) -> Dict[str, List[str]]:
        """
        Scan codebase and find HTTP client usages

        Returns:
        {
            'requests': ['services/api.py', 'utils/http.py'],
            'axios': ['src/api.js', 'src/services/user.js']
        }
        """
        results = defaultdict(list)

        for language, patterns in self.PATTERNS.items():
            for client_name, pattern in patterns.items():
                files = self._find_files_with_pattern(codebase, pattern, language)
                if files:
                    results[client_name].extend(files)

        return dict(results)

    def _find_files_with_pattern(
        self, codebase: Path, pattern: str, language: str
    ) -> List[str]:
        """Find files matching pattern"""
        results = []
        extensions = self._get_extensions_for_language(language)

        for file_path in codebase.rglob("*"):
            if file_path.suffix in extensions and file_path.is_file():
                try:
                    content = file_path.read_text(encoding="utf-8", errors="ignore")
                    if re.search(pattern, content):
                        results.append(str(file_path.relative_to(codebase)))
                except (IOError, OSError):
                    continue

        return results

    @staticmethod
    def _get_extensions_for_language(language: str) -> Set[str]:
        """Get file extensions for language"""
        extensions_map = {
            "python": {".py"},
            "javascript": {".js", ".jsx", ".ts", ".tsx"},
            "java": {".java"},
            "csharp": {".cs"},
        }
        return extensions_map.get(language, set())


class APIEndpointExtractor:
    """Extract API endpoints from client code"""

    def extract_python_endpoints(self, file_path: Path) -> List[DiscoveredAPIEndpoint]:
        """Extract endpoints from Python requests/httpx code"""
        endpoints = []

        try:
            tree = ast.parse(file_path.read_text())
            extractor = _PythonEndpointVisitor(file_path)
            extractor.visit(tree)
            endpoints = extractor.endpoints
        except (SyntaxError, OSError):
            pass

        return endpoints

    def extract_javascript_endpoints(self, file_path: Path) -> List[DiscoveredAPIEndpoint]:
        """Extract endpoints from JavaScript axios/fetch code"""
        endpoints = []
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except (IOError, OSError):
            return endpoints

        line_no = 1

        # Pattern 1: axios.get('/api/users')
        axios_calls = re.finditer(
            r"axios\.(get|post|put|delete|patch)\(['\"]([^'\"]+)['\"]",
            content,
        )
        for match in axios_calls:
            method, path = match.groups()
            line_no = content[: match.start()].count("\n") + 1
            endpoints.append(
                DiscoveredAPIEndpoint(
                    method=method.upper(),
                    path=path,
                    source_files=[str(file_path)],
                    line_numbers=[line_no],
                )
            )

        # Pattern 2: fetch('/api/users', { method: 'POST' })
        fetch_calls = re.finditer(
            r"fetch\(['\"]([^'\"]+)['\"].*?method:\s*['\"]([^'\"]+)['\"]",
            content,
            re.DOTALL,
        )
        for match in fetch_calls:
            path, method = match.groups()
            line_no = content[: match.start()].count("\n") + 1
            endpoints.append(
                DiscoveredAPIEndpoint(
                    method=method.upper(),
                    path=path,
                    source_files=[str(file_path)],
                    line_numbers=[line_no],
                )
            )

        return endpoints

    def extract_java_endpoints(self, file_path: Path) -> List[DiscoveredAPIEndpoint]:
        """Extract endpoints from Java RestTemplate code"""
        endpoints = []
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except (IOError, OSError):
            return endpoints

        mapping_to_method = {
            "GetMapping": "GET",
            "PostMapping": "POST",
            "PutMapping": "PUT",
            "DeleteMapping": "DELETE",
            "PatchMapping": "PATCH",
        }

        # Pattern: @GetMapping("/api/users")
        annotations = re.finditer(
            r"@(GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)\(['\"]([^'\"]+)['\"]",
            content,
        )

        for match in annotations:
            annotation, path = match.groups()
            line_no = content[: match.start()].count("\n") + 1
            method = mapping_to_method.get(annotation, "GET")
            endpoints.append(
                DiscoveredAPIEndpoint(
                    method=method,
                    path=path,
                    source_files=[str(file_path)],
                    line_numbers=[line_no],
                )
            )

        return endpoints

    def extract_csharp_endpoints(self, file_path: Path) -> List[DiscoveredAPIEndpoint]:
        """Extract endpoints from C# HttpClient code"""
        endpoints = []
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except (IOError, OSError):
            return endpoints

        # Pattern: await client.GetAsync("/api/users")
        http_calls = re.finditer(
            r"client\.(GetAsync|PostAsync|PutAsync|DeleteAsync|PatchAsync)\(['\"]([^'\"]+)['\"]",
            content,
        )

        method_map = {
            "GetAsync": "GET",
            "PostAsync": "POST",
            "PutAsync": "PUT",
            "DeleteAsync": "DELETE",
            "PatchAsync": "PATCH",
        }

        for match in http_calls:
            method_call, path = match.groups()
            line_no = content[: match.start()].count("\n") + 1
            method = method_map.get(method_call, "GET")
            endpoints.append(
                DiscoveredAPIEndpoint(
                    method=method,
                    path=path,
                    source_files=[str(file_path)],
                    line_numbers=[line_no],
                )
            )

        return endpoints


class AuthenticationDetector:
    """Detect authentication patterns in API code"""

    def detect_auth_scheme(self, code: str) -> AuthScheme:
        """Detect authentication scheme"""
        if re.search(r"Authorization:\s*Bearer|Bearer\s+", code):
            return AuthScheme.BEARER_TOKEN

        if re.search(r"X-API-Key|api_key|apiKey", code):
            return AuthScheme.API_KEY

        if re.search(r"Authorization:\s*Basic", code):
            return AuthScheme.BASIC_AUTH

        if re.search(r"oauth|oauth2", code, re.IGNORECASE):
            return AuthScheme.OAUTH2

        return AuthScheme.NONE

    def extract_auth_source(self, code: str) -> AuthSource:
        """Extract where auth credentials come from"""
        source = AuthSource()

        # Check environment variables
        env_match = re.search(r"os\.environ\[?['\"]([^'\"]+)['\"]", code)
        if env_match:
            source.env_var = env_match.group(1)

        # Check config files
        config_match = re.search(r'config["\']?\.["\']?([^"\']+)', code)
        if config_match:
            source.config_file = config_match.group(1)

        # Check for hardcoded values
        if re.search(r"['\"][a-zA-Z0-9_]{20,}['\"]", code):
            source.hardcoded = True

        return source


class APIPatternAnalyzer:
    """Analyze common patterns in API usage"""

    def analyze_patterns(self, endpoints: List[DiscoveredAPIEndpoint]) -> Dict[str, Any]:
        """Extract patterns from discovered endpoints"""
        return {
            "base_urls": self._extract_base_urls(endpoints),
            "path_patterns": self._analyze_path_patterns(endpoints),
            "method_distribution": self._analyze_methods(endpoints),
            "parameter_patterns": self._analyze_parameters(endpoints),
        }

    def _extract_base_urls(self, endpoints: List[DiscoveredAPIEndpoint]) -> List[str]:
        """Extract base URLs from endpoints"""
        base_urls = set()
        for endpoint in endpoints:
            # Look for common base URLs
            if endpoint.path.startswith("/api"):
                base_urls.add("https://api.example.com")
        return list(base_urls)

    def _analyze_path_patterns(self, endpoints: List[DiscoveredAPIEndpoint]) -> Dict[str, Any]:
        """Analyze naming patterns in paths"""
        patterns = {
            "plural_resources": set(),
            "parameter_style": set(),
            "max_nesting_level": 0,
            "api_version": None,
        }

        for endpoint in endpoints:
            path_parts = endpoint.path.split("/")
            for part in path_parts:
                if part and not part.startswith("{"):
                    patterns["plural_resources"].add(part)

            # Detect versioning
            if match := re.search(r"/v\d+/", endpoint.path):
                patterns["api_version"] = match.group()

            # Analyze nesting
            nesting_level = len([p for p in path_parts if p.startswith("{")])
            patterns["max_nesting_level"] = max(patterns["max_nesting_level"], nesting_level)

        patterns["plural_resources"] = list(patterns["plural_resources"])
        return patterns

    def _analyze_methods(self, endpoints: List[DiscoveredAPIEndpoint]) -> Dict[str, int]:
        """Analyze HTTP method distribution"""
        distribution = defaultdict(int)
        for endpoint in endpoints:
            distribution[endpoint.method] += 1
        return dict(distribution)

    def _analyze_parameters(
        self, endpoints: List[DiscoveredAPIEndpoint]
    ) -> Dict[str, Any]:
        """Analyze parameter patterns"""
        param_names = set()
        param_types = defaultdict(int)

        for endpoint in endpoints:
            for param in endpoint.parameters:
                param_names.add(param.name)
                param_types[param.param_type] += 1

        return {
            "common_parameters": list(param_names),
            "parameter_types_distribution": dict(param_types),
        }


class APIScanner:
    """Main API Scanner orchestrator"""

    def __init__(self):
        self.library_detector = APILibraryDetector()
        self.endpoint_extractor = APIEndpointExtractor()
        self.auth_detector = AuthenticationDetector()
        self.pattern_analyzer = APIPatternAnalyzer()

    def scan(self, codebase_root: Path) -> APIScanResult:
        """
        Scan codebase for API implementations

        Args:
            codebase_root: Root directory to scan

        Returns:
            APIScanResult with discovered endpoints and patterns
        """
        result = APIScanResult(codebase_root=str(codebase_root))

        # Step 1: Detect client libraries
        client_libraries = self.library_detector.detect_clients(codebase_root)
        result.client_libraries = client_libraries
        result.languages_found = self._detect_languages(codebase_root)

        # Step 2: Extract endpoints
        endpoints = []
        for file_path in self._get_code_files(codebase_root):
            endpoints.extend(self._extract_endpoints_from_file(file_path))

        # Deduplicate and merge endpoints
        endpoints = self._deduplicate_endpoints(endpoints)
        result.endpoints = endpoints
        result.total_endpoints = len(endpoints)

        # Step 3: Detect authentication
        auth_schemes = {}
        auth_sources = {}
        for file_path in self._get_code_files(codebase_root):
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                scheme = self.auth_detector.detect_auth_scheme(content)
                source = self.auth_detector.extract_auth_source(content)
                for endpoint in endpoints:
                    endpoint.auth_type = scheme.value
                    auth_schemes[endpoint.path] = scheme
                    auth_sources[endpoint.path] = source
            except (IOError, OSError):
                continue

        result.auth_schemes = auth_schemes
        result.auth_sources = auth_sources

        # Step 4: Analyze patterns
        result.common_patterns = self.pattern_analyzer.analyze_patterns(endpoints)

        return result

    def _extract_endpoints_from_file(self, file_path: Path) -> List[DiscoveredAPIEndpoint]:
        """Extract endpoints from a single file based on extension"""
        if file_path.suffix == ".py":
            return self.endpoint_extractor.extract_python_endpoints(file_path)
        elif file_path.suffix in {".js", ".ts", ".jsx", ".tsx"}:
            return self.endpoint_extractor.extract_javascript_endpoints(file_path)
        elif file_path.suffix == ".java":
            return self.endpoint_extractor.extract_java_endpoints(file_path)
        elif file_path.suffix == ".cs":
            return self.endpoint_extractor.extract_csharp_endpoints(file_path)
        return []

    def _get_code_files(self, codebase_root: Path) -> List[Path]:
        """Get all code files from codebase"""
        extensions = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cs"}
        files = []
        for ext in extensions:
            files.extend(codebase_root.rglob(f"*{ext}"))
        return files

    def _detect_languages(self, codebase_root: Path) -> List[str]:
        """Detect programming languages in codebase"""
        languages = set()
        language_map = {
            ".py": "Python",
            ".js": "JavaScript",
            ".ts": "TypeScript",
            ".jsx": "JavaScript",
            ".tsx": "TypeScript",
            ".java": "Java",
            ".cs": "C#",
        }

        for file_path in self._get_code_files(codebase_root):
            if file_path.suffix in language_map:
                languages.add(language_map[file_path.suffix])

        return list(languages)

    def _deduplicate_endpoints(
        self, endpoints: List[DiscoveredAPIEndpoint]
    ) -> List[DiscoveredAPIEndpoint]:
        """Deduplicate endpoints, merging frequency counts"""
        endpoint_map = {}

        for endpoint in endpoints:
            key = (endpoint.method, endpoint.path)
            if key in endpoint_map:
                endpoint_map[key].frequency += 1
                endpoint_map[key].source_files.extend(endpoint.source_files)
                endpoint_map[key].line_numbers.extend(endpoint.line_numbers)
            else:
                endpoint_map[key] = endpoint

        return list(endpoint_map.values())


class _PythonEndpointVisitor(ast.NodeVisitor):
    """AST visitor to extract endpoints from Python code"""

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.endpoints = []

    def visit_Call(self, node):
        """Visit function calls"""
        # Pattern: requests.get('/api/users') or httpx.get(...)
        if self._is_http_call(node):
            endpoint = self._extract_endpoint_from_call(node)
            if endpoint:
                self.endpoints.append(endpoint)

        self.generic_visit(node)

    def _is_http_call(self, node) -> bool:
        """Check if node is an HTTP client call"""
        if not isinstance(node.func, ast.Attribute):
            return False

        method = node.func.attr
        if method not in {"get", "post", "put", "delete", "patch"}:
            return False

        # Check for requests.method(...) or httpx.method(...)
        if isinstance(node.func.value, ast.Name):
            return node.func.value.id in {"requests", "httpx"}

        return False

    def _extract_endpoint_from_call(self, node) -> Optional[DiscoveredAPIEndpoint]:
        """Extract endpoint details from call node"""
        try:
            method = node.func.attr.upper()

            # Get path from first argument
            if not node.args:
                return None

            path_arg = node.args[0]
            path = self._extract_string_value(path_arg)

            if not path:
                return None

            line_no = node.lineno

            return DiscoveredAPIEndpoint(
                method=method,
                path=path,
                source_files=[str(self.file_path)],
                line_numbers=[line_no],
            )
        except (AttributeError, IndexError):
            return None

    @staticmethod
    def _extract_string_value(node) -> Optional[str]:
        """Extract string value from AST node"""
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Str):
            return node.s
        return None
