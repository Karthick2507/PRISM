import json
from typing import Any, Dict, List, Optional

from .models import (
    APIStub,
    AssertionType,
    HTTPMethod,
    HybridTestCase,
    HybridTestSuite,
    MockResponse,
    TestAssertion,
    UIAction,
    UIActionType,
)


class PythonHybridTestGenerator:
    def __init__(self, use_pytest: bool = True):
        self.use_pytest = use_pytest
        self.indent = "    "

    def generate_test_file(self, suite: HybridTestSuite) -> str:
        lines = []
        lines.append(self._generate_imports())
        lines.append(self._generate_fixtures(suite))
        lines.append(self._generate_test_cases(suite))
        return "\n".join(lines)

    def _generate_imports(self) -> str:
        imports = [
            "import json",
            "from unittest.mock import patch, MagicMock",
            "import pytest",
            "from typing import Dict, Any",
        ]
        return "\n".join(imports)

    def _generate_fixtures(self, suite: HybridTestSuite) -> str:
        lines = []
        lines.append("")
        lines.append("@pytest.fixture")
        lines.append("def browser():")
        lines.append(f'{self.indent}"""Mock browser for testing."""')
        lines.append(f"{self.indent}browser = MagicMock()")
        lines.append(f"{self.indent}return browser")
        lines.append("")
        lines.append("@pytest.fixture")
        lines.append("def api_client():")
        lines.append(f'{self.indent}"""Mock API client for testing."""')
        lines.append(f"{self.indent}client = MagicMock()")
        lines.append(f"{self.indent}return client")
        return "\n".join(lines)

    def _generate_test_cases(self, suite: HybridTestSuite) -> str:
        lines = []
        for test_case in suite.test_cases:
            lines.append(self._generate_single_test(test_case, suite))
            lines.append("")
        return "\n".join(lines)

    def _generate_single_test(self, test_case: HybridTestCase, suite: HybridTestSuite) -> str:
        lines = []
        test_name = self._to_snake_case(test_case.name)
        lines.append(f"def test_{test_name}(browser, api_client):")

        if test_case.description:
            lines.append(f'{self.indent}"""{test_case.description}"""')

        if test_case.setup_code:
            for line in test_case.setup_code.split("\n"):
                if line.strip():
                    lines.append(f"{self.indent}{line}")

        if test_case.api_stubs:
            lines.append(f"{self.indent}# Setup API mocks")
            for stub in test_case.api_stubs:
                lines.extend(self._generate_api_mock(stub))

        if test_case.ui_actions:
            lines.append(f"{self.indent}# Execute UI actions")
            for action in test_case.ui_actions:
                lines.extend(self._generate_ui_action(action))

        if test_case.assertions:
            lines.append(f"{self.indent}# Verify expectations")
            for assertion in test_case.assertions:
                lines.extend(self._generate_assertion(assertion))

        if test_case.teardown_code:
            for line in test_case.teardown_code.split("\n"):
                if line.strip():
                    lines.append(f"{self.indent}{line}")

        return "\n".join(lines)

    def _generate_api_mock(self, stub: APIStub) -> List[str]:
        lines = []
        response_dict = {
            "status_code": stub.response.status_code,
            "headers": stub.response.headers,
            "body": stub.response.body,
        }
        response_json = json.dumps(response_dict, indent=12)
        lines.append(f"{self.indent}api_client.{stub.method.value.lower()}.return_value = {response_dict}")
        return lines

    def _generate_ui_action(self, action: UIAction) -> List[str]:
        lines = []
        if action.type == UIActionType.CLICK:
            lines.append(f'{self.indent}browser.click("{action.selector}")')
        elif action.type == UIActionType.TYPE:
            lines.append(f'{self.indent}browser.type("{action.selector}", "{action.value}")')
        elif action.type == UIActionType.SELECT:
            lines.append(f'{self.indent}browser.select("{action.selector}", "{action.value}")')
        elif action.type == UIActionType.NAVIGATE:
            lines.append(f'{self.indent}browser.navigate("{action.value}")')
        elif action.type == UIActionType.WAIT:
            lines.append(f"{self.indent}browser.wait({action.wait_time_ms})")
        elif action.type == UIActionType.SCROLL:
            lines.append(f'{self.indent}browser.scroll("{action.selector}")')
        elif action.type == UIActionType.HOVER:
            lines.append(f'{self.indent}browser.hover("{action.selector}")')
        return lines

    def _generate_assertion(self, assertion: TestAssertion) -> List[str]:
        lines = []
        if assertion.type == AssertionType.ELEMENT_VISIBLE:
            lines.append(f'{self.indent}assert browser.is_visible("{assertion.target}")')
        elif assertion.type == AssertionType.ELEMENT_VALUE:
            lines.append(f'{self.indent}assert browser.get_value("{assertion.target}") == "{assertion.expected_value}"')
        elif assertion.type == AssertionType.TEXT_CONTENT:
            lines.append(f'{self.indent}assert "{assertion.expected_value}" in browser.get_text("{assertion.target}")')
        elif assertion.type == AssertionType.API_CALLED:
            lines.append(f"{self.indent}assert api_client.{assertion.target}.called")
        elif assertion.type == AssertionType.HTTP_STATUS:
            lines.append(f"{self.indent}assert api_client.status_code == {assertion.expected_value}")
        return lines

    def _to_snake_case(self, name: str) -> str:
        result = []
        for i, char in enumerate(name):
            if char.isupper() and i > 0:
                result.append("_")
            result.append(char.lower())
        return "".join(result)


