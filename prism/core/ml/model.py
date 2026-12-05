"""CatBoost-based locator ranking model."""
import json
import logging
from pathlib import Path
from typing import List, Tuple, Optional
import pickle

from prism.core.ml.features import LocatorFeatures, FeatureExtractor


logger = logging.getLogger(__name__)


class LocatorRanker:
    """CatBoost model for ranking locators by success probability."""

    def __init__(self, model_path: Optional[str] = None):
        """Initialize ranker with optional pre-trained model."""
        self.model = None
        self.feature_names = None
        self.metadata = {}

        if model_path and Path(model_path).exists():
            self.load(model_path)

    def rank_locators(
        self,
        locators: List[Tuple[str, str]],
        top_k: int = 3,
        **feature_kwargs
    ) -> List[Tuple[str, str, float]]:
        """Rank locators by success probability.

        Args:
            locators: List of (locator_type, locator_value) tuples
            top_k: Number of top locators to return
            **feature_kwargs: Additional parameters for feature extraction

        Returns:
            List of (locator_type, locator_value, probability) tuples
        """
        if not self.model:
            logger.warning("No model loaded, returning locators in original order")
            return [(lt, lv, 0.5) for lt, lv in locators]

        # Extract features for all locators
        features_list = FeatureExtractor.extract_batch_features(locators, **feature_kwargs)

        # Convert to prediction format
        X = self._features_to_array(features_list)

        # Get predictions
        try:
            predictions = self.model.predict(X)
            probabilities = self.model.predict_proba(X)[:, 1]
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return [(lt, lv, 0.5) for lt, lv in locators]

        # Combine with original locators
        ranked = [
            (locators[i][0], locators[i][1], float(probabilities[i]))
            for i in range(len(locators))
        ]

        # Sort by probability (descending)
        ranked.sort(key=lambda x: x[2], reverse=True)

        return ranked[:top_k]

    def rank_single_locator(
        self,
        locator_type: str,
        locator_value: str,
        **feature_kwargs
    ) -> float:
        """Get success probability for single locator.

        Returns:
            Probability (0.0-1.0)
        """
        if not self.model:
            return 0.5

        features = FeatureExtractor.extract_features(
            locator_type, locator_value, **feature_kwargs
        )

        X = self._features_to_array([features])

        try:
            probabilities = self.model.predict_proba(X)
            return float(probabilities[0, 1])
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return 0.5

    def _features_to_array(self, features_list: List[LocatorFeatures]) -> list:
        """Convert LocatorFeatures to prediction format."""
        if not self.feature_names:
            # Extract feature names from first sample
            if features_list:
                self.feature_names = sorted(features_list[0].features.keys())

        X = []
        for features in features_list:
            row = [features.features.get(name, 0.0) for name in self.feature_names]
            X.append(row)

        return X

    def train(
        self,
        training_data: List[Tuple[str, str, bool]],
        validation_data: Optional[List[Tuple[str, str, bool]]] = None,
        **feature_kwargs
    ) -> dict:
        """Train CatBoost model.

        Args:
            training_data: List of (locator_type, locator_value, success) tuples
            validation_data: Optional validation set
            **feature_kwargs: Additional parameters for feature extraction

        Returns:
            Training metrics dictionary
        """
        try:
            from catboost import CatBoostClassifier
        except ImportError:
            logger.error("CatBoost not installed. Install with: pip install catboost")
            return {"error": "CatBoost not installed"}

        logger.info(f"Training on {len(training_data)} samples")

        # Extract features
        X_train = []
        y_train = []

        for locator_type, locator_value, success in training_data:
            features = FeatureExtractor.extract_features(
                locator_type, locator_value, **feature_kwargs
            )
            features.target = 1.0 if success else 0.0
            X_train.append(features)
            y_train.append(features.target)

        # Get feature names from first sample
        self.feature_names = sorted(X_train[0].features.keys())

        # Convert to array format
        X_array = self._features_to_array(X_train)

        # Train model
        self.model = CatBoostClassifier(
            iterations=100,
            depth=6,
            learning_rate=0.1,
            verbose=False,
            random_seed=42,
        )

        self.model.fit(X_array, y_train)

        # Evaluate
        metrics = {
            "train_samples": len(training_data),
            "feature_count": len(self.feature_names),
            "features": self.feature_names,
        }

        if validation_data:
            X_val = []
            y_val = []
            for locator_type, locator_value, success in validation_data:
                features = FeatureExtractor.extract_features(
                    locator_type, locator_value, **feature_kwargs
                )
                X_val.append(features)
                y_val.append(1.0 if success else 0.0)

            X_val_array = self._features_to_array(X_val)
            val_score = self.model.score(X_val_array, y_val)
            metrics["validation_score"] = float(val_score)

        logger.info(f"Training complete. Metrics: {metrics}")
        return metrics

    def save(self, model_path: str) -> None:
        """Save trained model."""
        if not self.model:
            logger.warning("No model to save")
            return

        path = Path(model_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # Save model using pickle (CatBoost also supports native format)
        with open(path, 'wb') as f:
            pickle.dump(self.model, f)

        # Save metadata
        metadata_path = path.with_suffix('.json')
        self.metadata = {
            "feature_names": self.feature_names,
            "feature_count": len(self.feature_names),
            "model_type": "CatBoostClassifier",
        }

        with open(metadata_path, 'w') as f:
            json.dump(self.metadata, f, indent=2)

        logger.info(f"Model saved to {path}")

    def load(self, model_path: str) -> None:
        """Load pre-trained model."""
        path = Path(model_path)

        if not path.exists():
            logger.error(f"Model file not found: {path}")
            return

        with open(path, 'rb') as f:
            self.model = pickle.load(f)

        # Load metadata
        metadata_path = path.with_suffix('.json')
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
                self.feature_names = self.metadata.get('feature_names')

        logger.info(f"Model loaded from {path}")
