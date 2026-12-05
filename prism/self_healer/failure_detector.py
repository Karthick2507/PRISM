"""Detect test failures and extract failure information."""
import logging
import re
from dataclasses import dataclass
from typing import Optional, List, Dict
from enum import Enum

logger = logging.getLogger(__name__)


class FailureReason(Enum):
    """Reason for test failure."""
    ELEMENT_NOT_FOUND = "element_not_found"
    ELEMENT_NOT_VISIBLE = "element_not_visible"
    TIMEOUT = "timeout"
    WRONG_CONTENT = "wrong_content"
    NAVIGATION_FAILED = "navigation_failed"
    UNKNOWN = "unknown"


@dataclass
class TestFailure:
    """Information about a test failure."""
    test_name: str
    file_path: str
    line_number: int
    reason: FailureReason
    locator_type: Optional[str] = None
    locator_value: Optional[str] = None
    error_message: str = ""
    stack_trace: str = ""
    is_healed: bool = False


class FailureDetector:
    """Detect and analyze test failures."""

    def __init__(self):
        """Initialize failure detector."""
        self.failures: List[TestFailure] = []

    def analyze_error(
        self,
        test_name: str,
        file_path: str,
        line_number: int,
        error_message: str,
        stack_trace: str = ""
    ) -> Optional[TestFailure]:
        """Analyze error message and extract failure info.

        Args:
            test_name: Name of test that failed
            file_path: Path to test file
            line_number: Line number where failure occurred
            error_message: Error message from test
            stack_trace: Full stack trace

        Returns:
            TestFailure object or None if unrecognized
        """
        reason = self._classify_failure(error_message, stack_trace)
        locator_type, locator_value = self._extract_locator(error_message, stack_trace)

        failure = TestFailure(
            test_name=test_name,
            file_path=file_path,
            line_number=line_number,
            reason=reason,
            locator_type=locator_type,
            locator_value=locator_value,
            error_message=error_message,
            stack_trace=stack_trace
        )

        self.failures.append(failure)
        logger.info(f"Detected failure in {test_name}: {reason.value}")

        return failure

    def _classify_failure(self, error_msg: str, stack_trace: str) -> FailureReason:
        """Classify failure type from error message.

        Args:
            error_msg: Error message
            stack_trace: Stack trace

        Returns:
            FailureReason classification
        """
        combined = f"{error_msg} {stack_trace}".lower()

        # Check for specific failure patterns
        if any(x in combined for x in ["not found", "no element", "nosuchelement"]):
            return FailureReason.ELEMENT_NOT_FOUND

        elif any(x in combined for x in ["not visible", "not displayed", "hidden"]):
            return FailureReason.ELEMENT_NOT_VISIBLE

        elif any(x in combined for x in ["timeout", "timed out", "waiting for"]):
            return FailureReason.TIMEOUT

        elif any(x in combined for x in ["wrong text", "content", "assertion"]):
            return FailureReason.WRONG_CONTENT

        elif any(x in combined for x in ["navigate", "url", "goto"]):
            return FailureReason.NAVIGATION_FAILED

        return FailureReason.UNKNOWN

    def _extract_locator(self, error_msg: str, stack_trace: str) -> tuple:
        """Extract locator information from error.

        Args:
            error_msg: Error message
            stack_trace: Stack trace

        Returns:
            Tuple of (locator_type, locator_value) or (None, None)
        """
        combined = f"{error_msg} {stack_trace}"

        # Try to extract locator value from error
        # Pattern: selector/xpath/css/etc
        patterns = [
            r"selector['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]",
            r"xpath['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]",
            r"css['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]",
            r"['\"]([#.][\w\-]+)['\"]",  # ID or class selector
        ]

        for pattern in patterns:
            match = re.search(pattern, combined, re.IGNORECASE)
            if match:
                locator_value = match.group(1)

                # Guess locator type
                if locator_value.startswith("#"):
                    return ("id", locator_value[1:])
                elif locator_value.startswith("."):
                    return ("css", locator_value)
                elif locator_value.startswith("//"):
                    return ("xpath", locator_value)
                else:
                    return ("css", locator_value)

        return (None, None)

    def get_healable_failures(self) -> List[TestFailure]:
        """Get failures that can potentially be healed.

        Returns:
            List of healable failures
        """
        healable = [
            f for f in self.failures
            if f.reason in [
                FailureReason.ELEMENT_NOT_FOUND,
                FailureReason.ELEMENT_NOT_VISIBLE,
                FailureReason.TIMEOUT
            ]
        ]

        return healable

    def mark_healed(self, failure: TestFailure, success: bool):
        """Mark failure as healed or not.

        Args:
            failure: The failure to mark
            success: Whether healing was successful
        """
        failure.is_healed = success
        logger.info(f"Marked {failure.test_name} as {'healed' if success else 'not healed'}")

    def get_summary(self) -> Dict:
        """Get summary of failures.

        Returns:
            Summary dictionary
        """
        healed = sum(1 for f in self.failures if f.is_healed)
        healable = len(self.get_healable_failures())

        reason_counts = {}
        for failure in self.failures:
            reason_counts[failure.reason.value] = reason_counts.get(failure.reason.value, 0) + 1

        return {
            "total_failures": len(self.failures),
            "healable_failures": healable,
            "healed_failures": healed,
            "failure_reasons": reason_counts,
        }

    def print_summary(self):
        """Print failure summary."""
        summary = self.get_summary()

        print("\n" + "=" * 80)
        print("TEST FAILURE SUMMARY")
        print("=" * 80)

        print(f"\nTotal Failures: {summary['total_failures']}")
        print(f"Healable: {summary['healable_failures']}")
        print(f"Healed: {summary['healed_failures']}")

        print("\nFailure Types:")
        for reason, count in summary['failure_reasons'].items():
            print(f"  {reason}: {count}")

        print("=" * 80)
