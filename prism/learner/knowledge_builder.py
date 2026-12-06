"""Build knowledge base from learned patterns."""
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class KnowledgeBase:
    """Complete knowledge base of codebase patterns."""
    naming_conventions: Dict[str, Any] = field(default_factory=dict)
    code_organization: Dict[str, Any] = field(default_factory=dict)
    testing_conventions: Dict[str, Any] = field(default_factory=dict)
    ui_conventions: Dict[str, Any] = field(default_factory=dict)
    framework_info: Dict[str, Any] = field(default_factory=dict)
    patterns_found: List[Dict[str, Any]] = field(default_factory=list)
    code_metrics: Dict[str, Any] = field(default_factory=dict)
    idioms: Dict[str, List[str]] = field(default_factory=dict)
    consistency_scores: Dict[str, float] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


class ConventionExtractor:
    """Extract conventions from pattern analysis."""

    @staticmethod
    def extract_naming_conventions(analysis: Any) -> Dict[str, Any]:
        """Extract naming conventions.

        Args:
            analysis: PatternAnalysis from analyzer

        Returns:
            Dictionary with naming conventions
        """
        common = analysis.common_patterns.get("naming_conventions", {})

        return {
            "functions": common.get("functions", "snake_case"),
            "classes": common.get("classes", "PascalCase"),
            "variables": common.get("variables", "snake_case"),
            "consistency": common.get("consistency", {}),
            "rules": [
                f"Use {common.get('functions', 'snake_case')} for function names",
                f"Use {common.get('classes', 'PascalCase')} for class names",
                f"Use {common.get('variables', 'snake_case')} for variable names",
            ]
        }

    @staticmethod
    def extract_code_organization(analysis: Any) -> Dict[str, Any]:
        """Extract code organization conventions.

        Args:
            analysis: PatternAnalysis from analyzer

        Returns:
            Dictionary with organization conventions
        """
        common = analysis.common_patterns.get("code_organization", {})

        return {
            "primary_language": common.get("primary_language", "python"),
            "file_count": common.get("file_count", 0),
            "avg_functions_per_file": common.get("avg_functions_per_file", 5),
            "avg_classes_per_file": common.get("avg_classes_per_file", 1),
            "rules": [
                f"Average {common.get('avg_functions_per_file', 5)} functions per file",
                f"Average {common.get('avg_classes_per_file', 1)} classes per file",
                "Keep files focused on single responsibility",
                "Group related classes and functions together",
            ]
        }

    @staticmethod
    def extract_testing_conventions(analysis: Any) -> Dict[str, Any]:
        """Extract testing conventions.

        Args:
            analysis: PatternAnalysis from analyzer

        Returns:
            Dictionary with testing conventions
        """
        common = analysis.common_patterns.get("testing_approach", {})

        return {
            "framework": common.get("framework", "pytest"),
            "test_naming": common.get("test_naming", "test_xxx"),
            "setup_patterns": common.get("setup_patterns", []),
            "assertions": common.get("assertions", []),
            "rules": [
                f"Use {common.get('framework', 'pytest')} framework",
                f"Use {common.get('test_naming', 'test_xxx')} naming for test functions",
                "Include setup and teardown methods where needed",
                "Use clear, descriptive assertion messages",
            ]
        }

    @staticmethod
    def extract_ui_conventions(analysis: Any) -> Dict[str, Any]:
        """Extract UI/locator conventions.

        Args:
            analysis: PatternAnalysis from analyzer

        Returns:
            Dictionary with UI conventions
        """
        common = analysis.common_patterns.get("ui_patterns", {})

        return {
            "primary_locator": common.get("primary_locator", "xpath"),
            "preferred_locators": common.get("preferred_locators", []),
            "pattern_count": common.get("pattern_count", 0),
            "rules": [
                f"Prefer {common.get('primary_locator', 'xpath')} locators",
                "Avoid brittle XPath expressions with indices",
                "Use CSS selectors when possible (more stable)",
                "Prefer ID selectors for elements that have them",
                "Use data-testid attributes for explicit locators",
            ]
        }

    @staticmethod
    def extract_framework_conventions(analysis: Any) -> Dict[str, Any]:
        """Extract framework conventions.

        Args:
            analysis: PatternAnalysis from analyzer

        Returns:
            Dictionary with framework conventions
        """
        common = analysis.common_patterns.get("architecture", {})

        return {
            "app_frameworks": common.get("app_frameworks", []),
            "ui_frameworks": common.get("ui_frameworks", []),
            "testing_frameworks": common.get("testing_frameworks", []),
            "rules": [
                f"Use {', '.join(common.get('app_frameworks', ['framework']))} framework conventions",
                f"Follow {', '.join(common.get('ui_frameworks', ['UI framework']))} patterns",
                f"Test with {', '.join(common.get('testing_frameworks', ['testing framework']))}",
            ]
        }


