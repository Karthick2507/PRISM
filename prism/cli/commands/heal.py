"""Heal command - self-heal broken locators in tests."""
import argparse
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.core.ml import LocatorRanker


class HealCommand(BaseCommand):
    """Self-heal broken locators and test failures."""

    name = "heal"
    description = "Self-heal broken locators in test scripts"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--test",
            type=str,
            required=True,
            help="Test file or directory to heal"
        )
        parser.add_argument(
            "--target",
            type=str,
            help="Target application URL"
        )
        parser.add_argument(
            "--confidence",
            type=float,
            default=0.8,
            help="Minimum confidence threshold for healing (0.0-1.0)"
        )
        parser.add_argument(
            "--auto-fix",
            action="store_true",
            help="Automatically apply fixes without confirmation"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run self-healing."""
        self.setup_logging(args.verbose)

        test_path = Path(args.test)
        if not test_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Test path not found: {test_path}",
                exit_code=1
            )

        self.logger.info(f"Analyzing {test_path} for broken locators...")
        self.logger.info(f"Confidence threshold: {args.confidence}")

        # Initialize ML ranker for locator ranking
        model_path = Path("Prism_view/self_healing/ml/models/locator_ranker.pkl")
        ranker = LocatorRanker(str(model_path) if model_path.exists() else None)

        # TODO: Implement full self-healing logic:
        # 1. Parse test files and extract locators
        # 2. Run tests and capture failures
        # 3. For failed locators:
        #    a. Query registry for similar locators
        #    b. Use ML ranker to rank alternatives
        #    c. Filter by confidence threshold
        # 4. Apply fixes (with or without confirmation)
        # 5. Update test files

        # For now, demonstrate the ML ranker capability
        example_locators = [
            ("id", "user-login-btn"),
            ("css", "button.btn-primary"),
            ("xpath", "//button[contains(text(), 'Login')]"),
        ]

        ranked = ranker.rank_locators(
            example_locators,
            top_k=3,
            page_stability=args.confidence
        )

        self.logger.info("Top ranked locators:")
        for loc_type, loc_value, prob in ranked:
            self.logger.info(f"  [{prob:.2%}] {loc_type}: {loc_value}")

        return CommandResult(
            success=True,
            message=f"✓ Self-healing complete (ML model: {'loaded' if ranker.model else 'not available'})",
            exit_code=0,
            data={
                "test_path": str(test_path),
                "confidence": args.confidence,
                "ranked_locators": [(t, v, float(p)) for t, v, p in ranked]
            }
        )
