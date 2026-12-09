"""
Code Transformer - Convert Playwright Code to Framework Standards

Takes plain Playwright code and transforms it to match target framework patterns.
Uses knowledge base from universal_framework_analyzer to guide transformation.
"""

import logging
import re
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class PlaywrightExtractor:
    """Extract test logic from Playwright code."""

    def __init__(self, code: str):
        """Initialize extractor."""
        self.code = code
        self.test_cases: List[Dict[str, Any]] = []
        self.imports: List[str] = []
        self.setup_code: str = ""
        self.teardown_code: str = ""

    def extract(self) -> Dict[str, Any]:
        """Extract all test information from Playwright code."""
        return {
            "imports": self._extract_imports(),
            "setup": self._extract_setup(),
            "teardown": self._extract_teardown(),
            "tests": self._extract_test_cases(),
            "helpers": self._extract_helpers(),
        }

    def _extract_imports(self) -> List[str]:
        """Extract import statements."""
        imports = re.findall(r'^(import\s+.*|from\s+.*\s+import\s+.*)', self.code, re.MULTILINE)
        return imports

    def _extract_setup(self) -> str:
        """Extract setup code (before tests)."""
        # Look for beforeAll, beforeEach, setUp patterns
        patterns = [
            r'beforeAll\s*\(\s*async\s*\(\s*\)\s*=>\s*\{(.*?)\}\s*\)',
            r'beforeEach\s*\(\s*async\s*\(\s*\)\s*=>\s*\{(.*?)\}\s*\)',
            r'def\s+setUp\(.*?\):(.*?)(?=def|\Z)',
        ]
        for pattern in patterns:
            match = re.search(pattern, self.code, re.DOTALL)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_teardown(self) -> str:
        """Extract teardown code (after tests)."""
        patterns = [
            r'afterAll\s*\(\s*async\s*\(\s*\)\s*=>\s*\{(.*?)\}\s*\)',
            r'afterEach\s*\(\s*async\s*\(\s*\)\s*=>\s*\{(.*?)\}\s*\)',
            r'def\s+tearDown\(.*?\):(.*?)(?=def|\Z)',
        ]
        for pattern in patterns:
            match = re.search(pattern, self.code, re.DOTALL)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_test_cases(self) -> List[Dict[str, Any]]:
        """Extract individual test cases."""
        tests = []

        # JavaScript/TypeScript pattern
        test_patterns_js = [
            r'test\([\'"](.+?)[\'"]\s*,\s*async\s*\(\s*\{\s*page\s*\}\s*\)\s*=>\s*\{(.*?)\n\s*\}\s*\)',
            r'it\([\'"](.+?)[\'"]\s*,\s*async\s*\(\s*\)\s*=>\s*\{(.*?)\n\s*\}\s*\)',
        ]

        for pattern in test_patterns_js:
            for match in re.finditer(pattern, self.code, re.DOTALL):
                test_name = match.group(1)
                test_body = match.group(2)

                tests.append({
                    "name": test_name,
                    "body": test_body,
                    "actions": self._extract_actions(test_body),
                    "assertions": self._extract_assertions(test_body),
                })

        # Python pattern
        python_pattern = r'def\s+(test_\w+)\s*\(.*?\):(.*?)(?=\n\s{0,4}def\s+|\Z)'
        for match in re.finditer(python_pattern, self.code, re.DOTALL):
            test_name = match.group(1)
            test_body = match.group(2)

            tests.append({
                "name": test_name,
                "body": test_body,
                "actions": self._extract_actions(test_body),
                "assertions": self._extract_assertions(test_body),
            })

        return tests

    def _extract_actions(self, code: str) -> List[Dict[str, str]]:
        """Extract Playwright actions (click, fill, etc)."""
        actions = []

        action_patterns = {
            "click": r'(page\.click|await\s+page\.click)\s*\([\'"]([^\'"]+)[\'"]\)',
            "fill": r'(page\.fill|await\s+page\.fill)\s*\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*[\'"]([^\'"]+)[\'"]\)',
            "goto": r'(page\.goto|await\s+page\.goto)\s*\([\'"]([^\'"]+)[\'"]\)',
            "wait": r'(page\.waitFor|await\s+page\.waitFor)\s*\(.*?\)',
            "screenshot": r'(page\.screenshot|await\s+page\.screenshot)',
        }

        for action_type, pattern in action_patterns.items():
            for match in re.finditer(pattern, code):
                actions.append({
                    "type": action_type,
                    "selector": match.group(2) if len(match.groups()) > 1 else "",
                    "value": match.group(3) if len(match.groups()) > 2 else "",
                    "raw": match.group(0),
                })

        return actions

    def _extract_assertions(self, code: str) -> List[Dict[str, str]]:
        """Extract assertions."""
        assertions = []

        assertion_patterns = {
            "expect": r'expect\s*\((.*?)\)\.(.*?)\s*\(',
            "assert": r'assert\s+(.+?)(?:\n|;|$)',
        }

        for ass_type, pattern in assertion_patterns.items():
            for match in re.finditer(pattern, code):
                assertions.append({
                    "type": ass_type,
                    "target": match.group(1),
                    "matcher": match.group(2) if len(match.groups()) > 1 else "",
                    "raw": match.group(0),
                })

        return assertions

    def _extract_helpers(self) -> List[str]:
        """Extract helper functions."""
        helpers = re.findall(r'^(async function|function|const\s+\w+\s*=|def\s+\w+)\s+(\w+).*?(?=\n(?:async\s+)?function|\Z)', self.code, re.MULTILINE | re.DOTALL)
        return [h[1] for h in helpers]


