"""Shadow Record command - Record + Auto-Transform in ONE step."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.code_transformer import CodeTransformer
import logging

logger = logging.getLogger(__name__)


class ShadowRecordCommand(BaseCommand):
    """Record UI interactions and automatically transform to framework code."""

    name = "shadow-record"
    description = "Record UI with Playwright + auto-transform to framework code"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--url",
            type=str,
            required=True,
            help="URL to record (e.g., https://app.example.com)"
        )
        parser.add_argument(
            "--knowledge-base",
            type=str,
            required=True,
            help="Knowledge base JSON file (from 'prism learn')"
        )
        parser.add_argument(
            "--output",
            type=str,
            required=True,
            help="Output file for production-ready code"
        )
        parser.add_argument(
            "--browser",
            type=str,
            choices=["chromium", "firefox", "webkit"],
            default="chromium",
            help="Browser to use"
        )
        parser.add_argument(
            "--headless",
            action="store_true",
            default=False,
            help="Run in headless mode"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run shadow recording with auto-transformation."""
        self.setup_logging(args.verbose)

        # Validate inputs
        url = args.url
        kb_path = Path(args.knowledge_base)
        output_path = Path(args.output)

        if not kb_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Knowledge base file not found: {kb_path}",
                exit_code=1
            )

        try:
            knowledge_base = json.loads(kb_path.read_text())
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"✗ Error reading knowledge base: {str(e)}",
                exit_code=1
            )

        self.logger.info("=" * 60)
        self.logger.info("🎬 PRISM Shadow Recording - Auto-Transform Pipeline")
        self.logger.info("=" * 60)
        self.logger.info(f"URL: {url}")
        self.logger.info(f"Browser: {args.browser}")
        self.logger.info(f"Framework: {knowledge_base.get('framework').upper()}")
        self.logger.info(f"Language: {knowledge_base.get('language').upper()}")
        self.logger.info("")
        self.logger.info("Recording starting...")
        self.logger.info("💡 TIP: Interact with the application, then press Ctrl+C to stop")
        self.logger.info("")

        # Step 1: Record with Playwright codegen
        try:
            recorded_code = self._record_with_playwright(url, args.browser, args.headless)
        except KeyboardInterrupt:
            self.logger.info("\n✓ Recording stopped by user")
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"✗ Recording failed: {str(e)}",
                exit_code=1
            )

        self.logger.info("\n📝 Recording complete! Processing...")

        # Step 2: Transform recorded code
        try:
            transformer = CodeTransformer(knowledge_base)
            transformed_code = transformer.transform(recorded_code)
        except Exception as e:
            self.logger.error(f"Transformation failed: {str(e)}")
            return CommandResult(
                success=False,
                message=f"✗ Transformation failed: {str(e)}",
                exit_code=1
            )

        # Step 3: Save production-ready code
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(transformed_code)
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"✗ Error saving output: {str(e)}",
                exit_code=1
            )

        message = f"""
{'='*60}
✓ SHADOW RECORDING COMPLETE!
{'='*60}

📊 Results:
  ├─ Recording: ✓ Complete
  ├─ Transformation: ✓ Complete
  └─ Output: ✓ Saved

📂 Production-Ready Code:
  {output_path.absolute()}

🎯 Framework: {knowledge_base.get('language').upper()} + {knowledge_base.get('framework').upper()}

📋 Next Steps:
  1. Review the generated code
  2. Add any custom logic if needed
  3. Commit to your repository:
     git add {output_path.name}
     git commit -m "Add UI automation tests"

{'='*60}
"""

        return CommandResult(
            success=True,
            message=message,
            exit_code=0,
            data={
                "output": str(output_path.absolute()),
                "language": knowledge_base.get("language"),
                "framework": knowledge_base.get("framework"),
            }
        )

    def _record_with_playwright(self, url: str, browser: str, headless: bool) -> str:
        """Record interactions using Playwright codegen."""

        # Create temporary file for recording
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.js', delete=False) as f:
            temp_file = f.name

        try:
            # Build playwright codegen command
            cmd = [
                "npx",
                "playwright",
                "codegen",
                "--output", temp_file,
                "--browser", browser,
            ]

            if headless:
                cmd.append("--headed=false")
            else:
                cmd.append("--headed=true")

            cmd.append(url)

            self.logger.info(f"Command: {' '.join(cmd)}\n")

            # Run playwright codegen
            result = subprocess.run(
                cmd,
                capture_output=False,
                text=True,
                check=False
            )

            # Read recorded code
            recorded_code = Path(temp_file).read_text()
            return recorded_code

        finally:
            # Cleanup temp file
            Path(temp_file).unlink(missing_ok=True)
