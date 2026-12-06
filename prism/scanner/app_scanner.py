"""Main application scanner - orchestrates repository scanning."""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime

from prism.scanner.code_parser import CodeParser, ParsedFile
from prism.scanner.pattern_extractor import PatternExtractor
from prism.scanner.framework_detector import FrameworkDetector

logger = logging.getLogger(__name__)


@dataclass
class ScanResult:
    """Results from scanning a repository."""
    repo_path: str
    scan_time: str
    total_files_scanned: int = 0
    files_by_language: Dict[str, int] = field(default_factory=dict)
    total_functions: int = 0
    total_classes: int = 0
    parsed_files: List[ParsedFile] = field(default_factory=list)
    file_paths: List[str] = field(default_factory=list)
    naming_conventions: Dict[str, Any] = field(default_factory=dict)
    code_structure: Dict[str, Any] = field(default_factory=dict)
    testing_patterns: Dict[str, Any] = field(default_factory=dict)
    locator_patterns: Dict[str, Any] = field(default_factory=dict)
    import_patterns: Dict[str, Any] = field(default_factory=dict)
    detected_frameworks: Dict[str, List[str]] = field(default_factory=dict)
    conventions: Dict[str, Any] = field(default_factory=dict)
    patterns: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class AppScanner:
    """Scan application repository for patterns and conventions."""

    # Directories to skip during scanning
    SKIP_DIRS = {
        ".git",
        ".venv", "venv", "env",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        "build", "dist", "target",
        ".idea", ".vscode",
        "coverage", "htmlcov",
        ".egg-info",
        ".next", "out",
    }

    # Extensions to scan
    SUPPORTED_EXTENSIONS = {
        ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cs", ".csharp"
    }

    def __init__(self, repo_path: str):
        """Initialize scanner.

        Args:
            repo_path: Path to repository root
        """
        self.repo_path = Path(repo_path)
        self.parsed_files: List[ParsedFile] = []
        self.file_paths: List[str] = []

    def scan_repository(self) -> ScanResult:
        """Scan entire repository for patterns.

        Returns:
            ScanResult with all findings
        """
        logger.info(f"Starting repository scan: {self.repo_path}")
        start_time = datetime.now()

        result = ScanResult(
            repo_path=str(self.repo_path),
            scan_time=start_time.isoformat()
        )

        result.total_files_scanned = 0

        try:
            # Find all code files
            self.file_paths = self._find_code_files()
            logger.info(f"Found {len(self.file_paths)} code files")

            # Parse files
            for file_path in self.file_paths:
                try:
                    parsed = CodeParser.parse_file(file_path)
                    self.parsed_files.append(parsed)

                    # Track by language
                    if parsed.language not in result.files_by_language:
                        result.files_by_language[parsed.language] = 0
                    result.files_by_language[parsed.language] += 1

                    # Count elements
                    result.total_functions += len(parsed.functions)
                    result.total_classes += len(parsed.classes)

                except Exception as e:
                    logger.error(f"Error parsing {file_path}: {e}")
                    result.errors.append(f"Parse error in {file_path}: {str(e)}")

            result.total_files_scanned = len(self.file_paths)
            result.parsed_files = self.parsed_files
            result.file_paths = self.file_paths

            # Extract patterns
            logger.info("Extracting patterns...")
            result.naming_conventions = PatternExtractor.extract_naming_conventions(self.parsed_files)
            result.code_structure = PatternExtractor.extract_code_structure(self.parsed_files)
            result.testing_patterns = PatternExtractor.extract_testing_patterns(self.parsed_files, self.file_paths)
            result.locator_patterns = PatternExtractor.extract_locator_patterns(self.parsed_files, self.file_paths)
            result.import_patterns = PatternExtractor.extract_import_patterns(self.parsed_files)

            # Detect frameworks
            logger.info("Detecting frameworks...")
            all_imports = [imp.name for pf in self.parsed_files for imp in pf.imports]
            all_files = [str(Path(fp).name) for fp in self.file_paths]
            result.detected_frameworks = FrameworkDetector.detect_framework(all_imports, all_files)

            # Get conventions
            logger.info("Extracting conventions...")
            result.conventions = FrameworkDetector.get_conventions(result.detected_frameworks)

            # Get patterns
            logger.info("Analyzing patterns...")
            result.patterns = FrameworkDetector.detect_patterns(result.code_structure)

            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(f"Repository scan completed in {elapsed:.2f}s")

        except Exception as e:
            logger.error(f"Fatal error during scan: {e}")
            result.errors.append(f"Fatal scan error: {str(e)}")

        return result

    def _find_code_files(self) -> List[str]:
        """Find all code files in repository.

        Returns:
            List of file paths
        """
        code_files = []

        try:
            for file_path in self.repo_path.rglob("*"):
                # Skip directories in SKIP_DIRS
                if any(skip in file_path.parts for skip in self.SKIP_DIRS):
                    continue

                # Check if it's a file with supported extension
                if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                    code_files.append(str(file_path))

        except Exception as e:
            logger.error(f"Error finding code files: {e}")

        return sorted(code_files)

    def get_file_metrics(self) -> Dict[str, Any]:
        """Get metrics about scanned files.

        Returns:
            Dictionary with file metrics
        """
        metrics = {
            "total_files": len(self.file_paths),
            "files_by_language": {},
            "total_lines": 0,
            "avg_lines_per_file": 0,
        }

        lines_by_language = {}

        for file_path, parsed in zip(self.file_paths, self.parsed_files):
            if parsed.language not in metrics["files_by_language"]:
                metrics["files_by_language"][parsed.language] = 0
            metrics["files_by_language"][parsed.language] += 1

            # Count lines
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = len(f.readlines())
                    metrics["total_lines"] += lines
                    if parsed.language not in lines_by_language:
                        lines_by_language[parsed.language] = 0
                    lines_by_language[parsed.language] += lines
            except Exception as e:
                logger.debug(f"Error counting lines in {file_path}: {e}")

        if self.file_paths:
            metrics["avg_lines_per_file"] = metrics["total_lines"] // len(self.file_paths)

        metrics["lines_by_language"] = lines_by_language

        return metrics

    def get_patterns_found(self) -> List[Dict[str, Any]]:
        """Get list of all patterns found.

        Returns:
            List of pattern dictionaries
        """
        patterns = []

        for parsed in self.parsed_files:
            if parsed.patterns:
                patterns.append({
                    "file": str(parsed.file_path),
                    "language": parsed.language,
                    "patterns": parsed.patterns,
                })

        return patterns

    def get_framework_info(self) -> Dict[str, Any]:
        """Get detected framework information.

        Returns:
            Dictionary with framework info
        """
        return {
            "detected_frameworks": self._get_detected_frameworks(),
            "primary_frameworks": self._get_primary_frameworks(),
            "conventions": self._get_all_conventions(),
        }

    def _get_detected_frameworks(self) -> Dict[str, List[str]]:
        """Get list of detected frameworks."""
        if not self.parsed_files:
            return {"testing": [], "ui": [], "app": []}

        all_imports = [imp.name for pf in self.parsed_files for imp in pf.imports]
        all_files = [str(Path(fp).name) for fp in self.file_paths]

        return FrameworkDetector.detect_framework(all_imports, all_files)

    def _get_primary_frameworks(self) -> Dict[str, str]:
        """Get primary framework for each category."""
        frameworks = self._get_detected_frameworks()

        return {
            "testing": frameworks["testing"][0] if frameworks["testing"] else "unknown",
            "ui": frameworks["ui"][0] if frameworks["ui"] else "unknown",
            "app": frameworks["app"][0] if frameworks["app"] else "unknown",
        }

    def _get_all_conventions(self) -> Dict[str, Any]:
        """Get all extracted conventions."""
        frameworks = self._get_detected_frameworks()
        return FrameworkDetector.get_conventions(frameworks)

    def print_summary(self, result: ScanResult) -> None:
        """Print scan summary.

        Args:
            result: ScanResult from scan
        """
        print("\n" + "=" * 80)
        print("REPOSITORY SCAN SUMMARY")
        print("=" * 80)

        print(f"\nRepository: {result.repo_path}")
        print(f"Scan Time: {result.scan_time}")
        print(f"Files Scanned: {result.total_files_scanned}")

        print("\nFiles by Language:")
        for lang, count in result.files_by_language.items():
            print(f"  {lang}: {count}")

        print(f"\nTotal Functions: {result.total_functions}")
        print(f"Total Classes: {result.total_classes}")

        print("\nDetected Frameworks:")
        for category, frameworks in result.detected_frameworks.items():
            print(f"  {category}: {', '.join(frameworks) or 'None'}")

        print("\nNaming Conventions:")
        for name, style in result.naming_conventions.items():
            if not name.endswith("_confidence"):
                print(f"  {name}: {style}")

        if result.errors:
            print("\nErrors:")
            for error in result.errors:
                print(f"  - {error}")

        print("=" * 80 + "\n")
