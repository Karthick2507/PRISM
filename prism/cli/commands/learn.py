"""Learn command - analyze and classify application structure."""
import argparse
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.core.parsers.factory import ParserFactory


class LearnCommand(BaseCommand):
    """Learn and classify application structure."""

    name = "learn"
    description = "Analyze and classify application structure"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--scan",
            type=str,
            required=True,
            help="Path to scan for application files"
        )
        parser.add_argument(
            "--framework",
            type=str,
            choices=["playwright", "selenium", "cypress"],
            default="playwright",
            help="Test framework to use"
        )
        parser.add_argument(
            "--language",
            type=str,
            choices=["python", "typescript", "javascript", "java", "csharp"],
            default="python",
            help="Target language"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run learning analysis."""
        self.setup_logging(args.verbose)

        scan_path = Path(args.scan)
        if not scan_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Scan path not found: {scan_path}",
                exit_code=1
            )

        # TODO: Implement role selection workflow
        # Step 1: Show role options to user
        # Step 2: Scan files
        # Step 3: Classify into roles
        # Step 4: Store in registry

        self.logger.info(f"Scanning {scan_path} for {args.language} files...")
        self.logger.info(f"Framework: {args.framework}")

        # Scan and parse files using AST-based parsers
        parsed_elements = self._scan_and_parse_directory(scan_path, args.language)

        return CommandResult(
            success=True,
            message=f"✓ Learning complete — Found {len(parsed_elements)} code elements",
            exit_code=0,
            data={"elements_found": len(parsed_elements), "language": args.language}
        )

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
