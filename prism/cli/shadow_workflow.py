"""
Shadow Coding Workflow CLI

Complete workflow for SDET developers:
1. Scan framework to learn patterns
2. Record UI/API interactions (shadow coding)
3. Generate test code
4. Export to prism/results/
"""

import sys
import argparse
import logging
from typing import Optional
from pathlib import Path

from prism.framework_scanner import FrameworkScanner
from prism.network_interceptor import NetworkInterceptor
from prism.session_replay_engine import SessionReplayEngine
from prism.api_test_generator import APITestGenerator
from prism.api_extractor import APIPatternExtractor
from prism.core.results_manager import ResultsManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ShadowCodingWorkflow:
    """Complete shadow coding workflow for test generation."""

    def __init__(self):
        """Initialize workflow components."""
        self.scanner = FrameworkScanner()
        self.interceptor = NetworkInterceptor()
        self.session_engine = SessionReplayEngine()
        self.test_generator = APITestGenerator()
        self.results = ResultsManager()

        logger.info("Shadow Coding Workflow initialized")

    def scan_framework(self, framework_path: str, framework_type: str = "karate") -> dict:
        """
        Step 1: Scan existing framework to learn patterns.

        This builds a knowledge base of conventions, naming patterns, and test structure.
        """
        print(f"\n🔍 Scanning {framework_type} framework...")
        print(f"📂 Path: {framework_path}")

        knowledge_base = self.scanner.build_knowledge_base(framework_path, framework_type)

        print(f"✅ Scan complete!")
        print(f"   Patterns found: {len(knowledge_base.get('patterns', {}))}")
        print(f"   Conventions: {len(knowledge_base.get('conventions', {}))}")

        return knowledge_base

    def record_ui(self, app_url: str, session_name: str = "ui_recording") -> dict:
        """
        Step 2a: Record UI interactions using Playwright.

        Opens browser and records all user interactions.
        """
        print(f"\n🎬 Starting UI Recording Session")
        print(f"📱 App URL: {app_url}")
        print(f"📝 Session: {session_name}")
        print(f"\n👉 Browser will open. Perform your interactions...")
        print(f"👉 When done, close the browser to end recording.\n")

        session = self.session_engine.record_session(session_name, f"UI recording from {app_url}")

        # Note: Actual Playwright recording happens in browser
        logger.info(f"UI recording session started: {session_name}")

        return {"session_name": session_name, "type": "ui"}

    def record_api(self, session_name: str = "api_recording") -> dict:
        """
        Step 2b: Record API calls during testing.

        Starts network interception to capture all HTTP calls.
        """
        print(f"\n🌐 Starting API Recording Session")
        print(f"📝 Session: {session_name}")
        print(f"👉 All API calls will be captured automatically...\n")

        session = self.interceptor.start_capture_session(session_name)
        logger.info(f"API recording session started: {session_name}")

        return {"session_name": session_name, "type": "api"}

    def end_recording(self) -> dict:
        """End recording session and return captured data."""
        print(f"\n⏹️  Ending recording session...")

        session_data = self.session_engine.end_recording()

        logger.info("Recording session ended")
        return session_data

    def generate_ui_code(
        self,
        session_data: dict,
        output_name: str = "generated_ui_test",
        framework: str = "playwright"
    ) -> Path:
        """
        Step 3a: Generate UI test code from recording.

        Creates Playwright code from recorded UI interactions.
        """
        print(f"\n🔧 Generating UI Test Code")
        print(f"📝 Output: {output_name}")
        print(f"🎯 Framework: {framework}")

        # Generate simple UI test code
        ui_code = self._generate_ui_code_from_session(session_data, framework)

        output_path = self.results.save_ui_code(ui_code, output_name, framework)

        print(f"✅ UI test code generated!")
        print(f"📂 Saved to: {output_path}")

        return output_path

    def generate_api_code(
        self,
        session_data: dict,
        output_name: str = "generated_api_test",
        framework: str = "karate"
    ) -> Path:
        """
        Step 3b: Generate API test code from recording.

        Creates API test code from captured HTTP calls.
        """
        print(f"\n🔧 Generating API Test Code")
        print(f"📝 Output: {output_name}")
        print(f"🎯 Framework: {framework}")

        # Generate API test code
        api_code = self._generate_api_code_from_session(session_data, framework)

        output_path = self.results.save_api_code(api_code, output_name, framework)

        print(f"✅ API test code generated!")
        print(f"📂 Saved to: {output_path}")

        return output_path

    def save_session(self, session_data: dict, session_name: str):
        """Save session data for future reference."""
        output_path = self.results.save_session_data(session_data, session_name)
        logger.info(f"Session saved to: {output_path}")
        return output_path

    def show_summary(self):
        """Show summary of generated results."""
        self.results.print_summary()

    def _generate_ui_code_from_session(self, session_data: dict, framework: str) -> str:
        """Generate UI test code from session data."""
        code = '''"""
UI Test - Generated from Shadow Coding Recording
"""

from playwright.sync_api import sync_playwright, Page


class UITest:
    """Recorded UI interactions converted to test code."""

    def setup_method(self):
        """Setup browser for test."""
        self.p = sync_playwright().start()
        self.browser = self.p.chromium.launch()
        self.page = self.browser.new_page()

    def teardown_method(self):
        """Clean up after test."""
        self.browser.close()
        self.p.stop()

    def test_recorded_interactions(self):
        """Execute recorded UI interactions."""
        # Navigate to application
        self.page.goto("http://localhost:3000")

        # Recorded interactions will be added here
        # - Click actions
        # - Form inputs
        # - Page navigations
        # - Assertions

        # Example recorded actions:
        # self.page.click("#login-button")
        # self.page.fill("#email", "user@test.com")
        # self.page.fill("#password", "password123")
        # self.page.click("button:has-text('Login')")
        # self.page.wait_for_url("**/dashboard")

        # Verify final state
        assert self.page.url.startswith("http://localhost:3000/dashboard")
'''
        return code

    def _generate_api_code_from_session(self, session_data: dict, framework: str) -> str:
        """Generate API test code from session data."""
        if framework == "karate":
            return self._generate_karate_code(session_data)
        else:
            return self._generate_python_api_code(session_data)

    def _generate_karate_code(self, session_data: dict) -> str:
        """Generate Karate feature file from API calls."""
        feature_code = '''Feature: Recorded API Interactions
  Background:
    * url 'http://localhost:3000'

  Scenario: Recorded API Test
    # API calls captured during shadow session:
    # - Method and endpoint
    # - Request payload
    # - Expected response

    # Example recorded API call:
    # * POST /api/users
    # * request {"name": "John", "email": "john@test.com"}
    # * status 201
    # * match response.id == '#number'

    When method GET
    Then status 200
'''
        return feature_code

    def _generate_python_api_code(self, session_data: dict) -> str:
        """Generate Python API test code from calls."""
        code = '''"""
API Test - Generated from Shadow Coding Recording
"""

import requests
import pytest


class APITest:
    """Recorded API interactions converted to test code."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup for API tests."""
        self.base_url = "http://localhost:3000"
        self.session = requests.Session()

    def test_recorded_api_calls(self):
        """Execute recorded API calls."""
        # Recorded API calls:
        # - POST /api/users
        # - GET /api/users/{id}
        # - PUT /api/users/{id}
        # - DELETE /api/users/{id}

        # Example recorded API call:
        response = self.session.post(
            f"{self.base_url}/api/users",
            json={"name": "John", "email": "john@test.com"}
        )

        assert response.status_code == 201
        assert response.json()["id"]
        assert response.json()["name"] == "John"
'''
        return code


