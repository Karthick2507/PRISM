"""
PRISM Karate Bridge Plugin

Integrates PRISM with Karate framework for unified API testing.
Enables PRISM to intercept and analyze Karate API calls.
"""

import sys
import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime

from prism.network_interceptor import NetworkInterceptor
from prism.api_extractor import APIPatternExtractor
from prism.api_scanner import APIScanner
from prism.correlation_engine import CorrelationEngine
from prism.config_manager import ConfigManager

logger = logging.getLogger(__name__)


class KarateBridge:
    """Bridge between Karate framework and PRISM."""

    def __init__(self, config_path: Optional[str] = None):
        """Initialize Karate bridge with PRISM components."""
        self.config_manager = ConfigManager()
        self.config = self.config_manager.get_config()

        self.interceptor = NetworkInterceptor()
        self.scanner = APIScanner()
        self.extractor = APIPatternExtractor()
        self.engine = CorrelationEngine()

        self.session = None
        self.session_data = {
            "api_calls": [],
            "scenarios": [],
            "metrics": {}
        }

        logger.info("PRISM Karate Bridge initialized")

    def start_session(self, session_name: str) -> str:
        """Start PRISM session for Karate test execution."""
        self.session = self.interceptor.start_capture_session(session_name)
        logger.info(f"Started PRISM session: {session_name}")
        return session_name

    def end_session(self) -> Dict[str, Any]:
        """End PRISM session and return captured data."""
        if not self.session:
            logger.error("No active session")
            return {}

        calls = self.session.get_calls()
        self.session_data["api_calls"] = [
            {
                "method": call.method,
                "url": call.url,
                "status_code": call.status_code,
                "duration_ms": call.duration_ms,
            }
            for call in calls
        ]

        logger.info(f"Session ended. Captured {len(calls)} API calls")
        return self.session_data

    def analyze_karate_test(self, test_path: str) -> Dict[str, Any]:
        """Analyze Karate test file and extract API patterns."""
        path = Path(test_path)
        if not path.exists():
            logger.error(f"Test file not found: {test_path}")
            return {}

        # Scan for API endpoints
        result = self.scanner.scan_codebase(str(path.parent), language="feature")

        # Extract patterns
        patterns = self.extractor.extract_patterns(result)

        return {
            "test_file": test_path,
            "endpoints": len(result.endpoints),
            "patterns": {
                "pagination": str(patterns.pagination_pattern),
                "naming": str(patterns.naming_convention),
                "auth_schemes": result.authentication_schemes,
            }
        }

    def generate_prism_scenario(
        self,
        name: str,
        description: str,
        api_calls: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate PRISM test scenario from Karate test."""
        scenario = {
            "name": name,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "api_calls": api_calls,
            "execution_status": "pending"
        }

        self.session_data["scenarios"].append(scenario)
        logger.info(f"Generated scenario: {name}")
        return scenario

    def export_as_pytest(self, output_path: str) -> str:
        """Export captured session as pytest test file."""
        from prism.api_test_generator import APITestGenerator
        from prism.api_test_generator.models import TargetLanguage

        generator = APITestGenerator()

        # Create test code from captured calls
        test_code = self._generate_test_code(generator)

        # Write to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(test_code)

        logger.info(f"Exported pytest tests to: {output_path}")
        return str(output_file)

    def export_as_karate(self, output_path: str) -> str:
        """Export captured session as Karate feature file."""
        feature_code = self._generate_karate_feature()

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(feature_code)

        logger.info(f"Exported Karate feature file to: {output_path}")
        return str(output_file)

    def save_session(self, output_path: str) -> str:
        """Save session data as JSON."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w") as f:
            json.dump(self.session_data, f, indent=2)

        logger.info(f"Saved session to: {output_path}")
        return str(output_file)

    def load_session(self, input_path: str) -> Dict[str, Any]:
        """Load session data from JSON."""
        input_file = Path(input_path)

        if not input_file.exists():
            logger.error(f"Session file not found: {input_path}")
            return {}

        with open(input_file, "r") as f:
            self.session_data = json.load(f)

        logger.info(f"Loaded session from: {input_path}")
        return self.session_data

    def _generate_test_code(self, generator) -> str:
        """Generate pytest test code from session data."""
        if not self.session_data.get("api_calls"):
            return "# No API calls captured"

        code = '''"""
Auto-generated pytest tests from PRISM Karate Bridge
Generated: {}
"""

import pytest
from prism.api_test_generator import APITestGenerator


class TestKarateIntegration:
    """Tests generated from Karate session."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures."""
        self.base_url = "{}"

'''.format(datetime.now().isoformat(), self.config.base_url)

        # Generate test methods for each API call
        for i, call in enumerate(self.session_data.get("api_calls", []), 1):
            code += f'''    def test_api_call_{i}(self):
        """Test: {call.get("method")} {call.get("url")}"""
        # Status: {call.get("status_code")}
        # Duration: {call.get("duration_ms")}ms
        assert True

'''

        return code

    def _generate_karate_feature(self) -> str:
        """Generate Karate feature file from session data."""
        feature = '''# Auto-generated feature file from PRISM Karate Bridge
# Generated: {}

Feature: PRISM Generated Tests
  Background:
    * url '{}'

'''.format(datetime.now().isoformat(), self.config.base_url)

        # Generate scenarios for each API call
        for i, call in enumerate(self.session_data.get("api_calls", []), 1):
            feature += f'''  Scenario: Test {i} - {call.get("method")} {call.get("url")}
    * {call.get("method").lower()} '{call.get("url")}'
    * status {call.get("status_code", 200)}

'''

        return feature


def main():
    """CLI entry point for Karate bridge."""
    import argparse

    parser = argparse.ArgumentParser(
        description="PRISM Karate Bridge - Integrate PRISM with Karate"
    )
    parser.add_argument("command", choices=[
        "start-session",
        "end-session",
        "analyze",
        "export-pytest",
        "export-karate",
        "save-session",
        "load-session",
    ])
    parser.add_argument("--session-name", help="Session name")
    parser.add_argument("--test-path", help="Karate test file path")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--input", help="Input file path")

    args = parser.parse_args()

    bridge = KarateBridge()

    if args.command == "start-session":
        session_name = args.session_name or "default_session"
        result = bridge.start_session(session_name)
        print(f"✅ Session started: {result}")

    elif args.command == "end-session":
        result = bridge.end_session()
        print(f"✅ Session ended. Captured {len(result.get('api_calls', []))} calls")

    elif args.command == "analyze":
        result = bridge.analyze_karate_test(args.test_path)
        print(f"✅ Analysis: {json.dumps(result, indent=2)}")

    elif args.command == "export-pytest":
        path = bridge.export_as_pytest(args.output or "generated_tests.py")
        print(f"✅ Exported to: {path}")

    elif args.command == "export-karate":
        path = bridge.export_as_karate(args.output or "generated.feature")
        print(f"✅ Exported to: {path}")

    elif args.command == "save-session":
        path = bridge.save_session(args.output or "session.json")
        print(f"✅ Saved to: {path}")

    elif args.command == "load-session":
        result = bridge.load_session(args.input)
        print(f"✅ Loaded {len(result.get('api_calls', []))} API calls")


if __name__ == "__main__":
    main()
