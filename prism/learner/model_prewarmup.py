"""Pre-warm ML model with codebase-specific training data."""
import logging
import json
from typing import Dict, List, Any, Tuple, Optional
from pathlib import Path
from dataclasses import dataclass
import numpy as np

logger = logging.getLogger(__name__)

try:
    from catboost import CatBoostClassifier
except ImportError:
    logger.warning("CatBoost not installed, model prewarmup will be limited")
    CatBoostClassifier = None


# TrainingRecord is not used as a class currently, but kept for reference
# Records are created as dictionaries instead


class ModelPrewarmup:
    """Pre-warm CatBoost model with codebase patterns."""

    # Feature names matching FeaturePipeline
    FEATURE_NAMES = [
        "locator_type_id", "is_id", "is_css", "is_xpath",
        "locator_length", "normalized_length",
        "specificity_score", "specificity_level",
        "attribute_count", "unique_selectors",
        "hierarchy_depth", "hierarchy_complexity",
        "contains_text", "text_specificity",
        "contains_position", "position_reliance",
        "has_data_attributes", "has_aria_attributes",
        "success_history", "failure_rate",
        "locator_age_days", "age_normalized",
        "page_stability", "element_visible",
    ]

    @staticmethod
    def generate_training_data(knowledge_base: Any) -> Tuple[np.ndarray, np.ndarray]:
        """Generate training data from knowledge base.

        Args:
            knowledge_base: KnowledgeBase with learned patterns

        Returns:
            Tuple of (X, y) for model training
        """
        training_records = []

        try:
            # Extract conventions to create synthetic training data
            ui_conventions = knowledge_base.ui_conventions
            preferred_locators = ui_conventions.get("preferred_locators", ["xpath"])

            # Create positive samples from preferred locators
            for locator in preferred_locators:
                training_records.append({
                    "locator_type": locator,
                    "success": True,
                    "success_rate": 0.9,
                })

            # Create negative samples from non-preferred locators
            all_locators = ["id", "css", "xpath", "text", "aria-label", "data-testid", "class", "name"]
            for locator in all_locators:
                if locator not in preferred_locators:
                    training_records.append({
                        "locator_type": locator,
                        "success": False,
                        "success_rate": 0.3,
                    })

            # Add framework-specific training data
            framework_info = knowledge_base.framework_info
            if "playwright" in str(framework_info):
                training_records.append({
                    "locator_type": "css",
                    "success": True,
                    "success_rate": 0.95,
                })

            if "selenium" in str(framework_info):
                training_records.append({
                    "locator_type": "xpath",
                    "success": True,
                    "success_rate": 0.90,
                })

            # Convert to feature vectors
            X = ModelPrewarmup._records_to_features(training_records)
            y = np.array([1 if r.get("success", False) else 0 for r in training_records])

            logger.info(f"Generated {len(training_records)} training samples")

        except Exception as e:
            logger.error(f"Error generating training data: {e}")
            X = np.empty((0, len(ModelPrewarmup.FEATURE_NAMES)))
            y = np.empty(0)

        return X, y

    @staticmethod
    def _records_to_features(records: List[Dict[str, Any]]) -> np.ndarray:
        """Convert training records to feature vectors.

        Args:
            records: List of training records

        Returns:
            Feature matrix (n_samples, n_features)
        """
        from prism.core.ml.features import FeatureExtractor

        features_list = []

        for record in records:
            locator_type = record.get("locator_type", "xpath")
            locator_value = record.get("locator_value", f"test_{locator_type}")
            success_rate = record.get("success_rate", 0.5)
            age_days = record.get("age_days", 10)

            # Extract features using existing feature extractor
            try:
                features_obj = FeatureExtractor.extract_features(
                    locator_type=locator_type,
                    locator_value=locator_value,
                    success_history=success_rate,
                    age_days=age_days,
                )

                # Convert to vector
                feature_vector = [features_obj.features.get(name, 0)
                                 for name in ModelPrewarmup.FEATURE_NAMES]
                features_list.append(feature_vector)

            except Exception as e:
                logger.debug(f"Error extracting features: {e}")

        return np.array(features_list) if features_list else np.empty((0, len(ModelPrewarmup.FEATURE_NAMES)))

    @staticmethod
    def train_model(X: np.ndarray, y: np.ndarray) -> Optional[Any]:
        """Train CatBoost model on data.

        Args:
            X: Feature matrix
            y: Target labels

        Returns:
            Trained CatBoostClassifier or None
        """
        if CatBoostClassifier is None:
            logger.warning("CatBoost not available, skipping model training")
            return None

        if len(X) == 0 or len(y) == 0:
            logger.warning("Insufficient training data for model training")
            return None

        try:
            model = CatBoostClassifier(
                iterations=50,
                learning_rate=0.1,
                random_state=42,
                verbose=False,
            )

            model.fit(X, y, verbose=False)

            logger.info("CatBoost model trained successfully")
            return model

        except Exception as e:
            logger.error(f"Error training model: {e}")
            return None

    @staticmethod
    def validate_model(model: Any, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        """Validate trained model.

        Args:
            model: Trained CatBoostClassifier
            X: Feature matrix
            y: Target labels

        Returns:
            Dictionary with validation metrics
        """
        metrics = {}

        if model is None or len(X) == 0:
            logger.warning("Cannot validate without model and data")
            return metrics

        try:
            # Calculate accuracy
            predictions = model.predict(X)
            accuracy = np.mean(predictions == y)
            metrics["accuracy"] = float(accuracy)

            # Calculate probabilities
            probabilities = model.predict_proba(X)
            metrics["avg_confidence"] = float(np.mean(np.max(probabilities, axis=1)))

            # Feature importance
            if hasattr(model, 'get_feature_importance'):
                importances = model.get_feature_importance()
                top_features = sorted(enumerate(importances), key=lambda x: x[1], reverse=True)[:5]
                metrics["top_features"] = {
                    ModelPrewarmup.FEATURE_NAMES[i]: float(importance)
                    for i, importance in top_features
                }

            logger.info(f"Model validation: accuracy={accuracy:.3f}")

        except Exception as e:
            logger.error(f"Error validating model: {e}")

        return metrics

    @staticmethod
    def save_pretrained_model(model: Any, file_path: str) -> bool:
        """Save pretrained model to file.

        Args:
            model: Trained CatBoostClassifier
            file_path: Path to save model

        Returns:
            True if successful, False otherwise
        """
        if model is None:
            logger.warning("Cannot save None model")
            return False

        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)

            # Save model using CatBoost's save_model method
            if hasattr(model, 'save_model'):
                model.save_model(file_path, format="pkl")
            else:
                import pickle
                with open(file_path, 'wb') as f:
                    pickle.dump(model, f)

            logger.info(f"Pretrained model saved to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error saving model: {e}")
            return False

    @staticmethod
    def load_pretrained_model(file_path: str) -> Optional[Any]:
        """Load pretrained model from file.

        Args:
            file_path: Path to saved model

        Returns:
            Loaded CatBoostClassifier or None
        """
        if not Path(file_path).exists():
            logger.warning(f"Model file not found: {file_path}")
            return None

        try:
            if CatBoostClassifier is None:
                logger.warning("CatBoost not available, cannot load model")
                return None

            # Try loading as CatBoost model first
            try:
                model = CatBoostClassifier()
                model.load_model(file_path)
                return model
            except Exception:
                # Fall back to pickle
                import pickle
                with open(file_path, 'rb') as f:
                    model = pickle.load(f)
                return model

        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return None
