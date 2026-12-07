import json
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .models import (
    CoverageData,
    ExecutionReport,
    PerformanceMetrics,
    ReportFormat,
    TestResult,
    TestStatus,
)


class PytestExecutor:
    def __init__(self, timeout_seconds: int = 300):
        self.timeout_seconds = timeout_seconds

    def run_tests(self, test_path: str) -> Tuple[List[TestResult], Dict[str, any]]:
        start_time = time.time()
        results = []

        try:
            cmd = [
                "python",
                "-m",
                "pytest",
                test_path,
                "-v",
                "--tb=short",
                "--json-report",
                "--json-report-file=/tmp/report.json",
            ]
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )

            results = self._parse_pytest_output(process.stdout, process.stderr)
            duration_ms = (time.time() - start_time) * 1000
            metadata = {"exit_code": process.returncode, "duration_ms": duration_ms}

        except subprocess.TimeoutExpired:
            results = [
                TestResult(
                    test_name="TIMEOUT",
                    status=TestStatus.TIMEOUT,
                    error_message=f"Test execution exceeded {self.timeout_seconds}s",
                )
            ]
            metadata = {"timeout": True}

        return results, metadata

    def _parse_pytest_output(self, stdout: str, stderr: str) -> List[TestResult]:
        results = []
        for line in stdout.split("\n"):
            if "PASSED" in line:
                test_name = line.split("::")[1].split(" ")[0] if "::" in line else "unknown"
                results.append(
                    TestResult(
                        test_name=test_name,
                        status=TestStatus.PASSED,
                        duration_ms=0.0,
                    )
                )
            elif "FAILED" in line:
                test_name = line.split("::")[1].split(" ")[0] if "::" in line else "unknown"
                results.append(
                    TestResult(
                        test_name=test_name,
                        status=TestStatus.FAILED,
                        error_message="Test assertion failed",
                    )
                )
            elif "ERROR" in line:
                test_name = line.split("::")[1].split(" ")[0] if "::" in line else "unknown"
                results.append(
                    TestResult(
                        test_name=test_name,
                        status=TestStatus.ERROR,
                        error_message="Test execution error",
                    )
                )
            elif "SKIPPED" in line:
                test_name = line.split("::")[1].split(" ")[0] if "::" in line else "unknown"
                results.append(
                    TestResult(
                        test_name=test_name,
                        status=TestStatus.SKIPPED,
                    )
                )

        if stderr and not results:
            results.append(
                TestResult(
                    test_name="ERROR",
                    status=TestStatus.ERROR,
                    error_message=stderr,
                )
            )

        return results


class JestExecutor:
    def __init__(self, timeout_seconds: int = 300):
        self.timeout_seconds = timeout_seconds

    def run_tests(self, test_path: str) -> Tuple[List[TestResult], Dict[str, any]]:
        start_time = time.time()
        results = []

        try:
            cmd = [
                "jest",
                test_path,
                "--json",
                "--coverage",
            ]
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )

            results = self._parse_jest_output(process.stdout, process.stderr)
            duration_ms = (time.time() - start_time) * 1000
            metadata = {"exit_code": process.returncode, "duration_ms": duration_ms}

        except subprocess.TimeoutExpired:
            results = [
                TestResult(
                    test_name="TIMEOUT",
                    status=TestStatus.TIMEOUT,
                    error_message=f"Test execution exceeded {self.timeout_seconds}s",
                )
            ]
            metadata = {"timeout": True}

        return results, metadata

    def _parse_jest_output(self, stdout: str, stderr: str) -> List[TestResult]:
        results = []
        try:
            data = json.loads(stdout)
            for test_result in data.get("testResults", []):
                for assertion in test_result.get("assertionResults", []):
                    status = TestStatus.PASSED
                    if assertion.get("status") == "failed":
                        status = TestStatus.FAILED
                    elif assertion.get("status") == "skipped":
                        status = TestStatus.SKIPPED
                    elif assertion.get("status") == "pending":
                        status = TestStatus.SKIPPED

                    results.append(
                        TestResult(
                            test_name=assertion.get("title", "unknown"),
                            status=status,
                            duration_ms=assertion.get("duration", 0),
                            error_message=assertion.get("failureMessages", [{}])[0] if assertion.get("failureMessages") else None,
                        )
                    )
        except json.JSONDecodeError:
            if stderr:
                results.append(
                    TestResult(
                        test_name="ERROR",
                        status=TestStatus.ERROR,
                        error_message=stderr,
                    )
                )

        return results


