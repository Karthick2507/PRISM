"""Tests for PRISM Scanner components."""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from prism.scanner import CodeParser, PatternExtractor, FrameworkDetector, AppScanner


class TestCodeParser:
    """Test CodeParser component."""

    def test_parse_python_file(self):
        """Test parsing Python file."""
        prism_dir = Path(__file__).parent.parent
        test_file = prism_dir / "prism" / "core" / "registry.py"

        if not test_file.exists():
            pytest.skip(f"Test file not found: {test_file}")

        parsed = CodeParser.parse_file(str(test_file))

        assert parsed.language == "python"
        assert len(parsed.functions) > 0, "Should find functions"
        assert len(parsed.imports) > 0, "Should find imports"

    def test_parser_supported_languages(self):
        """Test supported file extensions."""
        expected = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cs"}
        assert set(CodeParser.SUPPORTED_EXTENSIONS) == expected

    def test_naming_style_detection(self):
        """Test naming style detection."""
        assert CodeParser._detect_naming_style("test_function") == "snake_case"
        assert CodeParser._detect_naming_style("testFunction") == "camelCase"
        assert CodeParser._detect_naming_style("TestClass") == "PascalCase"
        assert CodeParser._detect_naming_style("TEST_CONSTANT") == "CONSTANT_CASE"


class TestPatternExtractor:
    """Test PatternExtractor component."""

    def test_extract_naming_conventions(self):
        """Test extracting naming conventions."""
        prism_dir = Path(__file__).parent.parent

        # Scan repository
        scanner = AppScanner(str(prism_dir))
        result = scanner.scan_repository()

        conventions = result.naming_conventions

        assert "function_naming" in conventions
        assert "class_naming" in conventions
        assert conventions["function_naming"] in ["snake_case", "camelCase", "PascalCase"]
        assert conventions["class_naming"] in ["snake_case", "camelCase", "PascalCase"]

    def test_is_test_file_detection(self):
        """Test test file detection."""
        assert PatternExtractor._is_test_file("/path/to/test_something.py")
        assert PatternExtractor._is_test_file("/path/to/something_test.py")
        assert PatternExtractor._is_test_file("/test/file.py")
        assert not PatternExtractor._is_test_file("/path/to/something.py")


class TestFrameworkDetector:
    """Test FrameworkDetector component."""

    def test_detect_framework(self):
        """Test framework detection."""
        imports = ["pytest", "flask", "react"]
        files = ["test_something.py", "app.py", "component.jsx"]

        detected = FrameworkDetector.detect_framework(imports, files)

        assert "testing" in detected
        assert "app" in detected
        assert "ui" in detected

    def test_get_conventions(self):
        """Test extracting conventions."""
        frameworks = {
            "testing": ["pytest"],
            "ui": ["playwright"],
            "app": ["django"],
        }

        conventions = FrameworkDetector.get_conventions(frameworks)

        assert "naming" in conventions
        assert "testing" in conventions
        assert "best_practices" in conventions
        assert len(conventions["best_practices"]) > 0


class TestAppScanner:
    """Test AppScanner orchestrator."""

    def test_scan_repository(self):
        """Test repository scanning."""
        prism_dir = Path(__file__).parent.parent

        scanner = AppScanner(str(prism_dir))
        result = scanner.scan_repository()

        # Verify basic metrics
        assert result.total_files_scanned > 0
        assert result.total_functions > 0
        assert result.total_classes > 0

        # Verify language detection
        assert "python" in result.files_by_language

        # Verify pattern extraction
        assert result.naming_conventions is not None
        assert result.code_structure is not None

        # Verify framework detection
        assert isinstance(result.detected_frameworks, dict)

    def test_file_metrics(self):
        """Test file metrics calculation."""
        prism_dir = Path(__file__).parent.parent

        scanner = AppScanner(str(prism_dir))
        result = scanner.scan_repository()

        metrics = scanner.get_file_metrics()

        assert metrics["total_files"] == result.total_files_scanned
        assert metrics["total_lines"] > 0
        assert "lines_by_language" in metrics

    def test_find_code_files(self):
        """Test finding code files."""
        prism_dir = Path(__file__).parent.parent

        scanner = AppScanner(str(prism_dir))
        files = scanner._find_code_files()

        assert len(files) > 0
        assert all(str(f).endswith(tuple(CodeParser.SUPPORTED_EXTENSIONS)) for f in files)

    def test_skip_dirs_exclusion(self):
        """Test that skip dirs are excluded."""
        prism_dir = Path(__file__).parent.parent

        scanner = AppScanner(str(prism_dir))
        files = scanner._find_code_files()

        # Verify no files from skip directories (check for path separator patterns)
        for skip_dir in scanner.SKIP_DIRS:
            skip_pattern = f"/{skip_dir}/"
            file_str = " ".join(str(f) for f in files).lower()
            assert skip_pattern not in file_str, f"Should skip {skip_dir} directory"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
