"""Detect frameworks and conventions used in codebase."""
import logging
from typing import Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class FrameworkDetector:
    """Detect frameworks and extract conventions."""

    # Framework signatures
    TESTING_FRAMEWORKS = {
        "pytest": {
            "keywords": ["pytest", "conftest", "@pytest.fixture"],
            "features": {"parallel_execution", "fixtures", "plugins"},
            "conventions": {
                "test_naming": "test_*.py or *_test.py",
                "assertion": "assert statement",
                "setup": "setup_function/setup_method",
                "teardown": "teardown_function/teardown_method",
            }
        },
        "unittest": {
            "keywords": ["unittest", "TestCase", "unittest.main"],
            "features": {"discovery", "test_suites", "assertions"},
            "conventions": {
                "test_naming": "test_*.py",
                "class_naming": "Test* classes",
                "assertion": "self.assert*",
                "setup": "setUp/setUpClass",
                "teardown": "tearDown/tearDownClass",
            }
        },
        "jest": {
            "keywords": ["jest", "describe", "test(", "expect"],
            "features": {"snapshots", "mocking", "async_support"},
            "conventions": {
                "test_naming": "*.test.js or *.spec.js",
                "assertion": "expect().toBe/toEqual/etc",
                "setup": "beforeEach/beforeAll",
                "teardown": "afterEach/afterAll",
            }
        },
        "mocha": {
            "keywords": ["mocha", "describe", "it(", "expect"],
            "features": {"async_support", "hooks", "reporters"},
            "conventions": {
                "test_naming": "*.test.js or *.spec.js",
                "assertion": "expect() or assert()",
                "setup": "before/beforeEach",
                "teardown": "after/afterEach",
            }
        },
        "nunit": {
            "keywords": ["NUnit", "[Test]", "TestFixture", "Assert."],
            "features": {"attributes", "fixtures", "data_driven"},
            "conventions": {
                "test_naming": "Test* methods",
                "class_naming": "*Tests or *Fixtures",
                "assertion": "Assert.*",
                "setup": "[SetUp] or [OneTimeSetUp]",
                "teardown": "[TearDown] or [OneTimeTearDown]",
            }
        },
        "xunit": {
            "keywords": ["xUnit", "[Fact]", "[Theory]", "Assert."],
            "features": {"facts", "theories", "traits"},
            "conventions": {
                "test_naming": "Public methods",
                "class_naming": "*Tests",
                "assertion": "Assert.*",
            }
        },
    }

    UI_FRAMEWORKS = {
        "react": {
            "keywords": ["react", "jsx", "useState", "useEffect", "functional component"],
            "features": {"hooks", "context_api", "component_based"},
            "conventions": {
                "component_naming": "PascalCase",
                "file_naming": "PascalCase.jsx/tsx",
                "state_management": "useState hooks or Context",
                "props_pattern": "props object",
            }
        },
        "vue": {
            "keywords": ["vue", "vue.js", "v-if", "v-for", ".vue"],
            "features": {"directives", "single_file_components", "composition_api"},
            "conventions": {
                "component_naming": "PascalCase",
                "file_naming": "PascalCase.vue",
                "data_binding": "v-bind, v-model",
                "lifecycle": "setup() or lifecycle hooks",
            }
        },
        "angular": {
            "keywords": ["angular", "@angular", "decorator", "Injectable"],
            "features": {"dependency_injection", "decorators", "rxjs"},
            "conventions": {
                "component_naming": "*.component.ts",
                "service_naming": "*.service.ts",
                "decorator_pattern": "@Component, @Injectable, @NgModule",
                "pipes": "*.pipe.ts",
            }
        },
        "selenium": {
            "keywords": ["selenium", "WebDriver", "By.", "find_element"],
            "features": {"cross_browser", "wait_support", "actions"},
            "conventions": {
                "locator_strategy": "CSS/XPath/ID recommended",
                "wait_pattern": "WebDriverWait recommended",
                "page_object": "Page Object Model",
            }
        },
        "playwright": {
            "keywords": ["playwright", "browser", "page", "locator"],
            "features": {"cross_browser", "auto_wait", "debugging"},
            "conventions": {
                "locator_strategy": "CSS > XPath > text",
                "wait_pattern": "auto waits",
                "page_object": "Page Object Model",
            }
        },
        "cypress": {
            "keywords": ["cypress", "cy.", "describe", "it"],
            "features": {"real_browser", "debugging", "retries"},
            "conventions": {
                "locator_strategy": "CSS selector preferred",
                "command_chaining": "cy.get().click().type()",
                "fixtures": "fixture files",
            }
        },
    }

    APP_FRAMEWORKS = {
        "django": {
            "keywords": ["django", "models.py", "views.py", "urls.py"],
            "structure": "MTV (Model-Template-View)",
            "conventions": {
                "naming": "snake_case functions/files",
                "class_naming": "PascalCase",
                "models": "models.py file",
                "views": "views.py file",
            }
        },
        "flask": {
            "keywords": ["flask", "Flask", "@app.route", "blueprints"],
            "structure": "Modular routes",
            "conventions": {
                "naming": "snake_case",
                "file_organization": "By feature/blueprint",
                "routing": "@app.route decorator",
            }
        },
        "express": {
            "keywords": ["express", "app.get", "app.post", "middleware"],
            "structure": "Middleware-based",
            "conventions": {
                "naming": "camelCase",
                "file_organization": "routes/controllers/middleware",
                "async_pattern": "async/await",
            }
        },
        "spring": {
            "keywords": ["springframework", "@SpringBootApplication", "@RestController", "@Service"],
            "structure": "Annotation-based",
            "conventions": {
                "naming": "camelCase for methods, PascalCase for classes",
                "annotations": "@Controller, @Service, @Repository",
                "package_structure": "com.company.app",
            }
        },
    }

    @staticmethod
    def detect_framework(imports: List[str], file_names: List[str]) -> Dict[str, Any]:
        """Detect which frameworks are used in codebase.

        Args:
            imports: List of all imports from codebase
            file_names: List of all file names in codebase

        Returns:
            Dictionary with detected frameworks
        """
        import_str = " ".join(imports).lower()
        file_str = " ".join(file_names).lower()

        detected = {
            "testing": [],
            "ui": [],
            "app": [],
        }

        # Check testing frameworks
        for framework_name, config in FrameworkDetector.TESTING_FRAMEWORKS.items():
            keywords = config["keywords"]
            if any(keyword.lower() in import_str or keyword.lower() in file_str for keyword in keywords):
                detected["testing"].append(framework_name)

        # Check UI frameworks
        for framework_name, config in FrameworkDetector.UI_FRAMEWORKS.items():
            keywords = config["keywords"]
            if any(keyword.lower() in import_str or keyword.lower() in file_str for keyword in keywords):
                detected["ui"].append(framework_name)

        # Check app frameworks
        for framework_name, config in FrameworkDetector.APP_FRAMEWORKS.items():
            keywords = config["keywords"]
            if any(keyword.lower() in import_str or keyword.lower() in file_str for keyword in keywords):
                detected["app"].append(framework_name)

        return detected

    @staticmethod
    def get_conventions(detected_frameworks: Dict[str, List[str]]) -> Dict[str, Any]:
        """Get best practice conventions for detected frameworks.

        Args:
            detected_frameworks: Output from detect_framework()

        Returns:
            Dictionary with applicable conventions
        """
        conventions = {
            "naming": {},
            "file_structure": {},
            "testing": {},
            "best_practices": [],
        }

        # Apply testing framework conventions
        if detected_frameworks["testing"]:
            primary_test_framework = detected_frameworks["testing"][0]
            if primary_test_framework in FrameworkDetector.TESTING_FRAMEWORKS:
                config = FrameworkDetector.TESTING_FRAMEWORKS[primary_test_framework]
                conventions["testing"] = config["conventions"]
                conventions["best_practices"].extend([
                    f"Use {primary_test_framework} framework",
                    f"Follow {primary_test_framework} conventions",
                ])

        # Apply UI framework conventions
        if detected_frameworks["ui"]:
            primary_ui = detected_frameworks["ui"][0]
            if primary_ui in FrameworkDetector.UI_FRAMEWORKS:
                config = FrameworkDetector.UI_FRAMEWORKS[primary_ui]
                conventions["naming"].update(config["conventions"])
                conventions["best_practices"].extend([
                    f"Use {primary_ui} conventions",
                    f"Follow {primary_ui} locator strategies",
                ])

        # Apply app framework conventions
        if detected_frameworks["app"]:
            primary_app = detected_frameworks["app"][0]
            if primary_app in FrameworkDetector.APP_FRAMEWORKS:
                config = FrameworkDetector.APP_FRAMEWORKS[primary_app]
                conventions["naming"].update(config["conventions"])
                conventions["file_structure"] = config.get("structure", "")
                conventions["best_practices"].extend([
                    f"Follow {primary_app} architecture",
                    f"Use {primary_app} naming conventions",
                ])

        return conventions

    @staticmethod
    def detect_patterns(codebase_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Detect overall patterns from codebase analysis.

        Args:
            codebase_analysis: Analysis result with language stats, functions, etc.

        Returns:
            Dictionary with detected patterns
        """
        patterns = {
            "primary_language": codebase_analysis.get("primary_language", "unknown"),
            "language_distribution": codebase_analysis.get("languages", {}),
            "code_density": codebase_analysis.get("avg_functions_per_file", 0),
            "architecture": "unknown",
            "testing_coverage": "unknown",
            "ui_component_density": 0,
        }

        # Detect architecture
        languages = codebase_analysis.get("languages", {})
        if "java" in languages and languages["java"] > 0:
            patterns["architecture"] = "Spring/Enterprise"
        elif "python" in languages and languages["python"] > 0:
            patterns["architecture"] = "Flask/Django style"
        elif "javascript" in languages or "typescript" in languages:
            patterns["architecture"] = "Node.js/React style"
        elif "csharp" in languages:
            patterns["architecture"] = ".NET style"

        # Estimate testing coverage
        total_functions = codebase_analysis.get("total_functions", 0)
        if total_functions > 0:
            # This would be refined with actual test detection
            patterns["testing_coverage"] = "To be measured"

        return patterns

    @staticmethod
    def get_summary(detected_frameworks: Dict[str, List[str]],
                   patterns: Dict[str, Any],
                   conventions: Dict[str, Any]) -> Dict[str, Any]:
        """Get a summary of detected framework info.

        Args:
            detected_frameworks: Detected frameworks
            patterns: Detected patterns
            conventions: Extracted conventions

        Returns:
            Summary dictionary
        """
        return {
            "frameworks": detected_frameworks,
            "patterns": patterns,
            "conventions": conventions,
            "primary_test_framework": detected_frameworks["testing"][0] if detected_frameworks["testing"] else "unknown",
            "primary_ui_framework": detected_frameworks["ui"][0] if detected_frameworks["ui"] else "unknown",
            "primary_app_framework": detected_frameworks["app"][0] if detected_frameworks["app"] else "unknown",
        }
