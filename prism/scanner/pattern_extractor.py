"""Extract patterns from parsed code."""
import re
import logging
from typing import Dict, List, Any, Tuple
from collections import Counter
from pathlib import Path

logger = logging.getLogger(__name__)


class PatternExtractor:
    """Extract code patterns and conventions."""

    @staticmethod
    def extract_naming_conventions(parsed_files: List[Any]) -> Dict[str, Any]:
        """Extract naming convention patterns.

        Args:
            parsed_files: List of ParsedFile objects

        Returns:
            Dictionary with naming patterns
        """
        naming_patterns = {
            "function_naming": Counter(),
            "class_naming": Counter(),
            "variable_naming": Counter(),
        }

        for parsed_file in parsed_files:
            styles = parsed_file.patterns.get("naming_styles", [])
            for func in parsed_file.functions:
                style = PatternExtractor._get_naming_style(func.name)
                naming_patterns["function_naming"][style] += 1

            for cls in parsed_file.classes:
                style = PatternExtractor._get_naming_style(cls.name)
                naming_patterns["class_naming"][style] += 1

            for var in parsed_file.variables:
                style = PatternExtractor._get_naming_style(var.name)
                naming_patterns["variable_naming"][style] += 1

        # Get most common style for each
        result = {}
        for category, counter in naming_patterns.items():
            if counter:
                most_common = counter.most_common(1)[0]
                result[category] = most_common[0]
                result[f"{category}_confidence"] = most_common[1] / sum(counter.values())
            else:
                result[category] = "unknown"
                result[f"{category}_confidence"] = 0.0

        return result

    @staticmethod
    def extract_code_structure(parsed_files: List[Any]) -> Dict[str, Any]:
        """Extract code organization patterns.

        Args:
            parsed_files: List of ParsedFile objects

        Returns:
            Dictionary with structure patterns
        """
        languages = Counter()
        total_functions = 0
        total_classes = 0
        imports_by_module = Counter()
        class_hierarchy = []

        for parsed_file in parsed_files:
            languages[parsed_file.language] += 1
            total_functions += len(parsed_file.functions)
            total_classes += len(parsed_file.classes)

            # Track imports
            for imp in parsed_file.imports:
                imports_by_module[imp.name] += 1

            # Track class hierarchies
            for cls in parsed_file.classes:
                if "bases" in cls.metadata and cls.metadata["bases"]:
                    class_hierarchy.append({
                        "class": cls.name,
                        "extends": cls.metadata["bases"]
                    })

        return {
            "languages": dict(languages),
            "total_functions": total_functions,
            "total_classes": total_classes,
            "avg_functions_per_file": total_functions / len(parsed_files) if parsed_files else 0,
            "avg_classes_per_file": total_classes / len(parsed_files) if parsed_files else 0,
            "primary_language": languages.most_common(1)[0][0] if languages else "unknown",
            "top_imports": dict(imports_by_module.most_common(10)),
            "class_hierarchy": class_hierarchy,
            "file_count": len(parsed_files),
        }

    @staticmethod
    def extract_testing_patterns(parsed_files: List[Any], file_paths: List[str]) -> Dict[str, Any]:
        """Extract testing patterns from test files.

        Args:
            parsed_files: List of ParsedFile objects
            file_paths: Corresponding file paths

        Returns:
            Dictionary with testing patterns
        """
        test_naming_patterns = Counter()
        assertion_patterns = Counter()
        setup_patterns = Counter()
        test_frameworks = Counter()

        for parsed_file, file_path in zip(parsed_files, file_paths):
            # Only analyze test files
            if not PatternExtractor._is_test_file(file_path):
                continue

            # Detect test framework
            framework = PatternExtractor._detect_test_framework(parsed_file)
            if framework:
                test_frameworks[framework] += 1

            # Analyze test function naming
            for func in parsed_file.functions:
                if func.name.startswith("test_") or func.name.startswith("Test"):
                    if func.name.startswith("test_"):
                        test_naming_patterns["test_xxx"] += 1
                    else:
                        test_naming_patterns["TestXxx"] += 1

                # Look for setup/teardown patterns
                if any(x in func.name.lower() for x in ["setup", "teardown", "before", "after"]):
                    setup_patterns[func.name] += 1

        # Read actual test files for assertion patterns
        for parsed_file, file_path in zip(parsed_files, file_paths):
            if PatternExtractor._is_test_file(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        # Find assertion methods
                        assertions = re.findall(r'\.(assert[A-Za-z]+)\(', content)
                        for assertion in assertions:
                            assertion_patterns[assertion] += 1
                except Exception as e:
                    logger.debug(f"Error reading {file_path}: {e}")

        return {
            "test_frameworks": dict(test_frameworks),
            "primary_test_framework": test_frameworks.most_common(1)[0][0] if test_frameworks else "unknown",
            "test_naming_pattern": test_naming_patterns.most_common(1)[0][0] if test_naming_patterns else "test_xxx",
            "setup_patterns": dict(setup_patterns.most_common(5)),
            "assertion_methods": dict(assertion_patterns.most_common(10)),
            "test_naming_confidence": test_naming_patterns.most_common(1)[0][1] / sum(test_naming_patterns.values()) if test_naming_patterns else 0,
        }

    @staticmethod
    def extract_locator_patterns(parsed_files: List[Any], file_paths: List[str]) -> Dict[str, Any]:
        """Extract UI element locator patterns from test/UI code.

        Args:
            parsed_files: List of ParsedFile objects
            file_paths: Corresponding file paths

        Returns:
            Dictionary with locator patterns
        """
        locator_types = Counter()
        locator_patterns = Counter()
        selector_patterns = Counter()

        # XPath patterns
        xpath_pattern = r"['\"]//[^'\"]+['\"]"
        # CSS selectors
        css_pattern = r"['\"](?:\.|#)[^'\"]*['\"]"
        # ID attributes
        id_pattern = r"['\"]#[a-zA-Z0-9_-]+['\"]"
        # Data attributes
        data_pattern = r"\[data-[^]]+\]"
        # Aria labels
        aria_pattern = r"\[aria-[^]]+\]"

        for parsed_file, file_path in zip(parsed_files, file_paths):
            if PatternExtractor._is_test_file(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()

                        # Count locator type usage
                        xpath_matches = re.findall(xpath_pattern, content)
                        css_matches = re.findall(css_pattern, content)
                        id_matches = re.findall(id_pattern, content)
                        data_matches = re.findall(data_pattern, content)
                        aria_matches = re.findall(aria_pattern, content)

                        if xpath_matches:
                            locator_types["xpath"] += len(xpath_matches)
                        if css_matches:
                            locator_types["css"] += len(css_matches)
                        if id_matches:
                            locator_types["id"] += len(id_matches)
                        if data_matches:
                            locator_types["data-attribute"] += len(data_matches)
                        if aria_matches:
                            locator_types["aria-label"] += len(aria_matches)

                        # Extract common selector patterns
                        all_selectors = xpath_matches + css_matches + id_matches
                        for selector in all_selectors:
                            # Normalize and store
                            selector_patterns[selector] += 1

                except Exception as e:
                    logger.debug(f"Error analyzing {file_path}: {e}")

        # Get most common locator type
        preferred_locators = []
        for locator_type, count in locator_types.most_common():
            preferred_locators.append(locator_type)

        return {
            "locator_types": dict(locator_types),
            "preferred_locators": preferred_locators,
            "primary_locator_type": preferred_locators[0] if preferred_locators else "xpath",
            "common_patterns": dict(selector_patterns.most_common(10)),
            "locator_diversity": len(locator_types),
        }

    @staticmethod
    def extract_import_patterns(parsed_files: List[Any]) -> Dict[str, Any]:
        """Extract import and dependency patterns.

        Args:
            parsed_files: List of ParsedFile objects

        Returns:
            Dictionary with import patterns
        """
        frameworks = Counter()
        testing_libs = Counter()
        ui_libs = Counter()
        utility_libs = Counter()

        # Library classification
        test_keywords = ["pytest", "unittest", "jest", "mocha", "jasmine", "nunit", "xunit", "testng"]
        ui_keywords = ["react", "vue", "angular", "selenium", "playwright", "cypress", "puppeteer"]
        common_frameworks = ["django", "flask", "express", "fastapi", "spring", ".net"]

        for parsed_file in parsed_files:
            for imp in parsed_file.imports:
                name = imp.name.lower()

                # Classify import
                for test_lib in test_keywords:
                    if test_lib in name:
                        testing_libs[imp.name] += 1
                        break

                for ui_lib in ui_keywords:
                    if ui_lib in name:
                        ui_libs[imp.name] += 1
                        break

                for framework in common_frameworks:
                    if framework in name:
                        frameworks[imp.name] += 1
                        break

                # Catch-all for utilities
                if imp.name not in [item[0] for item in list(testing_libs.items()) + list(ui_libs.items()) + list(frameworks.items())]:
                    utility_libs[imp.name] += 1

        return {
            "testing_frameworks": dict(testing_libs.most_common(5)),
            "ui_frameworks": dict(ui_libs.most_common(5)),
            "app_frameworks": dict(frameworks.most_common(5)),
            "utility_libraries": dict(utility_libs.most_common(10)),
            "primary_testing_framework": testing_libs.most_common(1)[0][0] if testing_libs else "unknown",
            "primary_ui_framework": ui_libs.most_common(1)[0][0] if ui_libs else "unknown",
        }

    @staticmethod
    def _get_naming_style(name: str) -> str:
        """Detect naming style of a name."""
        if not name:
            return "unknown"

        if name.isupper() and "_" in name:
            return "CONSTANT_CASE"
        elif "_" in name:
            return "snake_case"
        elif name[0].isupper():
            return "PascalCase"
        elif "-" in name:
            return "kebab-case"
        elif name[0].islower():
            return "camelCase"

        return "unknown"

    @staticmethod
    def _is_test_file(file_path: str) -> bool:
        """Check if file is a test file."""
        path = Path(file_path).as_posix().lower()
        return any(x in path for x in [
            "/test", "\\test",
            "/spec", "\\spec",
            "_test.", "_spec.",
            ".test.", ".spec.",
        ])

    @staticmethod
    def _detect_test_framework(parsed_file: Any) -> str:
        """Detect test framework from imports."""
        import_names = [imp.name.lower() for imp in parsed_file.imports]

        frameworks = {
            "pytest": "pytest",
            "unittest": "unittest",
            "jest": "jest",
            "mocha": "mocha",
            "jasmine": "jasmine",
            "nunit": "nunit",
            "xunit": "xunit",
            "testng": "testng",
        }

        for keyword, framework in frameworks.items():
            if any(keyword in imp for imp in import_names):
                return framework

        return None
