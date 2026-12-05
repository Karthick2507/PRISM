"""Feature extraction pipeline for batch processing."""
import logging
from typing import List, Tuple
import numpy as np

from prism.core.ml.features import FeatureExtractor, LocatorFeatures
from prism.ml.training.data_collector import TrainingRecord

logger = logging.getLogger(__name__)


class FeaturePipeline:
    """Extract features in batch from training records."""

    def __init__(self):
        """Initialize feature pipeline."""
        self.feature_extractor = FeatureExtractor()
        self.feature_names: List[str] = []
        self.X: List[List[float]] = []  # Feature matrix
        self.y: List[float] = []  # Labels

    def process_records(self, records: List[TrainingRecord]) -> Tuple[np.ndarray, np.ndarray]:
        """Process training records into feature matrix and labels.

        Args:
            records: List of training records

        Returns:
            Tuple of (X: feature matrix, y: labels)
        """
        self.X = []
        self.y = []

        logger.info(f"Processing {len(records)} records through feature pipeline")

        for record in records:
            # Extract features
            features = self.feature_extractor.extract_features(
                locator_type=record.locator_type,
                locator_value=record.locator_value,
                success_history=record.success_rate,
                age_days=record.age_days,
            )

            # Get feature vector
            if not self.feature_names:
                # First record - initialize feature names
                self.feature_names = sorted(features.features.keys())

            # Build feature vector
            feature_vector = [features.features.get(name, 0.0) for name in self.feature_names]

            self.X.append(feature_vector)
            self.y.append(1.0 if record.success else 0.0)

        # Convert to numpy arrays
        X_array = np.array(self.X)
        y_array = np.array(self.y)

        logger.info(f"Feature pipeline output: X shape {X_array.shape}, y shape {y_array.shape}")

        return X_array, y_array

    def get_feature_names(self) -> List[str]:
        """Get feature names.

        Returns:
            List of feature names
        """
        return self.feature_names

    def get_feature_importance(self) -> dict:
        """Get feature importance (variance-based).

        Returns:
            Dictionary mapping feature name to importance score
        """
        if not self.X or not self.feature_names:
            return {}

        X_array = np.array(self.X)

        # Calculate variance for each feature
        variances = np.var(X_array, axis=0)

        # Normalize to 0-1
        max_var = np.max(variances) if np.max(variances) > 0 else 1.0
        normalized = variances / max_var

        # Map to feature names
        importance = {
            name: float(normalized[i])
            for i, name in enumerate(self.feature_names)
        }

        return importance

    def print_feature_stats(self):
        """Print feature statistics."""
        if not self.X or not self.feature_names:
            print("No features extracted yet")
            return

        X_array = np.array(self.X)

        print("\n" + "=" * 80)
        print("FEATURE PIPELINE STATISTICS")
        print("=" * 80)

        print(f"\nTotal Features: {len(self.feature_names)}")
        print(f"Total Records: {len(self.X)}")

        print("\nFeature Statistics (top 10):")
        print(f"{'Feature':<30} {'Min':>10} {'Max':>10} {'Mean':>10} {'Std':>10}")
        print("-" * 60)

        for i, name in enumerate(self.feature_names[:10]):
            col = X_array[:, i]
            print(f"{name:<30} {np.min(col):>10.3f} {np.max(col):>10.3f} {np.mean(col):>10.3f} {np.std(col):>10.3f}")

        print("\nClass Distribution:")
        y_array = np.array(self.y)
        print(f"  Positive (success): {np.sum(y_array > 0.5)} ({np.mean(y_array > 0.5):.1%})")
        print(f"  Negative (failure): {np.sum(y_array <= 0.5)} ({np.mean(y_array <= 0.5):.1%})")

        print("=" * 80)

    def normalize(self, X: np.ndarray) -> np.ndarray:
        """Normalize features using z-score normalization.

        Args:
            X: Feature matrix

        Returns:
            Normalized feature matrix
        """
        X_mean = np.mean(X, axis=0)
        X_std = np.std(X, axis=0)

        # Avoid division by zero
        X_std[X_std == 0] = 1.0

        return (X - X_mean) / X_std