class TypeScriptHybridTestGenerator:
    def __init__(self, use_jest: bool = True):
        self.use_jest = use_jest
        self.indent = "  "

    def generate_test_file(self, suite: HybridTestSuite) -> str:
        lines = []
        lines.append(self._generate_imports())
        lines.append(self._generate_describe_block(suite))
        return "\n".join(lines)

    def _generate_imports(self) -> str:
        imports = [
            "import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';",
            "import { Browser, Page } from 'puppeteer';",
        ]
        return "\n".join(imports)

    def _generate_describe_block(self, suite: HybridTestSuite) -> str:
        lines = []
        lines.append("")
        lines.append(f"describe('{suite.name}', () => {{")
        lines.append(f"{self.indent}let browser: Browser;")
        lines.append(f"{self.indent}let page: Page;")
        lines.append(f"{self.indent}const baseUrl = '{suite.base_url}';")
        lines.append("")
        lines.append(f"{self.indent}beforeEach(async () => {{")
        lines.append(f"{self.indent}{self.indent}// Initialize browser and page")
        lines.append(f"{self.indent}}});")
        lines.append("")
        lines.append(f"{self.indent}afterEach(async () => {{")
        lines.append(f"{self.indent}{self.indent}// Cleanup")
        lines.append(f"{self.indent}}});")

        for test_case in suite.test_cases:
            lines.append("")
            lines.extend(self._generate_test_case(test_case))

        lines.append("});")
        return "\n".join(lines)

    def _generate_test_case(self, test_case: HybridTestCase) -> List[str]:
        lines = []
        test_name = test_case.name
        lines.append(f"{self.indent}it('{test_name}', async () => {{")

        if test_case.description:
            lines.append(f"{self.indent}{self.indent}// {test_case.description}")

        if test_case.api_stubs:
            lines.append(f"{self.indent}{self.indent}// Mock API endpoints")
            for stub in test_case.api_stubs:
                lines.extend(self._generate_mock_route(stub))

        if test_case.ui_actions:
            lines.append(f"{self.indent}{self.indent}// Execute UI actions")
            for action in test_case.ui_actions:
                lines.extend(self._generate_ui_action_ts(action))

        if test_case.assertions:
            lines.append(f"{self.indent}{self.indent}// Verify results")
            for assertion in test_case.assertions:
                lines.extend(self._generate_assertion_ts(assertion))

        lines.append(f"{self.indent}}});")
        return lines

    def _generate_mock_route(self, stub: APIStub) -> List[str]:
        lines = []
        method = stub.method.value.lower()
        route = f"baseUrl + '{stub.path}'"
        lines.append(
            f"{self.indent}{self.indent}{self.indent}await page.route('{stub.path}', route => {{",
        )
        lines.append(f"{self.indent}{self.indent}{self.indent}{self.indent}route.respond({{")
        lines.append(f"{self.indent}{self.indent}{self.indent}{self.indent}{self.indent}status: {stub.response.status_code},")
        lines.append(f'{self.indent}{self.indent}{self.indent}{self.indent}{self.indent}body: JSON.stringify({json.dumps(stub.response.body)}),')
        lines.append(f"{self.indent}{self.indent}{self.indent}{self.indent}}});")
        lines.append(f"{self.indent}{self.indent}{self.indent}}});")
        return lines

    def _generate_ui_action_ts(self, action: UIAction) -> List[str]:
        lines = []
        if action.type == UIActionType.CLICK:
            lines.append(f"{self.indent}{self.indent}{self.indent}await page.click('{action.selector}');")
        elif action.type == UIActionType.TYPE:
            lines.append(f"{self.indent}{self.indent}{self.indent}await page.type('{action.selector}', '{action.value}');")
        elif action.type == UIActionType.NAVIGATE:
            lines.append(f"{self.indent}{self.indent}{self.indent}await page.goto('{action.value}');")
        elif action.type == UIActionType.WAIT:
            lines.append(f"{self.indent}{self.indent}{self.indent}await page.waitForTimeout({action.wait_time_ms});")
        return lines

    def _generate_assertion_ts(self, assertion: TestAssertion) -> List[str]:
        lines = []
        if assertion.type == AssertionType.ELEMENT_VISIBLE:
            lines.append(f"{self.indent}{self.indent}{self.indent}const element = await page.$('{assertion.target}');")
            lines.append(f"{self.indent}{self.indent}{self.indent}expect(element).toBeTruthy();")
        elif assertion.type == AssertionType.TEXT_CONTENT:
            lines.append(f"{self.indent}{self.indent}{self.indent}const text = await page.$eval('{assertion.target}', el => el.textContent);")
            lines.append(
                f"{self.indent}{self.indent}{self.indent}expect(text).toContain('{assertion.expected_value}');",
            )
        return lines


class HybridTestGenerator:
    def __init__(self):
        self.py_generator = PythonHybridTestGenerator()
        self.ts_generator = TypeScriptHybridTestGenerator()

    def generate_python_tests(self, suite: HybridTestSuite) -> str:
        return self.py_generator.generate_test_file(suite)

    def generate_typescript_tests(self, suite: HybridTestSuite) -> str:
        return self.ts_generator.generate_test_file(suite)

    def generate_tests(self, suite: HybridTestSuite, language: str = "python") -> str:
        if language.lower() == "python":
            return self.generate_python_tests(suite)
        elif language.lower() in ("typescript", "ts"):
            return self.generate_typescript_tests(suite)
        else:
            raise ValueError(f"Unsupported language: {language}")