class FrameworkCodeGenerator(ABC):
    """Base class for framework-specific code generators."""

    def __init__(self, knowledge_base: Dict[str, Any]):
        """Initialize generator with knowledge base."""
        self.knowledge_base = knowledge_base
        self.language = knowledge_base.get("language", "unknown")
        self.framework = knowledge_base.get("framework", "unknown")

    @abstractmethod
    def generate_imports(self, extracted: Dict[str, Any]) -> str:
        """Generate framework-specific imports."""
        pass

    @abstractmethod
    def generate_test_function(self, test: Dict[str, Any]) -> str:
        """Generate a test function."""
        pass

    @abstractmethod
    def generate_action(self, action: Dict[str, str]) -> str:
        """Generate framework-specific action code."""
        pass

    @abstractmethod
    def generate_assertion(self, assertion: Dict[str, str]) -> str:
        """Generate framework-specific assertion code."""
        pass

    def generate(self, extracted: Dict[str, Any]) -> str:
        """Generate complete framework-specific code."""
        code_parts = []

        # Imports
        code_parts.append(self.generate_imports(extracted))
        code_parts.append("")

        # Setup/Teardown
        if extracted.get("setup"):
            code_parts.append(self._generate_setup(extracted["setup"]))
            code_parts.append("")

        # Tests
        for test in extracted.get("tests", []):
            code_parts.append(self.generate_test_function(test))
            code_parts.append("")

        # Teardown
        if extracted.get("teardown"):
            code_parts.append(self._generate_teardown(extracted["teardown"]))
            code_parts.append("")

        return "\n".join(code_parts)

    @abstractmethod
    def _generate_setup(self, setup_code: str) -> str:
        pass

    @abstractmethod
    def _generate_teardown(self, teardown_code: str) -> str:
        pass


class PytestGenerator(FrameworkCodeGenerator):
    """Generate pytest code from Playwright."""

    def generate_imports(self, extracted: Dict[str, Any]) -> str:
        """Generate pytest imports."""
        naming = self.knowledge_base.get("patterns", {}).get("naming", {})

        imports = [
            "import pytest",
            "from playwright.sync_api import sync_playwright",
        ]

        return "\n".join(imports)

    def generate_test_function(self, test: Dict[str, Any]) -> str:
        """Generate pytest test function."""
        naming = self.knowledge_base.get("patterns", {}).get("naming", {})

        # Extract naming convention
        test_name_format = naming.get("test_function_format", "test_*")
        test_name = test["name"]
        if not test_name.startswith("test_"):
            test_name = "test_" + test_name.lower().replace(" ", "_")

        # Build test body
        body_lines = [
            f"def {test_name}():",
            '    """Test case for {}.'.format(test["name"]) + '"""',
            '    with sync_playwright() as p:',
            '        browser = p.chromium.launch()',
            '        page = browser.new_page()',
        ]

        # Add actions
        for action in test.get("actions", []):
            body_lines.append("        " + self.generate_action(action))

        # Add assertions
        for assertion in test.get("assertions", []):
            body_lines.append("        " + self.generate_assertion(assertion))

        # Cleanup
        body_lines.extend([
            "        page.close()",
            "        browser.close()",
        ])

        return "\n".join(body_lines)

    def generate_action(self, action: Dict[str, str]) -> str:
        """Generate pytest action code."""
        action_type = action.get("type", "")
        selector = action.get("selector", "")
        value = action.get("value", "")

        if action_type == "click":
            return f'page.click("{selector}")'
        elif action_type == "fill":
            return f'page.fill("{selector}", "{value}")'
        elif action_type == "goto":
            return f'page.goto("{selector}")'
        elif action_type == "wait":
            return 'page.wait_for_load_state("networkidle")'

        return "# " + action.get("raw", "")

    def generate_assertion(self, assertion: Dict[str, str]) -> str:
        """Generate pytest assertion code."""
        ass_type = assertion.get("type", "")
        target = assertion.get("target", "")
        matcher = assertion.get("matcher", "")

        if ass_type == "expect":
            return f'assert {target}, "{matcher}"'
        elif ass_type == "assert":
            return f'assert {target}'

        return "# " + assertion.get("raw", "")

    def _generate_setup(self, setup_code: str) -> str:
        """Generate pytest setup."""
        return f"""@pytest.fixture(autouse=True)
def setup_teardown():
    # Setup
{chr(10).join('    ' + line for line in setup_code.split(chr(10)))}
    yield
    # Cleanup"""

    def _generate_teardown(self, teardown_code: str) -> str:
        """Generate pytest teardown."""
        return f"""# Teardown
{teardown_code}"""


