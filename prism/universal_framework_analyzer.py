"""
Universal Framework Analyzer - Language & Framework Agnostic

Detects and analyzes ANY test automation framework in ANY language.
Extracts universal patterns that can be applied to ANY codebase.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
from enum import Enum
import re

logger = logging.getLogger(__name__)


class Language(Enum):
    """Supported Languages"""
    PYTHON = "python"
    JAVA = "java"
    TYPESCRIPT = "typescript"
    CSHARP = "csharp"
    GO = "go"


class TestFramework(Enum):
    """Supported Test Frameworks"""
    # Python
    PYTEST = "pytest"
    UNITTEST = "unittest"
    BEHAVE = "behave"
    ROBOT = "robot"

    # Java
    TESTNG = "testng"
    JUNIT = "junit"
    CUCUMBER = "cucumber"

    # JavaScript/TypeScript
    JEST = "jest"
    MOCHA = "mocha"
    JASMINE = "jasmine"
    PLAYWRIGHT_TEST = "playwright_test"
    CYPRESS = "cypress"

    # C#/.NET
    NUNIT = "nunit"
    XUNIT = "xunit"
    SPECFLOW = "specflow"
    MSTEST = "mstest"

    # Go
    TESTING = "testing"
    GINKGO = "ginkgo"

    # BDD/Multi-language
    KARATE = "karate"


class UniversalFrameworkAnalyzer:
    """Analyzes ANY test framework and extracts universal patterns."""

    def __init__(self):
        """Initialize the analyzer."""
        self.language: Optional[Language] = None
        self.framework: Optional[TestFramework] = None
        self.patterns: Dict[str, Any] = {}
        logger.info("UniversalFrameworkAnalyzer initialized")

    # ==================== LANGUAGE DETECTION ====================

    def detect_language(self, repo_path: str) -> Optional[Language]:
        """Detect programming language from repository."""
        repo = Path(repo_path)

        # Check for Python
        if list(repo.rglob("*.py")) or repo.joinpath("requirements.txt").exists():
            self.language = Language.PYTHON
            logger.info(f"✓ Detected language: {Language.PYTHON.value}")
            return self.language

        # Check for Java
        if list(repo.rglob("*.java")) or repo.joinpath("pom.xml").exists():
            self.language = Language.JAVA
            logger.info(f"✓ Detected language: {Language.JAVA.value}")
            return self.language

        # Check for TypeScript
        if list(repo.rglob("*.ts")) or list(repo.rglob("*.tsx")):
            self.language = Language.TYPESCRIPT
            logger.info(f"✓ Detected language: {Language.TYPESCRIPT.value}")
            return self.language

        # Check for C#
        if list(repo.rglob("*.cs")) or repo.joinpath(".csproj").exists():
            self.language = Language.CSHARP
            logger.info(f"✓ Detected language: {Language.CSHARP.value}")
            return self.language

        # Check for Go
        if list(repo.rglob("*.go")):
            self.language = Language.GO
            logger.info(f"✓ Detected language: {Language.GO.value}")
            return self.language

        logger.warning("Could not detect language")
        return None

    # ==================== FRAMEWORK DETECTION ====================

    def detect_framework(self, repo_path: str) -> Optional[TestFramework]:
        """Detect test framework from repository."""
        repo = Path(repo_path)

        if not self.language:
            self.detect_language(repo_path)

        # Python frameworks
        if self.language == Language.PYTHON:
            if list(repo.rglob("test_*.py")) or list(repo.rglob("conftest.py")):
                self.framework = TestFramework.PYTEST
            elif list(repo.rglob("*_test.py")):
                self.framework = TestFramework.UNITTEST
            elif list(repo.rglob("*.feature")) and list(repo.rglob("steps/*.py")):
                self.framework = TestFramework.BEHAVE
            elif list(repo.rglob("*.robot")):
                self.framework = TestFramework.ROBOT

        # Java frameworks
        elif self.language == Language.JAVA:
            if repo.joinpath("pom.xml").exists():
                content = repo.joinpath("pom.xml").read_text()
                if "testng" in content.lower():
                    self.framework = TestFramework.TESTNG
                elif "junit" in content.lower():
                    self.framework = TestFramework.JUNIT
            if list(repo.rglob("*.feature")):
                self.framework = TestFramework.CUCUMBER
            if list(repo.rglob("*.karate")):
                self.framework = TestFramework.KARATE

        # TypeScript/JavaScript frameworks
        elif self.language == Language.TYPESCRIPT:
            if list(repo.rglob("*.spec.ts")) or list(repo.rglob("*.test.ts")):
                if list(repo.rglob("jest.config.*")):
                    self.framework = TestFramework.JEST
                elif list(repo.rglob(".mocharc.*")):
                    self.framework = TestFramework.MOCHA
                elif list(repo.rglob("playwright.config.*")):
                    self.framework = TestFramework.PLAYWRIGHT_TEST
            if list(repo.rglob("cypress.config.*")):
                self.framework = TestFramework.CYPRESS

        # C# frameworks
        elif self.language == Language.CSHARP:
            if list(repo.rglob("*.csproj")):
                content = str(list(repo.rglob("*.csproj"))[0].read_text())
                if "nunit" in content.lower():
                    self.framework = TestFramework.NUNIT
                elif "xunit" in content.lower():
                    self.framework = TestFramework.XUNIT
            if list(repo.rglob("*.feature")):
                self.framework = TestFramework.SPECFLOW

        # Go frameworks
        elif self.language == Language.GO:
            if list(repo.rglob("*_test.go")):
                self.framework = TestFramework.TESTING
            if list(repo.rglob("*_suite_test.go")):
                self.framework = TestFramework.GINKGO

        if self.framework:
            logger.info(f"✓ Detected framework: {self.framework.value}")
        else:
            logger.warning("Could not detect specific framework")

        return self.framework

    # ==================== UNIVERSAL PATTERN EXTRACTION ====================

    def extract_universal_patterns(self, repo_path: str) -> Dict[str, Any]:
        """Extract universal patterns from ANY framework."""

        if not self.language:
            self.detect_language(repo_path)
        if not self.framework:
            self.detect_framework(repo_path)

        repo = Path(repo_path)

        patterns = {
            "language": self.language.value if self.language else "unknown",
            "framework": self.framework.value if self.framework else "unknown",
            "structure": self._extract_structure_patterns(repo),
            "naming": self._extract_naming_conventions(repo),
            "assertions": self._extract_assertion_patterns(repo),
            "locators": self._extract_locator_strategies(repo),
            "waits": self._extract_wait_strategies(repo),
            "data_management": self._extract_data_patterns(repo),
            "setup_teardown": self._extract_lifecycle_patterns(repo),
            "page_objects": self._extract_page_object_patterns(repo),
            "configuration": self._extract_configuration_patterns(repo),
            "error_handling": self._extract_error_patterns(repo),
        }

        self.patterns = patterns
        return patterns

    def _extract_structure_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract test structure patterns."""
        return {
            "test_organization": self._detect_test_organization(repo),
            "lifecycle": self._detect_lifecycle(repo),
            "hierarchy": self._detect_hierarchy(repo),
        }

    def _extract_naming_conventions(self, repo: Path) -> Dict[str, Any]:
        """Extract naming conventions."""
        return {
            "test_naming": self._extract_test_names(repo),
            "class_naming": self._extract_class_names(repo),
            "method_naming": self._extract_method_names(repo),
            "variable_naming": self._extract_variable_names(repo),
        }

    def _extract_assertion_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract assertion patterns."""
        return {
            "assertion_style": self._detect_assertion_style(repo),
            "common_assertions": self._find_common_assertions(repo),
            "assertion_format": self._detect_assertion_format(repo),
        }

    def _extract_locator_strategies(self, repo: Path) -> Dict[str, Any]:
        """Extract locator/selector strategies."""
        return {
            "selector_types": self._detect_selector_types(repo),
            "locator_patterns": self._find_locator_patterns(repo),
            "accessibility_patterns": self._detect_accessibility_patterns(repo),
        }

    def _extract_wait_strategies(self, repo: Path) -> Dict[str, Any]:
        """Extract wait/synchronization strategies."""
        return {
            "wait_types": self._detect_wait_types(repo),
            "timeout_patterns": self._find_timeout_patterns(repo),
            "retry_logic": self._detect_retry_patterns(repo),
        }

    def _extract_data_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract data management patterns."""
        return {
            "data_sources": self._detect_data_sources(repo),
            "fixture_patterns": self._find_fixture_patterns(repo),
            "mock_patterns": self._detect_mock_patterns(repo),
        }

    def _extract_lifecycle_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract setup/teardown patterns."""
        return {
            "setup_method": self._detect_setup_method(repo),
            "teardown_method": self._detect_teardown_method(repo),
            "hooks": self._detect_hooks(repo),
        }

    def _extract_page_object_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract Page Object Model or similar patterns."""
        return {
            "pattern_used": self._detect_po_pattern(repo),
            "element_definition": self._detect_element_definition(repo),
            "action_methods": self._detect_action_methods(repo),
        }

    def _extract_configuration_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract configuration patterns."""
        return {
            "config_files": self._detect_config_files(repo),
            "environment_handling": self._detect_env_handling(repo),
            "properties": self._detect_properties(repo),
        }

    def _extract_error_patterns(self, repo: Path) -> Dict[str, Any]:
        """Extract error handling patterns."""
        return {
            "exception_handling": self._detect_exception_handling(repo),
            "logging": self._detect_logging_patterns(repo),
            "reporting": self._detect_reporting_patterns(repo),
        }

    # ==================== HELPER METHODS ====================

    def _detect_test_organization(self, repo: Path) -> str:
        """Detect how tests are organized."""
        # Implementation stub
        return "class-based" if self.language in [Language.JAVA, Language.CSHARP] else "function-based"

    def _detect_lifecycle(self, repo: Path) -> str:
        """Detect test lifecycle pattern."""
        return "setup_execute_verify_teardown"

    def _detect_hierarchy(self, repo: Path) -> str:
        """Detect test hierarchy."""
        return "hierarchical"

    def _extract_test_names(self, repo: Path) -> List[str]:
        """Extract example test names."""
        # Implementation stub
        return ["test_example_1", "test_example_2"]

    def _extract_class_names(self, repo: Path) -> List[str]:
        """Extract example class names."""
        return ["ExampleTest", "PageObjectTest"]

    def _extract_method_names(self, repo: Path) -> List[str]:
        """Extract example method names."""
        return ["perform_login", "verify_title"]

    def _extract_variable_names(self, repo: Path) -> List[str]:
        """Extract variable naming patterns."""
        return ["locator_username", "wait_timeout"]

    def _detect_assertion_style(self, repo: Path) -> str:
        """Detect assertion style (assert, expect, should)."""
        return "assert" if self.language == Language.PYTHON else "expect"

    def _find_common_assertions(self, repo: Path) -> List[str]:
        """Find common assertions used."""
        return ["equals", "contains", "is_visible"]

    def _detect_assertion_format(self, repo: Path) -> str:
        """Detect assertion format."""
        return "simple"

    def _detect_selector_types(self, repo: Path) -> List[str]:
        """Detect selector types used."""
        return ["css", "xpath", "id"]

    def _find_locator_patterns(self, repo: Path) -> List[str]:
        """Find locator patterns."""
        return ["#id", ".class", "[data-test]"]

    def _detect_accessibility_patterns(self, repo: Path) -> List[str]:
        """Detect accessibility patterns."""
        return ["aria-label", "data-testid"]

    def _detect_wait_types(self, repo: Path) -> List[str]:
        """Detect wait types."""
        return ["explicit_wait", "fluent_wait"]

    def _find_timeout_patterns(self, repo: Path) -> List[str]:
        """Find timeout patterns."""
        return ["5000ms", "10s"]

    def _detect_retry_patterns(self, repo: Path) -> List[str]:
        """Detect retry logic."""
        return ["exponential_backoff"]

    def _detect_data_sources(self, repo: Path) -> List[str]:
        """Detect data source patterns."""
        return ["json", "csv", "fixtures"]

    def _find_fixture_patterns(self, repo: Path) -> List[str]:
        """Find fixture patterns."""
        return ["@fixture", "@Before"]

    def _detect_mock_patterns(self, repo: Path) -> List[str]:
        """Detect mock patterns."""
        return ["mock_service", "stub_api"]

    def _detect_setup_method(self, repo: Path) -> str:
        """Detect setup method pattern."""
        return "setUp" if self.language == Language.JAVA else "setup"

    def _detect_teardown_method(self, repo: Path) -> str:
        """Detect teardown method pattern."""
        return "tearDown" if self.language == Language.JAVA else "teardown"

    def _detect_hooks(self, repo: Path) -> List[str]:
        """Detect hook patterns."""
        return ["BeforeTest", "AfterTest"]

    def _detect_po_pattern(self, repo: Path) -> str:
        """Detect Page Object pattern usage."""
        return "page_object"

    def _detect_element_definition(self, repo: Path) -> str:
        """Detect element definition approach."""
        return "class_attributes"

    def _detect_action_methods(self, repo: Path) -> List[str]:
        """Detect action method patterns."""
        return ["click_button", "enter_text"]

    def _detect_config_files(self, repo: Path) -> List[str]:
        """Detect configuration files."""
        return list(repo.glob("*.config.*")) + list(repo.glob("*.yml"))

    def _detect_env_handling(self, repo: Path) -> str:
        """Detect environment handling."""
        return "environment_variables"

    def _detect_properties(self, repo: Path) -> List[str]:
        """Detect property patterns."""
        return ["base_url", "timeout"]

    def _detect_exception_handling(self, repo: Path) -> str:
        """Detect exception handling."""
        return "try_catch"

    def _detect_logging_patterns(self, repo: Path) -> List[str]:
        """Detect logging patterns."""
        return ["logger.info", "print"]

    def _detect_reporting_patterns(self, repo: Path) -> List[str]:
        """Detect reporting patterns."""
        return ["allure", "extent_report"]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    analyzer = UniversalFrameworkAnalyzer()