class ReportGenerator:
    def __init__(self):
        pass

    def generate_json_report(self, report: ExecutionReport) -> str:
        data = {
            "suite_name": report.suite_name,
            "total_tests": report.total_tests,
            "passed": report.passed_tests,
            "failed": report.failed_tests,
            "skipped": report.skipped_tests,
            "errors": report.error_tests,
            "timeouts": report.timeout_tests,
            "success_rate": report.success_rate,
            "execution_time_ms": report.execution_time_ms,
            "timestamp": report.timestamp.isoformat(),
            "test_results": [
                {
                    "name": result.test_name,
                    "status": result.status.value,
                    "duration_ms": result.duration_ms,
                    "error": result.error_message,
                }
                for result in report.test_results
            ],
        }
        return json.dumps(data, indent=2)

    def generate_html_report(self, report: ExecutionReport) -> str:
        lines = []
        lines.append("<!DOCTYPE html>")
        lines.append("<html>")
        lines.append("<head>")
        lines.append("<title>Test Execution Report</title>")
        lines.append("<style>")
        lines.append("body { font-family: Arial, sans-serif; margin: 20px; }")
        lines.append("h1 { color: #333; }")
        lines.append(".summary { background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0; }")
        lines.append(".passed { color: green; }")
        lines.append(".failed { color: red; }")
        lines.append(".skipped { color: orange; }")
        lines.append("table { border-collapse: collapse; width: 100%; margin: 20px 0; }")
        lines.append("th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }")
        lines.append("th { background-color: #4CAF50; color: white; }")
        lines.append("tr:nth-child(even) { background-color: #f9f9f9; }")
        lines.append(".progress-bar { width: 100%; height: 25px; background: #ddd; border-radius: 5px; }")
        lines.append(".progress-fill { height: 100%; background: green; border-radius: 5px; }")
        lines.append("</style>")
        lines.append("</head>")
        lines.append("<body>")

        lines.append(f"<h1>Test Execution Report: {report.suite_name}</h1>")
        lines.append(f"<p>Generated: {report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</p>")

        lines.append("<div class='summary'>")
        lines.append(f"<h2>Summary</h2>")
        lines.append(f"<p><strong>Total Tests:</strong> {report.total_tests}</p>")
        lines.append(f"<p><span class='passed'><strong>Passed:</strong> {report.passed_tests}</span></p>")
        lines.append(f"<p><span class='failed'><strong>Failed:</strong> {report.failed_tests}</span></p>")
        lines.append(f"<p><span class='skipped'><strong>Skipped:</strong> {report.skipped_tests}</span></p>")
        lines.append(f"<p><strong>Success Rate:</strong> {report.success_rate:.1f}%</p>")
        lines.append(f"<p><strong>Execution Time:</strong> {report.execution_time_ms:.2f}ms</p>")

        progress_percent = report.success_rate
        lines.append("<div class='progress-bar'>")
        lines.append(f"<div class='progress-fill' style='width: {progress_percent}%'></div>")
        lines.append("</div>")
        lines.append("</div>")

        lines.append("<h2>Test Results</h2>")
        lines.append("<table>")
        lines.append("<tr><th>Test Name</th><th>Status</th><th>Duration (ms)</th><th>Error</th></tr>")

        for result in report.test_results:
            status_class = result.status.value
            lines.append(f"<tr>")
            lines.append(f"<td>{result.test_name}</td>")
            lines.append(f"<td><span class='{status_class}'>{result.status.value.upper()}</span></td>")
            lines.append(f"<td>{result.duration_ms:.2f}</td>")
            lines.append(f"<td>{result.error_message or '-'}</td>")
            lines.append(f"</tr>")

        lines.append("</table>")
        lines.append("</body>")
        lines.append("</html>")

        return "\n".join(lines)

    def generate_markdown_report(self, report: ExecutionReport) -> str:
        lines = []
        lines.append(f"# Test Execution Report: {report.suite_name}")
        lines.append("")
        lines.append(f"**Generated:** {report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        lines.append("## Summary")
        lines.append("")
        lines.append(f"- **Total Tests:** {report.total_tests}")
        lines.append(f"- **Passed:** {report.passed_tests} ✓")
        lines.append(f"- **Failed:** {report.failed_tests} ✗")
        lines.append(f"- **Skipped:** {report.skipped_tests} ⊘")
        lines.append(f"- **Errors:** {report.error_tests} ⚠")
        lines.append(f"- **Success Rate:** {report.success_rate:.1f}%")
        lines.append(f"- **Execution Time:** {report.execution_time_ms:.2f}ms")
        lines.append("")

        if report.coverage_data:
            lines.append("## Coverage")
            lines.append("")
            lines.append(f"- **Statement Coverage:** {report.coverage_data.statement_coverage:.1f}%")
            lines.append(f"- **Branch Coverage:** {report.coverage_data.branch_coverage:.1f}%")
            lines.append(f"- **Function Coverage:** {report.coverage_data.function_coverage:.1f}%")
            lines.append(f"- **Line Coverage:** {report.coverage_data.line_coverage:.1f}%")
            lines.append("")

        if report.failed_tests > 0:
            lines.append("## Failed Tests")
            lines.append("")
            for result in report.get_failed_tests():
                lines.append(f"### {result.test_name}")
                lines.append(f"**Status:** {result.status.value}")
                lines.append(f"**Duration:** {result.duration_ms:.2f}ms")
                if result.error_message:
                    lines.append(f"**Error:** {result.error_message}")
                lines.append("")

        lines.append("## All Test Results")
        lines.append("")
        lines.append("| Test Name | Status | Duration (ms) |")
        lines.append("|-----------|--------|---------------|")

        for result in report.test_results:
            lines.append(f"| {result.test_name} | {result.status.value.upper()} | {result.duration_ms:.2f} |")

        lines.append("")
        return "\n".join(lines)

    def generate_report(self, report: ExecutionReport, format: ReportFormat) -> str:
        if format == ReportFormat.JSON:
            return self.generate_json_report(report)
        elif format == ReportFormat.HTML:
            return self.generate_html_report(report)
        elif format == ReportFormat.MARKDOWN:
            return self.generate_markdown_report(report)
        else:
            raise ValueError(f"Unsupported report format: {format}")


class TestExecutor:
    def __init__(self, timeout_seconds: int = 300):
        self.timeout_seconds = timeout_seconds
        self.pytest_executor = PytestExecutor(timeout_seconds)
        self.jest_executor = JestExecutor(timeout_seconds)
        self.report_generator = ReportGenerator()

    def run_python_tests(self, test_path: str, suite_name: str = "Python Tests") -> ExecutionReport:
        start_time = time.time()
        results, metadata = self.pytest_executor.run_tests(test_path)
        duration_ms = (time.time() - start_time) * 1000

        report = ExecutionReport(
            suite_name=suite_name,
            execution_time_ms=duration_ms,
            environment={"language": "python", "tool": "pytest"},
        )

        for result in results:
            report.add_test_result(result)

        return report

    def run_typescript_tests(self, test_path: str, suite_name: str = "TypeScript Tests") -> ExecutionReport:
        start_time = time.time()
        results, metadata = self.jest_executor.run_tests(test_path)
        duration_ms = (time.time() - start_time) * 1000

        report = ExecutionReport(
            suite_name=suite_name,
            execution_time_ms=duration_ms,
            environment={"language": "typescript", "tool": "jest"},
        )

        for result in results:
            report.add_test_result(result)

        return report

    def generate_report(self, report: ExecutionReport, format: ReportFormat = ReportFormat.MARKDOWN) -> str:
        return self.report_generator.generate_report(report, format)

    def save_report(self, report: ExecutionReport, output_path: str, format: ReportFormat = ReportFormat.MARKDOWN) -> None:
        content = self.generate_report(report, format)
        Path(output_path).write_text(content)

    def add_coverage_data(self, report: ExecutionReport, coverage_data: CoverageData) -> None:
        report.coverage_data = coverage_data