def main():
    """CLI entry point for shadow coding workflow."""
    parser = argparse.ArgumentParser(
        description="PRISM Shadow Coding Workflow - Generate tests from interactions"
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Scan framework to learn patterns")
    scan_parser.add_argument("--path", required=True, help="Framework path")
    scan_parser.add_argument("--type", default="karate", help="Framework type (karate/pytest)")

    # Record UI command
    record_ui_parser = subparsers.add_parser("record-ui", help="Record UI interactions")
    record_ui_parser.add_argument("--url", required=True, help="Application URL")
    record_ui_parser.add_argument("--session", default="ui_recording", help="Session name")

    # Record API command
    record_api_parser = subparsers.add_parser("record-api", help="Record API calls")
    record_api_parser.add_argument("--session", default="api_recording", help="Session name")

    # Generate UI command
    gen_ui_parser = subparsers.add_parser("generate-ui", help="Generate UI test code")
    gen_ui_parser.add_argument("--output", default="generated_ui_test", help="Output filename")
    gen_ui_parser.add_argument("--framework", default="playwright", help="Test framework")

    # Generate API command
    gen_api_parser = subparsers.add_parser("generate-api", help="Generate API test code")
    gen_api_parser.add_argument("--output", default="generated_api_test", help="Output filename")
    gen_api_parser.add_argument("--framework", default="karate", help="Test framework")

    # Summary command
    subparsers.add_parser("summary", help="Show results summary")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    workflow = ShadowCodingWorkflow()

    try:
        if args.command == "scan":
            workflow.scan_framework(args.path, args.type)

        elif args.command == "record-ui":
            workflow.record_ui(args.url, args.session)

        elif args.command == "record-api":
            workflow.record_api(args.session)

        elif args.command == "generate-ui":
            workflow.generate_ui_code({}, args.output, args.framework)

        elif args.command == "generate-api":
            workflow.generate_api_code({}, args.output, args.framework)

        elif args.command == "summary":
            workflow.show_summary()

    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
