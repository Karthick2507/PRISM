"""Preflight command - validate PRISM installation."""
import argparse
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult


class PreflightCommand(BaseCommand):
    """Validate PRISM installation and configuration."""

    name = "preflight"
    description = "Validate PRISM installation and configuration"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--verbose", action="store_true", help="Verbose output")
        parser.add_argument("--check-ml", action="store_true", help="Check ML models")
        parser.add_argument("--check-registry", action="store_true", help="Check registry")

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run preflight checks."""
        self.setup_logging(args.verbose)

        checks = {
            "playwright": self._check_playwright(),
            "pytest": self._check_pytest(),
            "config": self._check_config(),
        }

        if args.check_ml:
            checks["ml_models"] = self._check_ml_models()

        if args.check_registry:
            checks["registry"] = self._check_registry()

        # Print results
        print("\n" + "="*60)
        print("PRISM Preflight Check")
        print("="*60)

        for check_name, result in checks.items():
            status = "✓" if result else "✗"
            print(f"{status} {check_name.replace('_', ' ').title()}")

        all_passed = all(checks.values())
        print("="*60)

        if all_passed:
            return CommandResult(
                success=True,
                message="✓ Preflight OK — PRISM is ready",
                exit_code=0
            )
        else:
            return CommandResult(
                success=False,
                message="✗ Preflight failed — see above for issues",
                exit_code=1
            )

    def _check_playwright(self) -> bool:
        """Check if Playwright is installed."""
        try:
            import playwright
            return True
        except ImportError:
            self.logger.error("Playwright not found. Run: pip install -r requirements.txt")
            return False

    def _check_pytest(self) -> bool:
        """Check if pytest is installed."""
        try:
            import pytest
            return True
        except ImportError:
            self.logger.error("pytest not found. Run: pip install -r requirements.txt")
            return False

    def _check_config(self) -> bool:
        """Check if config file exists."""
        config_paths = [
            Path("Prism_view/shadow_coding/prism_config.json"),
            Path("config.json"),
        ]
        for path in config_paths:
            if path.exists():
                return True

        self.logger.warning("No config found. Run: prism config init")
        return False

    def _check_ml_models(self) -> bool:
        """Check if ML models exist."""
        model_path = Path("Prism_view/self_healing/ml/models")
        if not model_path.exists():
            self.logger.error(f"ML models directory not found: {model_path}")
            return False

        pkl_files = list(model_path.glob("*.pkl"))
        if not pkl_files:
            self.logger.warning("No trained ML models found. Run: prism ml train")
            return False

        return True

    def _check_registry(self) -> bool:
        """Check if registry exists."""
        registry_path = Path("Data/locators/locator_registry.db")
        if registry_path.exists():
            return True

        self.logger.info("Registry will be created on first use")
        return True
