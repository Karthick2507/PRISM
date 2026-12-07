from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime


class TestStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    TIMEOUT = "timeout"


class ReportFormat(str, Enum):
    JSON = "json"
    HTML = "html"
    MARKDOWN = "markdown"
    XML = "xml"


@dataclass
class PerformanceMetrics:
    duration_ms: float
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    memory_mb: float = 0.0
    cpu_percent: float = 0.0

    def elapsed_seconds(self) -> float:
        if self.end_time:
            delta = self.end_time - self.start_time
            return delta.total_seconds()
        return self.duration_ms / 1000.0


@dataclass
class CoverageData:
    statement_coverage: float = 0.0
    branch_coverage: float = 0.0
    function_coverage: float = 0.0
    line_coverage: float = 0.0
    covered_lines: List[int] = field(default_factory=list)
    uncovered_lines: List[int] = field(default_factory=list)
    coverage_percentage: float = 0.0


@dataclass
class TestResult:
    test_name: str
    status: TestStatus
    duration_ms: float = 0.0
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    stdout: str = ""
    stderr: str = ""
    assertions_passed: int = 0
    assertions_failed: int = 0
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def is_passed(self) -> bool:
        return self.status == TestStatus.PASSED

    def is_failed(self) -> bool:
        return self.status == TestStatus.FAILED

    def total_assertions(self) -> int:
        return self.assertions_passed + self.assertions_failed


@dataclass
class ExecutionReport:
    suite_name: str
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    error_tests: int = 0
    timeout_tests: int = 0
    test_results: List[TestResult] = field(default_factory=list)
    coverage_data: Optional[CoverageData] = None
    performance_metrics: Optional[PerformanceMetrics] = None
    execution_time_ms: float = 0.0
    success_rate: float = 0.0
    tags: List[str] = field(default_factory=list)
    environment: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def add_test_result(self, result: TestResult) -> None:
        self.test_results.append(result)
        if result.status == TestStatus.PASSED:
            self.passed_tests += 1
        elif result.status == TestStatus.FAILED:
            self.failed_tests += 1
        elif result.status == TestStatus.SKIPPED:
            self.skipped_tests += 1
        elif result.status == TestStatus.ERROR:
            self.error_tests += 1
        elif result.status == TestStatus.TIMEOUT:
            self.timeout_tests += 1
        self.total_tests += 1
        self._update_success_rate()

    def _update_success_rate(self) -> None:
        if self.total_tests > 0:
            self.success_rate = (self.passed_tests / self.total_tests) * 100.0
        else:
            self.success_rate = 0.0

    def get_failed_tests(self) -> List[TestResult]:
        return [t for t in self.test_results if t.status == TestStatus.FAILED]

    def get_passed_tests(self) -> List[TestResult]:
        return [t for t in self.test_results if t.status == TestStatus.PASSED]

    def get_error_tests(self) -> List[TestResult]:
        return [t for t in self.test_results if t.status == TestStatus.ERROR]

    def summary(self) -> str:
        return (
            f"Tests: {self.total_tests} | "
            f"✓ {self.passed_tests} | "
            f"✗ {self.failed_tests} | "
            f"⊘ {self.skipped_tests} | "
            f"⚠ {self.error_tests} | "
            f"Success: {self.success_rate:.1f}%"
        )
