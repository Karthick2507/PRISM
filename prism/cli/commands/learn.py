"""Learn command - universal framework analyzer."""
import argparse
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.universal_framework_analyzer import UniversalFrameworkAnalyzer
import json


class LearnCommand(BaseCommand):
    """Learn from ANY test framework in ANY language using Playwright for recording."""

    name = "learn"
    description = "Analyze ANY test framework (ANY language) and extract universal patterns"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--path",
            type=str,
            required=True,
            help="Root path to scan (auto-detects language and framework)"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Save knowledge base to JSON file"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run universal framework learning."""
        self.setup_logging(args.verbose)

        scan_path = Path(args.path)
        if not scan_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Path not found: {scan_path}",
                exit_code=1
            )

        self.logger.info(f"🔍 Analyzing {scan_path}...")

        # Create analyzer
        analyzer = UniversalFrameworkAnalyzer()

        # Detect language
        language = analyzer.detect_language(str(scan_path))
        if not language:
            return CommandResult(
                success=False,
                message=f"✗ Could not detect programming language",
                exit_code=1
            )

        # Detect framework
        framework = analyzer.detect_framework(str(scan_path))

        # Extract universal patterns
        patterns = analyzer.extract_universal_patterns(str(scan_path))

        # Build knowledge base
        knowledge_base = {
            "language": patterns["language"],
            "framework": patterns["framework"],
            "patterns": {
                "structure": patterns["structure"],
                "naming": patterns["naming"],
                "assertions": patterns["assertions"],
                "locators": patterns["locators"],
                "waits": patterns["waits"],
                "data_management": patterns["data_management"],
                "setup_teardown": patterns["setup_teardown"],
                "page_objects": patterns["page_objects"],
                "configuration": patterns["configuration"],
                "error_handling": patterns["error_handling"],
            },
            "recommendations": self._generate_recommendations(patterns),
        }

        # Save if requested
        if args.output:
            output_file = Path(args.output)
            output_file.write_text(json.dumps(knowledge_base, indent=2))
            self.logger.info(f"✓ Knowledge base saved to: {output_file}")

        message = f"""
✓ Learning complete!

Language: {patterns['language'].upper()}
Framework: {patterns['framework'].upper()}

Extracted Patterns:
  ├─ Structure: {len(patterns['structure'])} types
  ├─ Naming Conventions: {len(patterns['naming'])} patterns
  ├─ Assertions: {len(patterns['assertions'])} patterns
  ├─ Locators: {len(patterns['locators'])} strategies
  ├─ Waits: {len(patterns['waits'])} types
  ├─ Data Management: {len(patterns['data_management'])} patterns
  ├─ Setup/Teardown: {len(patterns['setup_teardown'])} hooks
  ├─ Page Objects: {len(patterns['page_objects'])} patterns
  ├─ Configuration: {len(patterns['configuration'])} patterns
  └─ Error Handling: {len(patterns['error_handling'])} patterns

Knowledge base ready! Use with Playwright codegen for shadow coding.
"""

        return CommandResult(
            success=True,
            message=message,
            exit_code=0,
            data=knowledge_base
        )

    def _generate_recommendations(self, patterns: dict) -> list:
        """Generate recommendations based on learned patterns."""
        return [
            "✓ Use Playwright codegen to record user interactions",
            "✓ Generated code will match your framework's style",
            "✓ Supports " + patterns["language"].upper() + " with " + patterns["framework"].upper(),
            "✓ Ready for shadow coding workflow",
        ]
