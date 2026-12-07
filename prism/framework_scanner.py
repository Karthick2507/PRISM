"""
Framework Scanner - Learn from Existing Test Frameworks

Scans existing test frameworks (like Karate) to learn patterns and conventions.
Used in Phase 1 to build knowledge base before shadow coding.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import re

logger = logging.getLogger(__name__)


class FrameworkScanner:
    """Scans existing test frameworks to extract patterns and conventions."""

    def __init__(self):
        """Initialize framework scanner."""
        self.patterns = {
            "naming_conventions": [],
            "test_structure": [],
            "assertions": [],
            "test_data": [],
            "setup_teardown": [],
        }
        logger.info("FrameworkScanner initialized")

    def scan_karate_tests(self, path: str) -> Dict[str, Any]:
        """Scan Karate feature files to learn test patterns."""
        feature_path = Path(path)

        if not feature_path.exists():
            logger.error(f"Path not found: {path}")
            return {}

        results = {
            "framework": "karate",
            "path": str(feature_path),
            "feature_files": [],
            "total_scenarios": 0,
            "patterns": {
                "naming": self._extract_naming_patterns(feature_path),
                "assertions": self._extract_assertion_patterns(feature_path),
                "test_structure": self._extract_structure_patterns(feature_path),
                "api_endpoints": self._extract_endpoints(feature_path),
            },
            "conventions": self._extract_conventions(feature_path),
        }

        logger.info(f"Scanned Karate tests from: {path}")
        logger.info(f"Found {results['total_scenarios']} scenarios")

        return results

    def scan_pytest_tests(self, path: str) -> Dict[str, Any]:
        """Scan Python pytest tests to learn patterns."""
        test_path = Path(path)

        if not test_path.exists():
            logger.error(f"Path not found: {path}")
            return {}

        results = {
            "framework": "pytest",
            "path": str(test_path),
            "test_files": [],
            "total_tests": 0,
            "patterns": {
                "naming": self._extract_python_naming_patterns(test_path),
                "assertions": self._extract_python_assertion_patterns(test_path),
                "fixtures": self._extract_fixture_patterns(test_path),
                "imports": self._extract_import_patterns(test_path),
            },
            "conventions": self._extract_python_conventions(test_path),
        }

        logger.info(f"Scanned pytest tests from: {path}")
        return results

    def _extract_naming_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract naming conventions from Karate tests."""
        patterns = {
            "feature_name_format": "snake_case or space-separated",
            "scenario_name_format": "Descriptive sentence",
            "step_format": "Given/When/Then",
            "examples": []
        }

        for feature_file in path.rglob("*.feature"):
            with open(feature_file, "r") as f:
                content = f.read()

                # Extract feature names
                feature_matches = re.findall(r'Feature:\s*(.+)', content)
                patterns["examples"].extend(feature_matches[:3])

        return patterns

    def _extract_assertion_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract assertion patterns used in tests."""
        patterns = {
            "assertion_types": [],
            "common_assertions": [],
        }

        for feature_file in path.rglob("*.feature"):
            with open(feature_file, "r") as f:
                content = f.read()

                # Extract assertions
                assertions = re.findall(r'\* (assert|match|status|contains).+', content)
                patterns["common_assertions"].extend(assertions[:5])

        return patterns

    def _extract_structure_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract test structure patterns."""
        return {
            "setup": "Background section",
            "test_execution": "Scenario steps",
            "teardown": "Post-scenario cleanup",
            "data_driven": "Examples table",
        }

    def _extract_endpoints(self, path: Path) -> List[str]:
        """Extract API endpoints from tests."""
        endpoints = set()

        for feature_file in path.rglob("*.feature"):
            with open(feature_file, "r") as f:
                content = f.read()

                # Extract API endpoints
                api_matches = re.findall(r'(GET|POST|PUT|DELETE|PATCH)\s+([\'"]?/[^\s\'\"]+)', content)
                for method, endpoint in api_matches:
                    endpoints.add(f"{method} {endpoint}")

        return list(endpoints)

    def _extract_conventions(self, path: Path) -> Dict[str, Any]:
        """Extract coding conventions."""
        return {
            "language": "Gherkin (BDD)",
            "structure": "Feature > Scenario > Steps",
            "data_format": "JSON/YAML",
            "assertion_style": "Explicit match statements",
        }

    def _extract_python_naming_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract Python naming conventions."""
        patterns = {
            "test_function_format": "test_* (snake_case)",
            "class_format": "*Test (PascalCase)",
            "fixture_format": "@pytest.fixture",
            "examples": []
        }

        for test_file in path.rglob("test_*.py"):
            with open(test_file, "r") as f:
                content = f.read()

                # Extract test function names
                test_funcs = re.findall(r'def (test_\w+)\(', content)
                patterns["examples"].extend(test_funcs[:3])

        return patterns

    def _extract_python_assertion_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract Python assertion patterns."""
        assertions = {
            "assertion_types": [],
            "common_assertions": []
        }

        for test_file in path.rglob("test_*.py"):
            with open(test_file, "r") as f:
                content = f.read()

                # Extract assertions
                assert_matches = re.findall(r'assert (.+)', content)
                assertions["common_assertions"].extend(assert_matches[:5])

        return assertions

    def _extract_fixture_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract pytest fixture patterns."""
        fixtures = {
            "fixture_types": [],
            "common_fixtures": []
        }

        for test_file in path.rglob("test_*.py"):
            with open(test_file, "r") as f:
                content = f.read()

                # Extract fixtures
                fixture_matches = re.findall(r'@pytest\.fixture.*?\ndef (\w+)\(', content, re.DOTALL)
                fixtures["common_fixtures"].extend(fixture_matches[:5])

        return fixtures

    def _extract_import_patterns(self, path: Path) -> Dict[str, Any]:
        """Extract import patterns."""
        imports = {
            "testing_libraries": [],
            "common_imports": []
        }

        for test_file in path.rglob("test_*.py"):
            with open(test_file, "r") as f:
                content = f.read()

                # Extract imports
                import_matches = re.findall(r'^(from .+ import .+|import .+)$', content, re.MULTILINE)
                imports["common_imports"].extend(import_matches[:5])

        return imports

    def _extract_python_conventions(self, path: Path) -> Dict[str, Any]:
        """Extract Python coding conventions."""
        return {
            "language": "Python",
            "structure": "Test class or test functions",
            "data_format": "Dictionary/JSON",
            "assertion_style": "assert statement",
            "testing_framework": "pytest",
        }

    def build_knowledge_base(self, framework_path: str, framework_type: str = "karate") -> Dict[str, Any]:
        """Build knowledge base from framework patterns."""
        logger.info(f"Building knowledge base from {framework_type} framework...")

        if framework_type == "karate":
            scan_result = self.scan_karate_tests(framework_path)
        elif framework_type == "pytest":
            scan_result = self.scan_pytest_tests(framework_path)
        else:
            logger.error(f"Unknown framework type: {framework_type}")
            return {}

        knowledge_base = {
            "framework": framework_type,
            "scan_time": str(Path(framework_path).stat().st_mtime),
            "patterns": scan_result.get("patterns", {}),
            "conventions": scan_result.get("conventions", {}),
            "recommendations": self._generate_recommendations(scan_result),
        }

        logger.info("Knowledge base built successfully")
        return knowledge_base

    def _generate_recommendations(self, scan_result: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on scanned patterns."""
        recommendations = [
            "✓ Follow naming conventions from scanned framework",
            "✓ Match assertion style with existing tests",
            "✓ Use same test structure and organization",
            "✓ Apply discovered patterns to generated code",
        ]
        return recommendations
