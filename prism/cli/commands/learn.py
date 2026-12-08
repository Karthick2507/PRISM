"""Learn command - intelligent framework detection and pattern learning."""
import argparse
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.framework_scanner import FrameworkScanner


class LearnCommand(BaseCommand):
    """Auto-detect and learn from test frameworks (BDD, POM, Data-Driven, etc)."""

    name = "learn"
    description = "Auto-detect test framework and learn patterns from your codebase"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--path",
            type=str,
            required=True,
            help="Root path to scan (auto-detects framework type)"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run intelligent framework learning."""
        self.setup_logging(args.verbose)

        scan_path = Path(args.path)
        if not scan_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Path not found: {scan_path}",
                exit_code=1
            )

        self.logger.info(f"🔍 Scanning {scan_path} for test frameworks...")

        # Auto-detect framework type
        framework_type = self._detect_framework(scan_path)
        if not framework_type:
            return CommandResult(
                success=False,
                message=f"✗ Could not detect test framework. Please provide a valid test repo path.",
                exit_code=1
            )

        self.logger.info(f"✓ Detected framework: {framework_type}")

        # Scan using appropriate scanner
        scanner = FrameworkScanner()

        if framework_type == "karate":
            results = scanner.scan_karate_tests(str(scan_path))
        elif framework_type == "pytest":
            results = scanner.scan_pytest_tests(str(scan_path))
        else:
            return CommandResult(
                success=False,
                message=f"✗ Framework not yet supported: {framework_type}",
                exit_code=1
            )

        message = f"""
✓ Learning complete!

Framework: {framework_type.upper()}
Path: {scan_path}
Patterns Found: {len(results.get('patterns', {}))}
Conventions Extracted: {len(results.get('conventions', []))}

Knowledge base ready for shadow coding!
"""

        return CommandResult(
            success=True,
            message=message,
            exit_code=0,
            data=results
        )

    def _detect_framework(self, path: Path) -> str:
        """Auto-detect test framework type."""
        # Check for Karate indicators
        if list(path.glob("**/*.feature")):
            return "karate"

        if list(path.glob("**/pom.xml")):  # Maven project
            if list(path.glob("**/*.feature")):
                return "karate"

        # Check for pytest indicators
        if list(path.glob("**/test_*.py")) or list(path.glob("**/*_test.py")):
            return "pytest"

        if list(path.glob("**/conftest.py")):
            return "pytest"

        # Check for TestNG indicators
        if list(path.glob("**/testng.xml")):
            return "testng"

        # Check for Cucumber indicators
        if list(path.glob("**/cucumber.properties")):
            return "cucumber"

        # Check for general Java/Gradle test structure
        if list(path.glob("**/build.gradle")) and list(path.glob("**/src/test/**")):
            return "gradle-java"

        return None

    def _scan_and_parse_directory(self, path: Path, language: str) -> list:
        """Scan directory and parse files using AST-based parsers."""
        elements = []

        # Map language to file extensions
        lang_extensions = {
            "python": [".py"],
            "typescript": [".ts", ".tsx"],
            "javascript": [".js", ".jsx"],
            "java": [".java"],
            "csharp": [".cs"],
        }

        extensions = lang_extensions.get(language, [])

        # Find all relevant files
        files = []
        for ext in extensions:
            files.extend(path.glob(f"**/*{ext}"))

        # Parse each file
        for file_path in files:
            try:
                from prism.core.parsers.factory import ParserFactory
                parser = ParserFactory.get_parser(str(file_path))
                if parser:
                    file_elements = parser.parse()
                    elements.extend(file_elements)

                    if file_elements:
                        rel_path = file_path.relative_to(path)
                        self.logger.info(
                            f"  Parsed {rel_path}: {len(file_elements)} elements"
                        )
            except Exception as e:
                self.logger.debug(f"  Error parsing {file_path}: {e}")

        return elements