class JavaTestNGGenerator(FrameworkCodeGenerator):
    """Generate Java TestNG code from Playwright."""

    def generate_imports(self, extracted: Dict[str, Any]) -> str:
        """Generate Java TestNG imports."""
        imports = [
            "import com.microsoft.playwright.*;",
            "import org.testng.annotations.*;",
            "import static org.testng.Assert.*;",
        ]
        return "\n".join(imports)

    def generate_test_function(self, test: Dict[str, Any]) -> str:
        """Generate Java TestNG test method."""
        naming = self.knowledge_base.get("patterns", {}).get("naming", {})

        # Convert to PascalCase class naming
        class_name = "".join(word.capitalize() for word in test["name"].replace("_", " ").split())
        if not class_name.endswith("Test"):
            class_name += "Test"

        body_lines = [
            f"public class {class_name} {{",
            "    private Browser browser;",
            "    private Page page;",
            "",
            "    @BeforeMethod",
            "    public void setUp() {",
            "        browser = Playwright.create().chromium().launch();",
            "        page = browser.newContext().newPage();",
            "    }",
            "",
            "    @Test",
            f"    public void {test['name']}() {{",
        ]

        # Add actions
        for action in test.get("actions", []):
            body_lines.append("        " + self.generate_action(action))

        # Add assertions
        for assertion in test.get("assertions", []):
            body_lines.append("        " + self.generate_assertion(assertion))

        # Cleanup
        body_lines.extend([
            "    }",
            "",
            "    @AfterMethod",
            "    public void tearDown() {",
            "        if (page != null) page.close();",
            "        if (browser != null) browser.close();",
            "    }",
            "}",
        ])

        return "\n".join(body_lines)

    def generate_action(self, action: Dict[str, str]) -> str:
        """Generate Java action code."""
        action_type = action.get("type", "")
        selector = action.get("selector", "")
        value = action.get("value", "")

        if action_type == "click":
            return f'page.click("{selector}");'
        elif action_type == "fill":
            return f'page.fill("{selector}", "{value}");'
        elif action_type == "goto":
            return f'page.navigate("{selector}");'
        elif action_type == "wait":
            return 'page.waitForLoadState("networkidle");'

        return "// " + action.get("raw", "")

    def generate_assertion(self, assertion: Dict[str, str]) -> str:
        """Generate Java assertion code."""
        ass_type = assertion.get("type", "")
        target = assertion.get("target", "")
        matcher = assertion.get("matcher", "")

        if ass_type == "expect":
            return f'assertTrue({target}.contains("{matcher}"));'
        elif ass_type == "assert":
            return f'assertTrue({target});'

        return "// " + assertion.get("raw", "")

    def _generate_setup(self, setup_code: str) -> str:
        return "// Setup code"

    def _generate_teardown(self, teardown_code: str) -> str:
        return "// Teardown code"


class CodeTransformer:
    """Main transformer orchestrator."""

    def __init__(self, knowledge_base: Dict[str, Any]):
        """Initialize transformer."""
        self.knowledge_base = knowledge_base
        logger.info(f"CodeTransformer initialized for {knowledge_base.get('language')} + {knowledge_base.get('framework')}")

    def transform(self, playwright_code: str) -> str:
        """Transform Playwright code to framework-specific code."""
        # Extract from Playwright
        extractor = PlaywrightExtractor(playwright_code)
        extracted = extractor.extract()

        logger.info(f"Extracted {len(extracted.get('tests', []))} test cases from Playwright code")

        # Get appropriate generator
        language = self.knowledge_base.get("language", "")
        framework = self.knowledge_base.get("framework", "")

        if language == "python" and framework == "pytest":
            generator = PytestGenerator(self.knowledge_base)
        elif language == "java" and framework == "testng":
            generator = JavaTestNGGenerator(self.knowledge_base)
        else:
            # Default to pytest
            logger.warning(f"No specific generator for {language}/{framework}, using pytest")
            generator = PytestGenerator(self.knowledge_base)

        # Generate framework-specific code
        output_code = generator.generate(extracted)

        logger.info(f"Generated {language}/{framework} code")
        return output_code


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
