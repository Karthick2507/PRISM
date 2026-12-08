"""Transform command - Convert Playwright code to framework standards."""
import argparse
import json
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.code_transformer import CodeTransformer


class TransformCommand(BaseCommand):
    """Transform Playwright code to framework standards using learned patterns."""

    name = "transform"
    description = "Transform Playwright code to your framework's standards"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--input",
            type=str,
            required=True,
            help="Input file with Playwright code"
        )
        parser.add_argument(
            "--knowledge-base",
            type=str,
            required=True,
            help="Knowledge base JSON file (output from 'prism learn')"
        )
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Output file for transformed code"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run code transformation."""
        self.setup_logging(args.verbose)

        # Read input file
        input_path = Path(args.input)
        if not input_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Input file not found: {input_path}",
                exit_code=1
            )

        # Read knowledge base
        kb_path = Path(args.knowledge_base)
        if not kb_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Knowledge base file not found: {kb_path}",
                exit_code=1
            )

        try:
            playwright_code = input_path.read_text()
            knowledge_base = json.loads(kb_path.read_text())
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"✗ Error reading files: {str(e)}",
                exit_code=1
            )

        self.logger.info(f"🔄 Transforming Playwright code...")
        self.logger.info(f"Input: {input_path}")
        self.logger.info(f"Knowledge base: {kb_path}")
        self.logger.info(f"Target: {knowledge_base.get('language')} + {knowledge_base.get('framework')}")

        try:
            # Transform code
            transformer = CodeTransformer(knowledge_base)
            transformed_code = transformer.transform(playwright_code)

            # Save output
            if args.output:
                output_path = Path(args.output)
                output_path.write_text(transformed_code)
                self.logger.info(f"✓ Transformed code saved to: {output_path}")
            else:
                # Print to stdout
                print(transformed_code)

            message = f"""
✓ Transformation complete!

Input: {input_path}
Knowledge Base: {kb_path}
Target Language: {knowledge_base.get('language').upper()}
Target Framework: {knowledge_base.get('framework').upper()}

Transformed code is ready to use!
"""
            if args.output:
                message += f"\nOutput saved to: {Path(args.output).absolute()}"

            return CommandResult(
                success=True,
                message=message,
                exit_code=0,
                data={
                    "input": str(input_path),
                    "output": args.output or "stdout",
                    "language": knowledge_base.get("language"),
                    "framework": knowledge_base.get("framework"),
                }
            )

        except Exception as e:
            self.logger.error(f"Transformation failed: {str(e)}")
            return CommandResult(
                success=False,
                message=f"✗ Transformation failed: {str(e)}",
                exit_code=1
            )
