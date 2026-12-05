"""Transpile recorded events to test code in multiple languages."""
import logging
from typing import List, Optional
from prism.browser.page import PageEvent

logger = logging.getLogger(__name__)


class EventTranspiler:
    """Convert recorded events to test code."""

    def __init__(self, language: str = "python"):
        """Initialize transpiler.

        Args:
            language: Target language (python, typescript, javascript, java, csharp)
        """
        self.language = language.lower()
        self.valid_languages = ["python", "typescript", "javascript", "java", "csharp"]

        if self.language not in self.valid_languages:
            raise ValueError(f"Unsupported language: {language}")

    def transpile(self, events: List[PageEvent], class_name: str = "TestRecording") -> str:
        """Transpile events to test code.

        Args:
            events: List of recorded events
            class_name: Generated test class name

        Returns:
            Generated test code as string
        """
        if self.language == "python":
            return self._transpile_python(events, class_name)
        elif self.language == "typescript":
            return self._transpile_typescript(events, class_name)
        elif self.language == "javascript":
            return self._transpile_javascript(events, class_name)
        elif self.language == "java":
            return self._transpile_java(events, class_name)
        elif self.language == "csharp":
            return self._transpile_csharp(events, class_name)

        return ""

    def _transpile_python(self, events: List[PageEvent], class_name: str) -> str:
        """Generate Python test code."""
        lines = [
            "import pytest",
            "from playwright.sync_api import sync_playwright",
            "",
            "",
            f"class {class_name}:",
            '    """Generated test from shadow coding."""',
            "",
            "    def test_recorded_sequence(self):",
            "        with sync_playwright() as p:",
            "            browser = p.chromium.launch(headless=True)",
            "            page = browser.new_page()",
            "",
        ]

        for i, event in enumerate(events):
            if event.event_type == "navigate":
                lines.append(f'            page.goto("{event.url}")')

            elif event.event_type == "click":
                lines.append(f'            # Click: {event.element_text or event.locator_value}')
                lines.append(f'            page.locator("{event.locator_value}").click()')

            elif event.event_type == "input":
                lines.append(f'            # Fill: {event.locator_value}')
                lines.append(f'            page.locator("{event.locator_value}").fill("{event.text}")')

            if i < len(events) - 1:
                lines.append('            page.wait_for_load_state()')
                lines.append("")

        lines.extend([
            "",
            "            page.close()",
            "            browser.close()",
            "",
        ])

        return "\n".join(lines)

    def _transpile_typescript(self, events: List[PageEvent], class_name: str) -> str:
        """Generate TypeScript test code."""
        lines = [
            "import { test, expect } from '@playwright/test';",
            "",
            f"test('{class_name}', async ({{ page }}) => {{",
        ]

        for event in events:
            if event.event_type == "navigate":
                lines.append(f'  await page.goto("{event.url}");')

            elif event.event_type == "click":
                lines.append(f'  // Click: {event.element_text or event.locator_value}')
                lines.append(f'  await page.locator("{event.locator_value}").click();')

            elif event.event_type == "input":
                lines.append(f'  // Fill: {event.locator_value}')
                lines.append(f'  await page.locator("{event.locator_value}").fill("{event.text}");')

            lines.append('  await page.waitForLoadState();')

        lines.append("});")
        return "\n".join(lines)

    def _transpile_javascript(self, events: List[PageEvent], class_name: str) -> str:
        """Generate JavaScript test code."""
        lines = [
            "const { chromium } = require('playwright');",
            "",
            f"async function {self._to_camel_case(class_name)}() {{",
            "  const browser = await chromium.launch();",
            "  const page = await browser.newPage();",
            "",
        ]

        for event in events:
            if event.event_type == "navigate":
                lines.append(f'  await page.goto("{event.url}");')

            elif event.event_type == "click":
                lines.append(f'  // Click: {event.element_text or event.locator_value}')
                lines.append(f'  await page.locator("{event.locator_value}").click();')

            elif event.event_type == "input":
                lines.append(f'  // Fill: {event.locator_value}')
                lines.append(f'  await page.locator("{event.locator_value}").fill("{event.text}");')

            lines.append('  await page.waitForLoadState();')

        lines.extend([
            "",
            "  await page.close();",
            "  await browser.close();",
            "}",
            "",
            f"{self._to_camel_case(class_name)}();",
        ])

        return "\n".join(lines)

    def _transpile_java(self, events: List[PageEvent], class_name: str) -> str:
        """Generate Java test code."""
        lines = [
            "import com.microsoft.playwright.*;",
            "",
            f"public class {class_name} {{",
            "    public static void main(String[] args) {",
            "        try (Playwright playwright = Playwright.create()) {",
            "            Browser browser = playwright.chromium().launch();",
            "            Page page = browser.newContext().newPage();",
            "",
        ]

        for event in events:
            if event.event_type == "navigate":
                lines.append(f'            page.navigate("{event.url}");')

            elif event.event_type == "click":
                lines.append(f'            // Click: {event.element_text or event.locator_value}')
                lines.append(f'            page.locator("{event.locator_value}").click();')

            elif event.event_type == "input":
                lines.append(f'            // Fill: {event.locator_value}')
                lines.append(f'            page.locator("{event.locator_value}").fill("{event.text}");')

            lines.append('            page.waitForLoadState();')

        lines.extend([
            "",
            "            page.close();",
            "            browser.close();",
            "        }",
            "    }",
            "}",
        ])

        return "\n".join(lines)

    def _transpile_csharp(self, events: List[PageEvent], class_name: str) -> str:
        """Generate C# test code."""
        lines = [
            "using Microsoft.Playwright;",
            "using System.Threading.Tasks;",
            "",
            f"public class {class_name}",
            "{",
            "    [Test]",
            "    public async Task RecordedSequence()",
            "    {",
            "        using var playwright = await Playwright.CreateAsync();",
            "        await using var browser = await playwright.Chromium.LaunchAsync();",
            "        var page = await browser.NewPageAsync();",
            "",
        ]

        for event in events:
            if event.event_type == "navigate":
                lines.append(f'        await page.GotoAsync("{event.url}");')

            elif event.event_type == "click":
                lines.append(f'        // Click: {event.element_text or event.locator_value}')
                lines.append(f'        await page.Locator("{event.locator_value}").ClickAsync();')

            elif event.event_type == "input":
                lines.append(f'        // Fill: {event.locator_value}')
                lines.append(f'        await page.Locator("{event.locator_value}").FillAsync("{event.text}");')

            lines.append('        await page.WaitForLoadStateAsync();')

        lines.extend([
            "",
            "        await page.CloseAsync();",
            "    }",
            "}",
        ])

        return "\n".join(lines)

    @staticmethod
    def _to_camel_case(snake_str: str) -> str:
        """Convert snake_case to camelCase."""
        components = snake_str.split('_')
        return components[0] + ''.join(x.title() for x in components[1:])
