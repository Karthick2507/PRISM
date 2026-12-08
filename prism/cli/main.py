"""PRISM CLI - Modular command-based interface."""
import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path so we can import prism modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from prism.cli.commands.preflight import PreflightCommand
from prism.cli.commands.learn import LearnCommand
from prism.cli.commands.learn_ml import LearnMLCommand
from prism.cli.commands.record import RecordCommand
from prism.cli.commands.generate import GenerateCommand
from prism.cli.commands.transform import TransformCommand
from prism.cli.commands.shadow_record import ShadowRecordCommand
from prism.cli.commands.heal import HealCommand
from prism.cli.commands.ml import MLCommand
from prism.cli.commands.config import ConfigCommand
from prism.cli.commands.workflow import WorkflowCommand

# Set up basic logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
)


class PrismCLI:
    """Main PRISM CLI orchestrator."""

    def __init__(self):
        self.logger = logging.getLogger("prism.cli")
        self.commands = {
            "preflight": PreflightCommand(),
            "learn": LearnCommand(),
            "learn-ml": LearnMLCommand(),
            "record": RecordCommand(),
            "generate": GenerateCommand(),
            "transform": TransformCommand(),
            "shadow-record": ShadowRecordCommand(),
            "heal": HealCommand(),
            "ml": MLCommand(),
            "config": ConfigCommand(),
            "workflow": WorkflowCommand(),
        }

    def build_parser(self) -> argparse.ArgumentParser:
        """Build the argument parser."""
        parser = argparse.ArgumentParser(
            prog="prism",
            description="PRISM — Playwright Record, Intelligent Self-healing & Multi-language ML automation framework"
        )

        parser.add_argument(
            "--version",
            action="version",
            version="%(prog)s 2.0.0"
        )

        subparsers = parser.add_subparsers(
            dest="command",
            required=True,
            help="Available commands"
        )

        # Register all commands
        for name, cmd in self.commands.items():
            sp = subparsers.add_parser(
                name,
                help=cmd.description
            )
            cmd.add_arguments(sp)

        return parser

    def run(self, argv=None) -> int:
        """Run the CLI."""
        parser = self.build_parser()
        args = parser.parse_args(argv)

        # Get the command to execute
        cmd = self.commands.get(args.command)
        if not cmd:
            parser.print_help()
            return 1

        # Execute the command
        try:
            result = cmd.execute(args)

            if result.message:
                print(result.message)

            return result.exit_code

        except Exception as e:
            self.logger.error(f"Command failed: {e}")
            return 1


def main():
    """Entry point for the prism CLI."""
    cli = PrismCLI()
    exit_code = cli.run()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
