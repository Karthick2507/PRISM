import json
from datetime import datetime

import pytest

from prism.test_execution_engine.models import (
    CoverageData,
    ExecutionReport,
    PerformanceMetrics,
    ReportFormat,
    TestResult,
    TestStatus,
)
from prism.test_execution_engine.engine import (
    PytestExecutor,
    JestExecutor,
    ReportGenerator,
    TestExecutor,
)


class TestTestStatus:
    def test_test_status_values(self):
        assert TestStatus.PASSED.value == "passed"
        assert TestStatus.FAILED.value == "failed"
        assert TestStatus.SKIPPED.value == "skipped"
        assert TestStatus.ERROR.value == "error"
        assert TestStatus.TIMEOUT.value == "timeout"


class TestPerformanceMetrics:
    def test_metrics_creation(self):
        metrics = PerformanceMetrics(duration_ms=1500.0)
        assert metrics.duration_ms == 1500.0
        assert metrics.memory_mb == 0.0
        assert metrics.cpu_percent == 0.0

    def test_metrics_with_times(self):
        start = datetime.now()
        metrics = PerformanceMetrics(duration_ms=1000.0, start_time=start, end_time=start)
        assert metrics.elapsed_seconds() >= 0.0

    def test_metrics_elapsed_seconds(self):
        metrics = PerformanceMetrics(duration_ms=2500.0)
        assert metrics.elapsed_seconds() == 2.5


class TestCoverageData:
    def test_coverage_creation(self):
        coverage = CoverageData()
        assert coverage.statement_coverage == 0.0
        assert coverage.branch_coverage == 0.0
        assert coverage.function_coverage == 0.0

    def test_coverage_with_values(self):
        coverage = CoverageData(
            statement_coverage=85.5,
            branch_coverage=80.0,
            function_coverage=90.0,
            line_coverage=88.0,
            coverage_percentage=85.6,
        )
        assert coverage.statement_coverage == 85.5
        assert coverage.branch_coverage == 80.0
        assert coverage.coverage_percentage == 85.6

    def test_coverage_with_lines(self):
        coverage = CoverageData(
            covered_lines=[1, 2, 3, 4, 5],
            uncovered_lines=[6, 7],
        )
        assert len(coverage.covered_lines) == 5
        assert len(coverage.uncovered_lines) == 2


class TestTestResult:
    def test_test_result_passed(self):
        result = TestResult(test_name="test_login", status=TestStatus.PASSED)
        assert result.test_name == "test_login"
        assert result.is_passed()
        assert not result.is_failed()

    def test_test_result_failed(self):
        result = TestResult(
            test_name="test_logout",
            status=TestStatus.FAILED,
            error_message="AssertionError: Expected True",
            assertions_failed=1,
        )
        assert result.is_failed()
        assert result.error_message == "AssertionError: Expected True"

    def test_test_result_with_assertions(self):
        result = TestResult(
            test_name="test_form",
            status=TestStatus.PASSED,
            assertions_passed=5,
            assertions_failed=0,
        )
        assert result.total_assertions() == 5

    def test_test_result_with_tags(self):
        result = TestResult(
            test_name="test_integration",
            status=TestStatus.PASSED,
            tags=["integration", "slow", "critical"],
        )
        assert len(result.tags) == 3
        assert "integration" in result.tags

    def test_test_result_with_metadata(self):
        result = TestResult(
            test_name="test_api",
            status=TestStatus.PASSED,
            metadata={"endpoint": "/api/users", "method": "GET"},
        )
        assert result.metadata["endpoint"] == "/api/users"


