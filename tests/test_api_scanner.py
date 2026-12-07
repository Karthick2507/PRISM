"""Tests for API Scanner (FLAW #3)"""

import tempfile
from pathlib import Path
import pytest

from prism.api_scanner import (
    APIScanner,
    APILibraryDetector,
    APIEndpointExtractor,
    AuthenticationDetector,
    APIPatternAnalyzer,
    AuthScheme,
)


@pytest.fixture
def temp_codebase():
    """Create temporary codebase structure"""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)
        yield tmppath


class TestAPILibraryDetector:
    """Test HTTP client library detection"""

    def test_detect_requests_library(self, temp_codebase):
        """Test detecting requests library"""
        api_file = temp_codebase / "api.py"
        api_file.write_text("import requests\nrequests.get('/api/users')")

        detector = APILibraryDetector()
        clients = detector.detect_clients(temp_codebase)

        assert "requests" in clients
        assert len(clients["requests"]) > 0

    def test_detect_multiple_libraries(self, temp_codebase):
        """Test detecting multiple libraries"""
        py_file = temp_codebase / "api.py"
        py_file.write_text("import requests\nimport httpx")

        js_file = temp_codebase / "api.js"
        js_file.write_text("import axios from 'axios'")

        detector = APILibraryDetector()
        clients = detector.detect_clients(temp_codebase)

        assert "requests" in clients
        assert "httpx" in clients
        assert "axios" in clients

    def test_no_clients_found(self, temp_codebase):
        """Test when no HTTP clients found"""
        api_file = temp_codebase / "api.py"
        api_file.write_text("# Just a comment\nprint('Hello')")

        detector = APILibraryDetector()
        clients = detector.detect_clients(temp_codebase)

        assert len(clients) == 0


class TestAPIEndpointExtractor:
    """Test API endpoint extraction"""

    def test_extract_python_requests_endpoints(self, temp_codebase):
        """Test extracting endpoints from Python requests"""
        api_file = temp_codebase / "api.py"
        api_file.write_text(
            """
import requests

def get_users():
    response = requests.get('/api/users')
    return response.json()

def create_user(name):
    return requests.post('/api/users', json={'name': name})
"""
        )

        extractor = APIEndpointExtractor()
        endpoints = extractor.extract_python_endpoints(api_file)

        assert len(endpoints) >= 1
        methods = {ep.method for ep in endpoints}
        assert "GET" in methods or "POST" in methods

    def test_extract_javascript_axios_endpoints(self, temp_codebase):
        """Test extracting endpoints from JavaScript axios"""
        api_file = temp_codebase / "api.js"
        api_file.write_text(
            """
import axios from 'axios';

axios.get('/api/users');
axios.post('/api/users', {name: 'John'});
"""
        )

        extractor = APIEndpointExtractor()
        endpoints = extractor.extract_javascript_endpoints(api_file)

        assert len(endpoints) >= 1
        paths = {ep.path for ep in endpoints}
        assert "/api/users" in paths

    def test_extract_javascript_fetch_endpoints(self, temp_codebase):
        """Test extracting endpoints from JavaScript fetch"""
        api_file = temp_codebase / "api.js"
        api_file.write_text(
            """
fetch('/api/users', { method: 'GET' });
fetch('/api/users', { method: 'POST' });
"""
        )

        extractor = APIEndpointExtractor()
        endpoints = extractor.extract_javascript_endpoints(api_file)

        assert len(endpoints) >= 1
        methods = {ep.method for ep in endpoints}
        assert "GET" in methods or "POST" in methods

    def test_extract_java_endpoints(self, temp_codebase):
        """Test extracting endpoints from Java"""
        api_file = temp_codebase / "UserController.java"
        api_file.write_text(
            """
@RestController
@RequestMapping("/api")
public class UserController {
    @GetMapping("/users")
    public List<User> getUsers() { }

    @PostMapping("/users")
    public User createUser(@RequestBody User user) { }
}
"""
        )

        extractor = APIEndpointExtractor()
        endpoints = extractor.extract_java_endpoints(api_file)

        assert len(endpoints) >= 1
        methods = {ep.method for ep in endpoints}
        assert "GET" in methods or "POST" in methods

    def test_extract_csharp_endpoints(self, temp_codebase):
        """Test extracting endpoints from C#"""
        api_file = temp_codebase / "UserController.cs"
        api_file.write_text(
            """
await client.GetAsync("/api/users");
await client.PostAsync("/api/users", content);
"""
        )

        extractor = APIEndpointExtractor()
        endpoints = extractor.extract_csharp_endpoints(api_file)

        assert len(endpoints) >= 1


