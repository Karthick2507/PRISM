"""
Results Manager - Output Management for PRISM

Manages generated test code output to organized directories.
"""

import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class ResultsManager:
    """Manages output directories and file generation for PRISM results."""

    def __init__(self, base_dir: str = "prism/results"):
        """Initialize results manager with base output directory."""
        self.base_dir = Path(base_dir)
        self.ui_dir = self.base_dir / "ui"
        self.api_dir = self.base_dir / "api"
        self.session_dir = self.base_dir / "sessions"

        # Create directories
        self._create_directories()

        logger.info(f"ResultsManager initialized with base: {self.base_dir}")

    def _create_directories(self):
        """Create all necessary output directories."""
        self.ui_dir.mkdir(parents=True, exist_ok=True)
        self.api_dir.mkdir(parents=True, exist_ok=True)
        self.session_dir.mkdir(parents=True, exist_ok=True)

        logger.debug(f"Created output directories under {self.base_dir}")

    def save_ui_code(
        self,
        code: str,
        filename: str,
        framework: str = "playwright"
    ) -> Path:
        """Save generated UI test code."""
        if not filename.endswith(".py"):
            filename += ".py"

        output_path = self.ui_dir / filename

        # Add framework comment
        header = f"""# Generated UI Test Code - {framework.capitalize()}
# Generated: {datetime.now().isoformat()}
# Framework: {framework}
# PRISM Shadow Coding - UI Recording

"""
        full_code = header + code

        output_path.write_text(full_code)
        logger.info(f"Saved UI test code to: {output_path}")

        return output_path

    def save_api_code(
        self,
        code: str,
        filename: str,
        framework: str = "karate"
    ) -> Path:
        """Save generated API test code."""
        if not filename.endswith((".py", ".feature", ".java")):
            if framework == "karate":
                filename += ".feature"
            else:
                filename += ".py"

        output_path = self.api_dir / filename

        # Add framework comment
        if framework == "karate":
            header = f"""# Generated API Test Code - Karate
# Generated: {datetime.now().isoformat()}
# Framework: karate
# PRISM Shadow Coding - API Recording

"""
        else:
            header = f"""# Generated API Test Code - {framework.capitalize()}
# Generated: {datetime.now().isoformat()}
# Framework: {framework}
# PRISM Shadow Coding - API Recording

"""
        full_code = header + code

        output_path.write_text(full_code)
        logger.info(f"Saved API test code to: {output_path}")

        return output_path

    def save_session_data(
        self,
        session_data: Dict[str, Any],
        filename: str
    ) -> Path:
        """Save session recording data as JSON."""
        if not filename.endswith(".json"):
            filename += ".json"

        output_path = self.session_dir / filename

        with open(output_path, "w") as f:
            json.dump(session_data, f, indent=2)

        logger.info(f"Saved session data to: {output_path}")
        return output_path

    def load_session_data(self, filename: str) -> Dict[str, Any]:
        """Load session recording data from JSON."""
        if not filename.endswith(".json"):
            filename += ".json"

        file_path = self.session_dir / filename

        if not file_path.exists():
            logger.error(f"Session file not found: {file_path}")
            return {}

        with open(file_path, "r") as f:
            data = json.load(f)

        logger.info(f"Loaded session data from: {file_path}")
        return data

    def list_ui_tests(self) -> list:
        """List all generated UI tests."""
        return list(self.ui_dir.glob("*.py"))

    def list_api_tests(self) -> list:
        """List all generated API tests."""
        return list(self.api_dir.glob("*.*"))

    def list_sessions(self) -> list:
        """List all recorded sessions."""
        return list(self.session_dir.glob("*.json"))

    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all generated files."""
        return {
            "ui_tests": len(self.list_ui_tests()),
            "api_tests": len(self.list_api_tests()),
            "sessions": len(self.list_sessions()),
            "ui_dir": str(self.ui_dir),
            "api_dir": str(self.api_dir),
            "session_dir": str(self.session_dir),
        }

    def print_summary(self):
        """Print summary of results."""
        summary = self.get_summary()
        print("\n📊 PRISM Results Summary")
        print("=" * 50)
        print(f"UI Tests Generated:    {summary['ui_tests']}")
        print(f"API Tests Generated:   {summary['api_tests']}")
        print(f"Sessions Recorded:     {summary['sessions']}")
        print(f"\nUI Output:    {summary['ui_dir']}")
        print(f"API Output:   {summary['api_dir']}")
        print(f"Sessions:     {summary['session_dir']}")
        print("=" * 50)