class TestExecutionReport:
    def test_report_creation(self):
        report = ExecutionReport(suite_name="Integration Tests")
        assert report.suite_name == "Integration Tests"
        assert report.total_tests == 0
        assert report.passed_tests == 0

    def test_report_add_result(self):
        report = ExecutionReport(suite_name="Tests")
        result = TestResult(test_name="test_1", status=TestStatus.PASSED)
        report.add_test_result(result)

        assert report.total_tests == 1
        assert report.passed_tests == 1

    def test_report_multiple_results(self):
        report = ExecutionReport(suite_name="Tests")
        for i in range(5):
            result = TestResult(
                test_name=f"test_{i}",
                status=TestStatus.PASSED,
            )
            report.add_test_result(result)

        for i in range(2):
            result = TestResult(
                test_name=f"test_failed_{i}",
                status=TestStatus.FAILED,
            )
            report.add_test_result(result)

        assert report.total_tests == 7
        assert report.passed_tests == 5
        assert report.failed_tests == 2
        assert report.success_rate == pytest.approx(71.42, rel=1e-1)

    def test_report_with_skipped(self):
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.SKIPPED))

        assert report.total_tests == 2
        assert report.skipped_tests == 1

    def test_report_with_errors(self):
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.ERROR))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.TIMEOUT))

        assert report.error_tests == 1
        assert report.timeout_tests == 1

    def test_report_get_failed_tests(self):
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.FAILED))
        report.add_test_result(TestResult(test_name="test_3", status=TestStatus.FAILED))

        failed = report.get_failed_tests()
        assert len(failed) == 2
        assert all(r.status == TestStatus.FAILED for r in failed)

    def test_report_get_passed_tests(self):
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_3", status=TestStatus.FAILED))

        passed = report.get_passed_tests()
        assert len(passed) == 2
        assert all(r.status == TestStatus.PASSED for r in passed)

    def test_report_summary(self):
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_3", status=TestStatus.FAILED))

        summary = report.summary()
        assert "Tests: 3" in summary
        assert "✓ 2" in summary
        assert "✗ 1" in summary

    def test_report_with_coverage(self):
        report = ExecutionReport(suite_name="Tests")
        coverage = CoverageData(statement_coverage=85.0, branch_coverage=80.0)
        report.coverage_data = coverage

        assert report.coverage_data.statement_coverage == 85.0

    def test_report_with_performance(self):
        report = ExecutionReport(suite_name="Tests")
        metrics = PerformanceMetrics(duration_ms=5000.0)
        report.performance_metrics = metrics

        assert report.performance_metrics.duration_ms == 5000.0


class TestPytestExecutor:
    def test_executor_creation(self):
        executor = PytestExecutor(timeout_seconds=60)
        assert executor.timeout_seconds == 60

    def test_parse_pytest_output(self):
        executor = PytestExecutor()
        stdout = "test_login PASSED\ntest_logout FAILED\ntest_register SKIPPED"
        stderr = ""

        results = executor._parse_pytest_output(stdout, stderr)
        assert len(results) > 0
        assert any(r.status == TestStatus.PASSED for r in results)


class TestJestExecutor:
    def test_executor_creation(self):
        executor = JestExecutor(timeout_seconds=60)
        assert executor.timeout_seconds == 60

    def test_parse_jest_output(self):
        executor = JestExecutor()
        stdout = json.dumps(
            {
                "testResults": [
                    {
                        "assertionResults": [
                            {
                                "title": "test 1",
                                "status": "passed",
                                "duration": 100,
                            }
                        ]
                    }
                ]
            }
        )
        stderr = ""

        results = executor._parse_jest_output(stdout, stderr)
        assert len(results) > 0


