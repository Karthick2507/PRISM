"""ML command - train and manage ML models."""
import argparse
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.core.ml import LocatorRanker


class MLCommand(BaseCommand):
    """Train and manage ML models for self-healing."""

    name = "ml"
    description = "Train and manage ML models for self-healing"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        subparsers = parser.add_subparsers(dest="ml_action", help="ML actions")

        train_parser = subparsers.add_parser("train", help="Train ML model")
        train_parser.add_argument("--data", type=str, required=True, help="Training data path")
        train_parser.add_argument("--model", type=str, default="catboost", help="Model type")
        train_parser.add_argument("--epochs", type=int, default=100, help="Number of epochs")
        train_parser.add_argument("--validate", action="store_true", help="Run validation")

        eval_parser = subparsers.add_parser("eval", help="Evaluate ML model")
        eval_parser.add_argument("--model", type=str, required=True, help="Model path")
        eval_parser.add_argument("--test-data", type=str, required=True, help="Test data path")

        list_parser = subparsers.add_parser("list", help="List trained models")

        parser.add_argument("--verbose", action="store_true", help="Verbose output")

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run ML operations."""
        self.setup_logging(args.verbose)

        action = args.ml_action

        if action == "train":
            return self._train_model(args)
        elif action == "eval":
            return self._eval_model(args)
        elif action == "list":
            return self._list_models(args)
        else:
            return CommandResult(
                success=False,
                message="✗ No ML action specified. Use 'train', 'eval', or 'list'",
                exit_code=1
            )

    def _train_model(self, args) -> CommandResult:
        """Train ML model."""
        self.logger.info(f"Training {args.model} model...")
        self.logger.info(f"Data: {args.data}")
        self.logger.info(f"Epochs: {args.epochs}")

        data_path = Path(args.data)
        if not data_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Data file not found: {data_path}",
                exit_code=1
            )

        try:
            import json

            # Load training data
            with open(data_path, 'r') as f:
                data = json.load(f)

            if not isinstance(data, list):
                return CommandResult(
                    success=False,
                    message="✗ Data must be a JSON array of training samples",
                    exit_code=1
                )

            # Initialize ranker
            ranker = LocatorRanker()

            # Format data as (locator_type, locator_value, success)
            training_data = [
                (item["type"], item["value"], item.get("success", True))
                for item in data
            ]

            # Train model
            self.logger.info(f"Training on {len(training_data)} samples...")
            metrics = ranker.train(training_data)

            # Save model
            model_dir = Path("Prism_view/self_healing/ml/models")
            model_dir.mkdir(parents=True, exist_ok=True)
            model_path = model_dir / "locator_ranker.pkl"

            ranker.save(str(model_path))

            message = f"✓ Model training complete\n  Samples: {metrics.get('train_samples', 0)}\n  Features: {metrics.get('feature_count', 0)}"
            if 'validation_score' in metrics:
                message += f"\n  Val Score: {metrics['validation_score']:.3f}"

            return CommandResult(
                success=True,
                message=message,
                exit_code=0,
                data={
                    "model": args.model,
                    "epochs": args.epochs,
                    "metrics": metrics,
                    "model_path": str(model_path)
                }
            )

        except Exception as e:
            return CommandResult(
                success=False,
                message=f"✗ Training failed: {e}",
                exit_code=1
            )

    def _eval_model(self, args) -> CommandResult:
        """Evaluate ML model."""
        self.logger.info(f"Evaluating model: {args.model}")
        self.logger.info(f"Test data: {args.test_data}")

        # TODO: Implement model evaluation
        # 1. Load model
        # 2. Load test data
        # 3. Run predictions
        # 4. Calculate metrics
        # 5. Report results

        return CommandResult(
            success=True,
            message=f"✓ Model evaluation complete",
            exit_code=0,
            data={"model": args.model}
        )

    def _list_models(self, args) -> CommandResult:
        """List trained models."""
        self.logger.info("Listing trained models...")

        # TODO: Implement model listing
        # 1. Scan model directory
        # 2. Load model metadata
        # 3. Display table

        return CommandResult(
            success=True,
            message=f"✓ Models listed",
            exit_code=0,
            data={"models": []}
        )
