"""Analyze patterns from scanner results."""
import logging
from typing import Dict, List, Any, Set, Tuple
from collections import Counter
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class PatternAnalysis:
    """Analysis results for patterns found."""
    common_patterns: Dict[str, Any] = field(default_factory=dict)
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    language_idioms: Dict[str, List[str]] = field(default_factory=dict)
    code_metrics: Dict[str, Any] = field(default_factory=dict)
    consistency_scores: Dict[str, float] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


class PatternAnalyzer:
    """Analyze patterns extracted by scanner."""

    @staticmethod
    def analyze_patterns(scan_result: Any) -> PatternAnalysis:
        """Analyze patterns from scan result.

        Args:
            scan_result: ScanResult from AppScanner

        Returns:
            PatternAnalysis with findings
        """
        analysis = PatternAnalysis()

        try:
            # Extract common patterns
            analysis.common_patterns = PatternAnalyzer._extract_common_patterns(scan_result)

            # Identify anomalies
            analysis.anomalies = PatternAnalyzer._identify_anomalies(scan_result)

            # Extract language idioms
            analysis.language_idioms = PatternAnalyzer._extract_idioms(scan_result)

            # Calculate code metrics
            analysis.code_metrics = PatternAnalyzer._calculate_metrics(scan_result)

            # Score consistency
            analysis.consistency_scores = PatternAnalyzer._score_consistency(scan_result, analysis)

            # Generate recommendations
            analysis.recommendations = PatternAnalyzer._generate_recommendations(analysis)

        except Exception as e:
            logger.error(f"Error analyzing patterns: {e}")

        return analysis

    @staticmethod
    def _extract_common_patterns(scan_result: Any) -> Dict[str, Any]:
        """Extract the most common patterns.

        Args:
            scan_result: ScanResult from scanner

        Returns:
            Dictionary with common patterns
        """
        patterns = {
            "naming_conventions": {},
            "code_organization": {},
            "testing_approach": {},
            "ui_patterns": {},
            "architecture": {},
        }

        # Naming conventions
        naming = scan_result.naming_conventions
        patterns["naming_conventions"] = {
            "functions": naming.get("function_naming", "unknown"),
            "classes": naming.get("class_naming", "unknown"),
            "variables": naming.get("variable_naming", "unknown"),
            "consistency": {
                "function_consistency": naming.get("function_naming_confidence", 0),
                "class_consistency": naming.get("class_naming_confidence", 0),
            }
        }

        # Code organization
        structure = scan_result.code_structure
        patterns["code_organization"] = {
            "primary_language": structure.get("primary_language"),
            "file_count": structure.get("file_count"),
            "avg_functions_per_file": structure.get("avg_functions_per_file"),
            "avg_classes_per_file": structure.get("avg_classes_per_file"),
            "hierarchy_depth": len(structure.get("class_hierarchy", [])),
        }

        # Testing approach
        testing = scan_result.testing_patterns
        patterns["testing_approach"] = {
            "framework": testing.get("primary_test_framework", "unknown"),
            "test_naming": testing.get("test_naming_pattern", "unknown"),
            "setup_patterns": list(testing.get("setup_patterns", {}).keys())[:3],
            "assertions": list(testing.get("assertion_methods", {}).keys())[:3],
        }

        # UI patterns
        locators = scan_result.locator_patterns
        patterns["ui_patterns"] = {
            "primary_locator": locators.get("primary_locator_type", "xpath"),
            "preferred_locators": locators.get("preferred_locators", [])[:3],
            "pattern_count": locators.get("locator_diversity", 0),
        }

        # Architecture
        patterns["architecture"] = {
            "app_frameworks": scan_result.detected_frameworks.get("app", []),
            "ui_frameworks": scan_result.detected_frameworks.get("ui", []),
            "testing_frameworks": scan_result.detected_frameworks.get("testing", []),
        }

        return patterns

    @staticmethod
    def _identify_anomalies(scan_result: Any) -> List[Dict[str, Any]]:
        """Identify unusual patterns or anomalies.

        Args:
            scan_result: ScanResult from scanner

        Returns:
            List of anomalies found
        """
        anomalies = []

        # Check for naming inconsistency
        func_confidence = scan_result.naming_conventions.get("function_naming_confidence", 1.0)
        if func_confidence < 0.7:
            anomalies.append({
                "type": "naming_inconsistency",
                "severity": "medium",
                "description": "Function naming is inconsistent",
                "confidence": func_confidence,
                "recommendation": "Establish and enforce function naming convention"
            })

        # Check for mixed frameworks
        ui_frameworks = scan_result.detected_frameworks.get("ui", [])
        if len(ui_frameworks) > 2:
            anomalies.append({
                "type": "multiple_ui_frameworks",
                "severity": "low",
                "description": f"Multiple UI frameworks detected: {', '.join(ui_frameworks)}",
                "frameworks": ui_frameworks,
                "recommendation": "Consider standardizing on a single UI framework"
            })

        # Check for low code density
        structure = scan_result.code_structure
        avg_functions = structure.get("avg_functions_per_file", 0)
        if avg_functions < 2:
            anomalies.append({
                "type": "low_code_density",
                "severity": "low",
                "description": "Low average functions per file",
                "value": avg_functions,
                "recommendation": "Consider organizing related functions together"
            })

        # Check for high code density
        if avg_functions > 20:
            anomalies.append({
                "type": "high_code_density",
                "severity": "low",
                "description": "High average functions per file",
                "value": avg_functions,
                "recommendation": "Consider breaking large files into smaller modules"
            })

        # Check for no tests detected
        testing = scan_result.testing_patterns
        if testing.get("primary_test_framework") == "unknown":
            anomalies.append({
                "type": "no_test_framework_detected",
                "severity": "high",
                "description": "No test framework detected in codebase",
                "recommendation": "Add tests with pytest, unittest, jest, or other framework"
            })

        return anomalies

    @staticmethod
    def _extract_idioms(scan_result: Any) -> Dict[str, List[str]]:
        """Extract language-specific idioms.

        Args:
            scan_result: ScanResult from scanner

        Returns:
            Dictionary mapping languages to their idioms
        """
        idioms = {}

        # Python idioms
        if "python" in scan_result.files_by_language:
            py_imports = [imp.name for pf in scan_result.parsed_files
                         if pf.language == "python" for imp in pf.imports]

            py_idioms = []
            if any("@" in str(func) for pf in scan_result.parsed_files
                  if pf.language == "python" for func in pf.functions):
                py_idioms.append("decorators")
            if "typing" in py_imports or "Type" in str(py_imports):
                py_idioms.append("type_hints")
            if "async" in str(py_imports):
                py_idioms.append("async_await")
            if "dataclass" in str(py_imports):
                py_idioms.append("dataclasses")
            if any("@classmethod" in str(f.metadata) for pf in scan_result.parsed_files
                  if pf.language == "python" for f in pf.functions):
                py_idioms.append("class_methods")

            idioms["python"] = py_idioms if py_idioms else ["basic_functions"]

        # JavaScript/TypeScript idioms
        js_langs = {lang: count for lang, count in scan_result.files_by_language.items()
                   if lang in ["javascript", "typescript"]}
        if js_langs:
            js_idioms = []
            js_imports = [imp.name for pf in scan_result.parsed_files
                         if pf.language in ["javascript", "typescript"] for imp in pf.imports]

            if "async" in str(js_imports) or "await" in str(scan_result.parsed_files):
                js_idioms.append("async_await")
            if "Promise" in str(js_imports):
                js_idioms.append("promises")
            if "React" in str(js_imports):
                js_idioms.append("react_components")
            if "Vue" in str(js_imports):
                js_idioms.append("vue_components")

            idioms["javascript"] = js_idioms if js_idioms else ["es6_modules"]
            if "typescript" in js_langs:
                idioms["typescript"] = js_idioms + ["type_annotations"] if js_idioms else ["type_annotations"]

        # Java idioms
        if "java" in scan_result.files_by_language:
            java_idioms = ["classes", "interfaces"]
            java_imports = [imp.name for pf in scan_result.parsed_files
                           if pf.language == "java" for imp in pf.imports]

            if any("Spring" in imp for imp in java_imports):
                java_idioms.append("spring_framework")
            if any("junit" in imp.lower() for imp in java_imports):
                java_idioms.append("junit_tests")

            idioms["java"] = java_idioms

        # C# idioms
        if "csharp" in scan_result.files_by_language:
            cs_idioms = ["classes", "properties"]
            cs_imports = [imp.name for pf in scan_result.parsed_files
                         if pf.language == "csharp" for imp in pf.imports]

            if any(".NET" in imp for imp in cs_imports):
                cs_idioms.append("dotnet_framework")
            if any("async" in imp.lower() for imp in cs_imports):
                cs_idioms.append("async_await")

            idioms["csharp"] = cs_idioms

        return idioms

    @staticmethod
    def _calculate_metrics(scan_result: Any) -> Dict[str, Any]:
        """Calculate code quality metrics.

        Args:
            scan_result: ScanResult from scanner

        Returns:
            Dictionary with metrics
        """
        structure = scan_result.code_structure
        testing = scan_result.testing_patterns

        metrics = {
            "total_functions": structure.get("total_functions", 0),
            "total_classes": structure.get("total_classes", 0),
            "file_count": structure.get("file_count", 0),
            "avg_functions_per_file": structure.get("avg_functions_per_file", 0),
            "avg_classes_per_file": structure.get("avg_classes_per_file", 0),
            "has_tests": testing.get("primary_test_framework") != "unknown",
            "language_distribution": structure.get("languages", {}),
        }

        # Calculate code density score (0-100)
        if metrics["avg_functions_per_file"] > 0:
            # Optimal is 3-8 functions per file
            if 3 <= metrics["avg_functions_per_file"] <= 8:
                density_score = 100
            elif metrics["avg_functions_per_file"] < 3:
                density_score = 60
            else:
                density_score = 70
        else:
            density_score = 0

        # Calculate organization score (0-100)
        org_score = 85 if len(structure.get("languages", {})) == 1 else 70

        # Calculate testing score (0-100)
        test_score = 100 if metrics["has_tests"] else 30

        metrics["density_score"] = density_score
        metrics["organization_score"] = org_score
        metrics["testing_score"] = test_score
        metrics["overall_score"] = (density_score + org_score + test_score) // 3

        return metrics

    @staticmethod
    def _score_consistency(scan_result: Any, analysis: PatternAnalysis) -> Dict[str, float]:
        """Score consistency across codebase.

        Args:
            scan_result: ScanResult from scanner
            analysis: PatternAnalysis results

        Returns:
            Dictionary with consistency scores
        """
        scores = {}

        # Naming consistency
        func_consistency = scan_result.naming_conventions.get("function_naming_confidence", 0)
        class_consistency = scan_result.naming_conventions.get("class_naming_confidence", 0)
        scores["naming_consistency"] = (func_consistency + class_consistency) / 2

        # Code organization consistency
        structure = scan_result.code_structure
        if structure.get("file_count", 0) > 0:
            # If all similar file counts, good organization
            scores["organization_consistency"] = 0.8 if len(structure.get("languages", {})) == 1 else 0.6
        else:
            scores["organization_consistency"] = 0.0

        # Framework consistency
        frameworks = scan_result.detected_frameworks
        framework_count = sum(len(v) for v in frameworks.values())
        if framework_count <= 2:
            scores["framework_consistency"] = 0.9
        elif framework_count <= 4:
            scores["framework_consistency"] = 0.7
        else:
            scores["framework_consistency"] = 0.4

        # Testing consistency
        testing = scan_result.testing_patterns
        if testing.get("primary_test_framework") != "unknown":
            test_consistency = testing.get("test_naming_confidence", 0)
            scores["testing_consistency"] = test_consistency
        else:
            scores["testing_consistency"] = 0.0

        # Overall consistency
        scores["overall_consistency"] = sum(scores.values()) / len(scores) if scores else 0

        return scores

    @staticmethod
    def _generate_recommendations(analysis: PatternAnalysis) -> List[str]:
        """Generate recommendations based on analysis.

        Args:
            analysis: PatternAnalysis results

        Returns:
            List of recommendations
        """
        recommendations = []

        # Based on anomalies
        for anomaly in analysis.anomalies:
            if "recommendation" in anomaly:
                recommendations.append(anomaly["recommendation"])

        # Based on consistency scores
        consistency = analysis.consistency_scores.get("overall_consistency", 0)
        if consistency < 0.5:
            recommendations.append("Improve overall code consistency across the project")
        elif consistency < 0.7:
            recommendations.append("Work on standardizing code patterns in the project")

        # Based on metrics
        metrics = analysis.code_metrics
        if metrics.get("testing_score", 0) < 50:
            recommendations.append("Increase test coverage and establish testing patterns")

        if metrics.get("density_score", 0) < 70:
            recommendations.append("Review file organization to improve code density")

        # Based on frameworks
        common = analysis.common_patterns.get("architecture", {})
        ui_frameworks = common.get("ui_frameworks", [])
        if not ui_frameworks:
            recommendations.append("Consider adopting a UI framework for consistency")

        return list(set(recommendations))  # Remove duplicates