class TestReportGenerator:
    def test_generator_creation(self):
        generator = ReportGenerator()
        assert generator is not None

    def test_generate_json_report(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))

        json_report = generator.generate_json_report(report)
        data = json.loads(json_report)

        assert data["suite_name"] == "Tests"
        assert data["total_tests"] == 1
        assert data["passed"] == 1

    def test_generate_html_report(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.FAILED))

        html_report = generator.generate_html_report(report)

        assert "<!DOCTYPE html>" in html_report
        assert "Tests" in html_report
        assert "PASSED" in html_report
        assert "FAILED" in html_report

    def test_generate_markdown_report(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))
        report.add_test_result(TestResult(test_name="test_2", status=TestStatus.FAILED))

        md_report = generator.generate_markdown_report(report)

        assert "# Test Execution Report" in md_report
        assert "## Summary" in md_report
        assert "test_1" in md_report
        assert "test_2" in md_report

    def test_generate_report_json(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))

        json_report = generator.generate_report(report, ReportFormat.JSON)
        assert isinstance(json_report, str)
        json.loads(json_report)

    def test_generate_report_html(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))

        html_report = generator.generate_report(report, ReportFormat.HTML)
        assert "<!DOCTYPE html>" in html_report

    def test_generate_report_markdown(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")
        report.add_test_result(TestResult(test_name="test_1", status=TestStatus.PASSED))

        md_report = generator.generate_report(report, ReportFormat.MARKDOWN)
        assert "# Test Execution Report" in md_report

    def test_unsupported_format(self):
        generator = ReportGenerator()
        report = ExecutionReport(suite_name="Tests")

        with pytest.raises(ValueError):
            generator.generate_report(report, "unsupported")


class TestTestExecutor:
    def test_executor_creation(self):
        executor = TestExecutor(timeout_seconds=60)
        assert executor is not None
        assert executor.pytest_executor is not None
        assert executor.jest_executor is not None

    def test_executor_has_report_generator(self):
        executor = TestExecutor()
        assert executor.report_generator is not None


class TestComplexScenarios:
    def test_full_test_execution_scenario(self):
        report = ExecutionReport(suite_name="Integration Tests")

        for i in range(10):
            if i < 8:
                status = TestStatus.PASSED
            else:
                status = TestStatus.FAILED

            result = TestResult(
                test_name=f"test_scenario_{i}",
                status=status,
                duration_ms=100.0 + i * 10,
                assertions_passed=5 if status == TestStatus.PASSED else 4,
                assertions_failed=0 if status == TestStatus.PASSED else 1,
            )
            report.add_test_result(result)

        assert report.total_tests == 10
        assert report.passed_tests == 8
        assert report.failed_tests == 2
        assert report.success_rate == 80.0

    def test_coverage_reporting(self):
        report = ExecutionReport(suite_name="Tests")

        for i in range(5):
            report.add_test_result(TestResult(test_name=f"test_{i}", status=TestStatus.PASSED))

        coverage = CoverageData(
            statement_coverage=92.5,
            branch_coverage=88.0,
            function_coverage=95.0,
            line_coverage=91.5,
            covered_lines=list(range(1, 50)),
            uncovered_lines=[51, 52, 53, 54, 55],
        )
        report.coverage_data = coverage

        generator = ReportGenerator()
        md_report = generator.generate_markdown_report(report)

        assert "## Coverage" in md_report
        assert "92.5%" in md_report or "92" in md_report

    def test_performance_metrics_reporting(self):
        report = ExecutionReport(suite_name="Tests", execution_time_ms=5250.5)

        for i in range(3):
            report.add_test_result(TestResult(test_name=f"test_{i}", status=TestStatus.PASSED, duration_ms=1000.0))

        generator = ReportGenerator()
        md_report = generator.generate_markdown_report(report)

        assert "5250.5" in md_report or "Execution Time" in md_report

    def test_failed_tests_details_in_report(self):
        report = ExecutionReport(suite_name="Tests")

        report.add_test_result(TestResult(test_name="test_pass", status=TestStatus.PASSED))
        report.add_test_result(
            TestResult(
                test_name="test_fail_1",
                status=TestStatus.FAILED,
                error_message="AssertionError: Expected 'Success' but got 'Error'",
            )
        )
        report.add_test_result(
            TestResult(
                test_name="test_fail_2",
                status=TestStatus.FAILED,
                error_message="TimeoutError: Element not found",
            )
        )

        generator = ReportGenerator()
        md_report = generator.generate_markdown_report(report)

        assert "## Failed Tests" in md_report
        assert "test_fail_1" in md_report
        assert "test_fail_2" in md_report

    def test_mixed_status_report(self):
        report = ExecutionReport(suite_name="Mixed Tests")

        statuses = [
            TestStatus.PASSED,
            TestStatus.PASSED,
            TestStatus.FAILED,
            TestStatus.SKIPPED,
            TestStatus.ERROR,
            TestStatus.TIMEOUT,
        ]

        for i, status in enumerate(statuses):
            report.add_test_result(TestResult(test_name=f"test_{i}", status=status))

        assert report.total_tests == 6
        assert report.passed_tests == 2
        assert report.failed_tests == 1
        assert report.skipped_tests == 1
        assert report.error_tests == 1
        assert report.timeout_tests == 1

        summary = report.summary()
        assert all(x in summary for x in ["Tests: 6", "✓ 2", "✗ 1"])