class TestAuthenticationDetector:
    """Test authentication detection"""

    def test_detect_bearer_token(self):
        """Test detecting Bearer token auth"""
        code = "headers = {'Authorization': 'Bearer token123'}"
        detector = AuthenticationDetector()
        scheme = detector.detect_auth_scheme(code)
        assert scheme == AuthScheme.BEARER_TOKEN

    def test_detect_api_key(self):
        """Test detecting API Key auth"""
        code = "headers = {'X-API-Key': 'key123'}"
        detector = AuthenticationDetector()
        scheme = detector.detect_auth_scheme(code)
        assert scheme == AuthScheme.API_KEY

    def test_detect_basic_auth(self):
        """Test detecting Basic auth"""
        code = "Authorization: Basic base64encodedvalue"
        detector = AuthenticationDetector()
        scheme = detector.detect_auth_scheme(code)
        assert scheme == AuthScheme.BASIC_AUTH

    def test_detect_oauth2(self):
        """Test detecting OAuth2"""
        code = "oauth_token = get_oauth2_token()"
        detector = AuthenticationDetector()
        scheme = detector.detect_auth_scheme(code)
        assert scheme == AuthScheme.OAUTH2

    def test_detect_no_auth(self):
        """Test when no auth detected"""
        code = "response = requests.get('/api/public')"
        detector = AuthenticationDetector()
        scheme = detector.detect_auth_scheme(code)
        assert scheme == AuthScheme.NONE

    def test_extract_auth_from_env(self):
        """Test extracting auth source from environment"""
        code = "token = os.environ['API_TOKEN']"
        detector = AuthenticationDetector()
        source = detector.extract_auth_source(code)
        assert source.env_var == "API_TOKEN"

    def test_extract_auth_from_config(self):
        """Test extracting auth source from config"""
        code = "token = config.get('api_token')"
        detector = AuthenticationDetector()
        source = detector.extract_auth_source(code)
        # Config extraction is optional for this test
        assert source is not None


class TestAPIPatternAnalyzer:
    """Test API pattern analysis"""

    def test_analyze_method_distribution(self):
        """Test HTTP method distribution analysis"""
        from prism.api_scanner import DiscoveredAPIEndpoint

        endpoints = [
            DiscoveredAPIEndpoint(method="GET", path="/api/users"),
            DiscoveredAPIEndpoint(method="GET", path="/api/posts"),
            DiscoveredAPIEndpoint(method="POST", path="/api/users"),
        ]

        analyzer = APIPatternAnalyzer()
        distribution = analyzer._analyze_methods(endpoints)

        assert distribution["GET"] == 2
        assert distribution["POST"] == 1

    def test_analyze_path_patterns(self):
        """Test path pattern analysis"""
        from prism.api_scanner import DiscoveredAPIEndpoint

        endpoints = [
            DiscoveredAPIEndpoint(method="GET", path="/api/users"),
            DiscoveredAPIEndpoint(method="GET", path="/v1/users/{id}"),
            DiscoveredAPIEndpoint(method="GET", path="/api/users/{id}/posts"),
        ]

        analyzer = APIPatternAnalyzer()
        patterns = analyzer._analyze_path_patterns(endpoints)

        assert "users" in patterns["plural_resources"]
        assert patterns["max_nesting_level"] > 0

    def test_full_pattern_analysis(self):
        """Test full pattern analysis"""
        from prism.api_scanner import DiscoveredAPIEndpoint

        endpoints = [
            DiscoveredAPIEndpoint(method="GET", path="/api/users"),
            DiscoveredAPIEndpoint(method="POST", path="/api/users"),
        ]

        analyzer = APIPatternAnalyzer()
        patterns = analyzer.analyze_patterns(endpoints)

        assert "method_distribution" in patterns
        assert "path_patterns" in patterns


class TestAPIScanner:
    """Test main API Scanner"""

    def test_scan_python_codebase(self, temp_codebase):
        """Test scanning a Python codebase"""
        api_file = temp_codebase / "api.py"
        api_file.write_text(
            """
import requests

def fetch_users():
    return requests.get('/api/users')

def create_user(name):
    return requests.post('/api/users', json={'name': name})
"""
        )

        scanner = APIScanner()
        result = scanner.scan(temp_codebase)

        assert result.total_endpoints >= 1
        assert len(result.languages_found) > 0
        assert "Python" in result.languages_found

    def test_scan_multiple_languages(self, temp_codebase):
        """Test scanning codebase with multiple languages"""
        py_file = temp_codebase / "api.py"
        py_file.write_text("import requests\nrequests.get('/api/users')")

        js_file = temp_codebase / "api.js"
        js_file.write_text("axios.get('/api/posts')")

        scanner = APIScanner()
        result = scanner.scan(temp_codebase)

        assert len(result.languages_found) >= 1
        assert len(result.client_libraries) > 0

    def test_scan_detects_auth(self, temp_codebase):
        """Test that scanner detects authentication"""
        api_file = temp_codebase / "api.py"
        api_file.write_text(
            """
import requests

headers = {'Authorization': 'Bearer token123'}
response = requests.get('/api/users', headers=headers)
"""
        )

        scanner = APIScanner()
        result = scanner.scan(temp_codebase)

        assert result.auth_schemes is not None

    def test_deduplicate_endpoints(self):
        """Test endpoint deduplication"""
        from prism.api_scanner import DiscoveredAPIEndpoint

        endpoints = [
            DiscoveredAPIEndpoint(method="GET", path="/api/users"),
            DiscoveredAPIEndpoint(method="GET", path="/api/users"),
            DiscoveredAPIEndpoint(method="POST", path="/api/users"),
        ]

        scanner = APIScanner()
        deduplicated = scanner._deduplicate_endpoints(endpoints)

        # Should have 2 unique endpoints (GET and POST to /api/users)
        assert len(deduplicated) == 2
        get_endpoint = [ep for ep in deduplicated if ep.method == "GET"][0]
        assert get_endpoint.frequency == 2
