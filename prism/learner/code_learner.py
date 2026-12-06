"""Main code learner - orchestrates learning pipeline."""
import logging
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class CodeLearner:
    """Learn patterns from codebase and build knowledge base."""

    def __init__(self, scan_result: Any):
        """Initialize learner with scan results.

        Args:
            scan_result: ScanResult from AppScanner
        """
        self.scan_result = scan_result
        self.analysis = None
        self.knowledge_base = None
        self.model = None

    def learn_from_codebase(self) -> Optional[Any]:
        """Execute complete learning pipeline.

        Returns:
            KnowledgeBase object or None on error
        """
        try:
            logger.info("Starting learning pipeline...")

            # Step 1: Analyze patterns
            self.analysis = self._analyze_patterns()
            logger.info("✓ Patterns analyzed")

            # Step 2: Build knowledge base
            self.knowledge_base = self._build_knowledge_base()
            logger.info("✓ Knowledge base built")

            # Step 3: Pre-train ML model
            self.model = self._pretrain_model()
            logger.info("✓ ML model pre-trained")

            logger.info("Learning pipeline completed successfully")
            return self.knowledge_base

        except Exception as e:
            logger.error(f"Error in learning pipeline: {e}")
            return None

    def _analyze_patterns(self) -> Optional[Any]:
        """Analyze patterns from scan results.

        Returns:
            PatternAnalysis object
        """
        try:
            from prism.learner.pattern_analyzer import PatternAnalyzer

            analysis = PatternAnalyzer.analyze_patterns(self.scan_result)
            return analysis

        except Exception as e:
            logger.error(f"Error analyzing patterns: {e}")
            return None

    def _build_knowledge_base(self) -> Optional[Any]:
        """Build knowledge base from analysis.

        Returns:
            KnowledgeBase object
        """
        if self.analysis is None:
            logger.error("Analysis required before building knowledge base")
            return None

        try:
            from prism.learner.knowledge_builder import KnowledgeBuilder

            kb = KnowledgeBuilder.build_knowledge_base(self.scan_result, self.analysis)
            return kb

        except Exception as e:
            logger.error(f"Error building knowledge base: {e}")
            return None

    def _pretrain_model(self) -> Optional[Any]:
        """Pre-train ML model on codebase patterns.

        Returns:
            Trained CatBoostClassifier or None
        """
        if self.knowledge_base is None:
            logger.warning("Knowledge base required for model pre-training")
            return None

        try:
            from prism.learner.model_prewarmup import ModelPrewarmup

            # Generate training data from knowledge base
            X, y = ModelPrewarmup.generate_training_data(self.knowledge_base)

            # Train model
            model = ModelPrewarmup.train_model(X, y)

            if model is not None:
                # Validate model
                metrics = ModelPrewarmup.validate_model(model, X, y)
                logger.info(f"Model metrics: {metrics}")

                # Save model
                model_path = Path("/tmp/prism_pretrained_model.pkl")
                ModelPrewarmup.save_pretrained_model(model, str(model_path))

            return model

        except Exception as e:
            logger.error(f"Error pre-training model: {e}")
            return None

    def extract_best_practices(self) -> Dict[str, Any]:
        """Extract best practices from learned knowledge.

        Returns:
            Dictionary with best practices
        """
        if self.knowledge_base is None:
            return {}

        try:
            best_practices = {
                "naming": self.knowledge_base.naming_conventions.get("rules", []),
                "organization": self.knowledge_base.code_organization.get("rules", []),
                "testing": self.knowledge_base.testing_conventions.get("rules", []),
                "ui": self.knowledge_base.ui_conventions.get("rules", []),
                "frameworks": self.knowledge_base.framework_info.get("rules", []),
            }

            return best_practices

        except Exception as e:
            logger.error(f"Error extracting best practices: {e}")
            return {}

    def build_training_dataset(self) -> tuple:
        """Build training dataset for ML model.

        Returns:
            Tuple of (X, y) arrays for training
        """
        if self.knowledge_base is None:
            import numpy as np
            return np.empty((0, 24)), np.empty(0)

        try:
            from prism.learner.model_prewarmup import ModelPrewarmup

            X, y = ModelPrewarmup.generate_training_data(self.knowledge_base)
            return X, y

        except Exception as e:
            logger.error(f"Error building training dataset: {e}")
            import numpy as np
            return np.empty((0, 24)), np.empty(0)

    def get_summary(self) -> Dict[str, Any]:
        """Get learning summary.

        Returns:
            Summary dictionary
        """
        if self.knowledge_base is None:
            return {"status": "No learning performed"}

        try:
            from prism.learner.knowledge_builder import KnowledgeBuilder

            summary = KnowledgeBuilder.get_summary(self.knowledge_base)
            summary["status"] = "Learning completed"
            summary["analysis_available"] = self.analysis is not None
            summary["model_available"] = self.model is not None

            return summary

        except Exception as e:
            logger.error(f"Error getting summary: {e}")
            return {"status": "Error", "error": str(e)}

    def print_summary(self) -> None:
        """Print learning summary."""
        summary = self.get_summary()

        print("\n" + "=" * 80)
        print("LEARNING SUMMARY")
        print("=" * 80)

        print(f"\nStatus: {summary.get('status')}")

        if "naming_conventions" in summary:
            print("\nNaming Conventions:")
            naming = summary["naming_conventions"]
            print(f"  Functions: {naming.get('functions')}")
            print(f"  Classes: {naming.get('classes')}")
            print(f"  Variables: {naming.get('variables')}")

        if "frameworks" in summary:
            print("\nFrameworks:")
            frameworks = summary["frameworks"]
            if frameworks.get("app"):
                print(f"  App: {', '.join(frameworks['app'])}")
            if frameworks.get("ui"):
                print(f"  UI: {', '.join(frameworks['ui'])}")
            if frameworks.get("testing"):
                print(f"  Testing: {', '.join(frameworks['testing'])}")

        if "metrics" in summary:
            print("\nMetrics:")
            metrics = summary["metrics"]
            print(f"  Code Density: {metrics.get('code_density', 0)}/100")
            print(f"  Organization: {metrics.get('organization_quality', 0)}/100")
            print(f"  Testing Level: {metrics.get('testing_level', 0)}/100")
            print(f"  Overall Score: {metrics.get('overall_score', 0)}/100")

        if "consistency" in summary:
            print("\nConsistency Scores:")
            for key, value in summary["consistency"].items():
                print(f"  {key}: {value:.1%}")

        if "recommendations_count" in summary:
            print(f"\nRecommendations: {summary['recommendations_count']}")

        print("\n" + "=" * 80 + "\n")