class KnowledgeBuilder:
    """Build and store knowledge base."""

    @staticmethod
    def build_knowledge_base(scan_result: Any, analysis: Any) -> KnowledgeBase:
        """Build complete knowledge base from scan and analysis.

        Args:
            scan_result: ScanResult from scanner
            analysis: PatternAnalysis from analyzer

        Returns:
            KnowledgeBase object
        """
        kb = KnowledgeBase()

        try:
            # Extract all conventions
            kb.naming_conventions = ConventionExtractor.extract_naming_conventions(analysis)
            kb.code_organization = ConventionExtractor.extract_code_organization(analysis)
            kb.testing_conventions = ConventionExtractor.extract_testing_conventions(analysis)
            kb.ui_conventions = ConventionExtractor.extract_ui_conventions(analysis)
            kb.framework_info = ConventionExtractor.extract_framework_conventions(analysis)

            # Store patterns
            kb.patterns_found = [analysis.common_patterns]

            # Store metrics
            kb.code_metrics = analysis.code_metrics

            # Store idioms
            kb.idioms = analysis.language_idioms

            # Store consistency scores
            kb.consistency_scores = analysis.consistency_scores

            # Store recommendations
            kb.recommendations = analysis.recommendations

            logger.info("Knowledge base built successfully")

        except Exception as e:
            logger.error(f"Error building knowledge base: {e}")

        return kb

    @staticmethod
    def store_in_registry(kb: KnowledgeBase, registry: Any) -> None:
        """Store knowledge base in registry.

        Args:
            kb: KnowledgeBase to store
            registry: LocatorRegistry instance
        """
        try:
            # Store each component with appropriate key
            registry.save_locator(
                page_name="knowledge_base",
                locator_type="naming_conventions",
                locator_value=json.dumps(kb.naming_conventions),
                success_rate=kb.consistency_scores.get("naming_consistency", 0.8)
            )

            registry.save_locator(
                page_name="knowledge_base",
                locator_type="code_organization",
                locator_value=json.dumps(kb.code_organization),
                success_rate=kb.consistency_scores.get("organization_consistency", 0.8)
            )

            registry.save_locator(
                page_name="knowledge_base",
                locator_type="testing_conventions",
                locator_value=json.dumps(kb.testing_conventions),
                success_rate=kb.consistency_scores.get("testing_consistency", 0.8)
            )

            registry.save_locator(
                page_name="knowledge_base",
                locator_type="ui_conventions",
                locator_value=json.dumps(kb.ui_conventions),
                success_rate=kb.consistency_scores.get("overall_consistency", 0.8)
            )

            registry.save_locator(
                page_name="knowledge_base",
                locator_type="framework_info",
                locator_value=json.dumps(kb.framework_info),
                success_rate=kb.consistency_scores.get("framework_consistency", 0.8)
            )

            logger.info("Knowledge base stored in registry")

        except Exception as e:
            logger.error(f"Error storing knowledge base: {e}")

    @staticmethod
    def export_as_json(kb: KnowledgeBase, file_path: Optional[str] = None) -> Dict[str, Any]:
        """Export knowledge base as JSON.

        Args:
            kb: KnowledgeBase to export
            file_path: Optional path to save JSON file

        Returns:
            Dictionary representation of knowledge base
        """
        kb_dict = asdict(kb)

        if file_path:
            try:
                path = Path(file_path)
                path.parent.mkdir(parents=True, exist_ok=True)

                with open(path, 'w') as f:
                    json.dump(kb_dict, f, indent=2)

                logger.info(f"Knowledge base exported to {file_path}")

            except Exception as e:
                logger.error(f"Error exporting knowledge base: {e}")

        return kb_dict

    @staticmethod
    def get_summary(kb: KnowledgeBase) -> Dict[str, Any]:
        """Get summary of knowledge base.

        Args:
            kb: KnowledgeBase to summarize

        Returns:
            Summary dictionary
        """
        return {
            "naming_conventions": {
                "functions": kb.naming_conventions.get("functions", "unknown"),
                "classes": kb.naming_conventions.get("classes", "unknown"),
                "variables": kb.naming_conventions.get("variables", "unknown"),
            },
            "frameworks": {
                "app": kb.framework_info.get("app_frameworks", []),
                "ui": kb.framework_info.get("ui_frameworks", []),
                "testing": kb.framework_info.get("testing_frameworks", []),
            },
            "metrics": {
                "code_density": kb.code_metrics.get("density_score", 0),
                "organization_quality": kb.code_metrics.get("organization_score", 0),
                "testing_level": kb.code_metrics.get("testing_score", 0),
                "overall_score": kb.code_metrics.get("overall_score", 0),
            },
            "consistency": kb.consistency_scores,
            "recommendations_count": len(kb.recommendations),
            "language_idioms": kb.idioms,
        }
