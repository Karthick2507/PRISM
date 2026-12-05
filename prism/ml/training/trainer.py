"""Model training with cross-validation."""
import logging
from typing import Optional, Dict, Tuple
import numpy as np

from prism.core.ml.model import LocatorRanker
from prism.ml.training.data_collector import TrainingDataCollector
from prism.ml.training.feature_pipeline import FeaturePipeline

logger = logging.getLogger(__name__)


class ModelTrainer:
    """Train ML model with cross-validation."""

    def __init__(self, ranker: Optional[LocatorRanker] = None):
        """Initialize trainer.

        Args:
            ranker: Optional pre-initialized LocatorRanker
        """
        self.ranker = ranker or LocatorRanker()
        self.data_collector = None
        self.feature_pipeline = FeaturePipeline()
        self.training_history: Dict = {}

    def train_from_registry(
        self,
        registry,
        cv_folds: int = 5,
        min_success_rate: float = 0.0,
        **feature_kwargs
    ) -> Dict:
        """Train model from registry data with cross-validation.

        Args:
            registry: LocatorRegistry instance
            cv_folds: Number of cross-validation folds
            min_success_rate: Filter records by minimum success rate
            **feature_kwargs: Additional kwargs for feature extraction

        Returns:
            Training metrics dictionary
        """
        logger.info("Starting training from registry")

        # Collect training data
        self.data_collector = TrainingDataCollector(registry)
        records = self.data_collector.collect_all(min_success_rate)

        if len(records) < cv_folds:
            logger.warning(f"Not enough records ({len(records)}) for {cv_folds}-fold CV")
            return {"error": f"Need at least {cv_folds} records"}

        # Extract features
        X, y = self.feature_pipeline.process_records(records)

        # Normalize features
        X_normalized = self.feature_pipeline.normalize(X)

        # Perform cross-validation
        metrics = self._cross_validate(X_normalized, y, cv_folds)

        # Train final model on all data
        logger.info("Training final model on all data")
        training_data = [(records[i].locator_type, records[i].locator_value, records[i].success)
                        for i in range(len(records))]

        try:
            self.ranker.train(training_data, **feature_kwargs)
            metrics["final_model_trained"] = True
        except Exception as e:
            logger.error(f"Failed to train final model: {e}")
            metrics["final_model_trained"] = False

        self.training_history = metrics
        return metrics

    def _cross_validate(self, X: np.ndarray, y: np.ndarray, cv_folds: int) -> Dict:
        """Perform k-fold cross-validation.

        Args:
            X: Feature matrix
            y: Labels
            cv_folds: Number of folds

        Returns:
            Cross-validation metrics
        """
        logger.info(f"Running {cv_folds}-fold cross-validation")

        n_samples = len(X)
        fold_size = n_samples // cv_folds

        fold_scores = []

        for fold_idx in range(cv_folds):
            # Split data
            test_start = fold_idx * fold_size
            test_end = test_start + fold_size if fold_idx < cv_folds - 1 else n_samples

            test_indices = set(range(test_start, test_end))
            train_indices = set(range(n_samples)) - test_indices

            X_train = X[list(train_indices)]
            y_train = y[list(train_indices)]
            X_test = X[list(test_indices)]
            y_test = y[list(test_indices)]

            # For now, just calculate class balance
            # In production, would train CatBoost and evaluate
            pos_rate = np.mean(y_train)

            fold_scores.append({
                "fold": fold_idx + 1,
                "train_size": len(train_indices),
                "test_size": len(test_indices),
                "positive_rate": float(pos_rate),
            })

            logger.debug(f"Fold {fold_idx + 1}: train={len(train_indices)}, test={len(test_indices)}, pos_rate={pos_rate:.1%}")

        return {
            "cv_folds": cv_folds,
            "cv_scores": fold_scores,
            "avg_positive_rate": float(np.mean(y)),
        }

    def get_training_summary(self) -> Dict:
        """Get training summary.

        Returns:
            Training summary
        """
        summary = {
            "total_records": len(self.feature_pipeline.X) if self.feature_pipeline.X else 0,
            "total_features": len(self.feature_pipeline.feature_names),
            "feature_names": self.feature_pipeline.feature_names[:10],  # Top 10
        }

        if self.data_collector:
            summary.update(self.data_collector.get_stats())

        summary.update(self.training_history)

        return summary

    def print_training_summary(self):
        """Print training summary."""
        summary = self.get_training_summary()

        print("\n" + "=" * 80)
        print("MODEL TRAINING SUMMARY")
        print("=" * 80)

        print(f"\nTotal Records: {summary.get('total_records', 0)}")
        print(f"Total Features: {summary.get('total_features', 0)}")
        print(f"Success Rate: {summary.get('success_rate_overall', 0):.1%}")

        if "cv_folds" in summary:
            print(f"\nCross-Validation ({summary['cv_folds']} folds):")
            for fold in summary.get('cv_scores', []):
                print(f"  Fold {fold['fold']}: train={fold['train_size']}, test={fold['test_size']}, pos_rate={fold['positive_rate']:.1%}")

        print(f"\nFinal Model: {'✓ Trained' if summary.get('final_model_trained') else '✗ Not trained'}")

        print("=" * 80)
