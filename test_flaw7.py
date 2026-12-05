#!/usr/bin/env python3
"""Test FLAW #7: Self-Healing Orchestrator"""

from prism.self_healer import FailureDetector, LocatorFinder, CodePatcher, HealingOrchestrator
from prism.self_healer.failure_detector import FailureReason


def test_failure_detector():
    """Test failure detection and classification."""
    print("\n" + "=" * 80)
    print("TEST: Failure Detector")
    print("=" * 80)

    detector = FailureDetector()

    # Test failure 1: Element not found
    failure1 = detector.analyze_error(
        test_name="test_login_button",
        file_path="tests/test_login.py",
        line_number=42,
        error_message="NoSuchElementException: element not found with xpath='//button[@id=login]'",
        stack_trace="at Page.locator (page.js:123)"
    )

    print(f"\nFailure 1: {failure1.test_name}")
    print(f"  Reason: {failure1.reason.value}")
    print(f"  Locator: {failure1.locator_type}:{failure1.locator_value}")
    assert failure1.reason == FailureReason.ELEMENT_NOT_FOUND

    # Test failure 2: Timeout
    failure2 = detector.analyze_error(
        test_name="test_page_load",
        file_path="tests/test_load.py",
        line_number=15,
        error_message="TimeoutError: Waiting for locator failed after 5000ms"
    )

    print(f"\nFailure 2: {failure2.test_name}")
    print(f"  Reason: {failure2.reason.value}")
    assert failure2.reason == FailureReason.TIMEOUT

    # Test failure 3: Element not visible
    failure3 = detector.analyze_error(
        test_name="test_modal",
        file_path="tests/test_modal.py",
        line_number=58,
        error_message="Element is not visible"
    )

    print(f"\nFailure 3: {failure3.test_name}")
    print(f"  Reason: {failure3.reason.value}")
    assert failure3.reason == FailureReason.ELEMENT_NOT_VISIBLE

    # Test healable failures
    healable = detector.get_healable_failures()
    print(f"\nHealable failures: {len(healable)}")
    assert len(healable) == 3

    # Test summary
    detector.print_summary()
    summary = detector.get_summary()
    assert summary['total_failures'] == 3
    assert summary['healable_failures'] == 3

    print("✓ Failure Detector tests passed")


def test_locator_finder():
    """Test alternative locator finding."""
    print("\n" + "=" * 80)
    print("TEST: Locator Finder")
    print("=" * 80)

    finder = LocatorFinder()

    # Test finding alternatives (without registry, should return empty)
    alternatives = finder.find_alternatives(
        original_locator_type="xpath",
        original_locator_value="//button[@id='login']",
        limit=5
    )

    print(f"\nAlternatives found (no registry): {len(alternatives)}")
    # Without registry, should return empty list
    assert len(alternatives) == 0

    # Test cache clearing
    finder.clear_cache()
    print("Cache cleared successfully")

    print("✓ Locator Finder tests passed")


def test_code_patcher():
    """Test code patching functionality."""
    print("\n" + "=" * 80)
    print("TEST: Code Patcher")
    print("=" * 80)

    patcher = CodePatcher()

    # Test language detection
    assert patcher._detect_language("test.py") == "python"
    assert patcher._detect_language("test.ts") == "typescript"
    assert patcher._detect_language("test.js") == "javascript"
    assert patcher._detect_language("test.java") == "java"
    assert patcher._detect_language("test.cs") == "csharp"

    print("\nLanguage detection: ✓")

    # Test line patching - Python
    original_line = "    page.locator('#login-btn').click()\n"
    new_line = patcher._patch_line(
        original_line,
        original_type="id",
        original_value="#login-btn",
        new_type="id",
        new_value="#submit-button",
        language="python"
    )

    print(f"\nPython patch:")
    print(f"  Original: {original_line.strip()}")
    print(f"  Patched:  {new_line.strip() if new_line else 'FAILED'}")
    assert new_line is not None
    assert "#submit-button" in new_line

    # Test line patching - TypeScript
    original_line = "    await page.locator('.modal-btn').click();\n"
    new_line = patcher._patch_line(
        original_line,
        original_type="css",
        original_value=".modal-btn",
        new_type="css",
        new_value=".dialog-confirm",
        language="typescript"
    )

    print(f"\nTypeScript patch:")
    print(f"  Original: {original_line.strip()}")
    print(f"  Patched:  {new_line.strip() if new_line else 'FAILED'}")
    assert new_line is not None
    assert ".dialog-confirm" in new_line

    # Test summary
    summary = patcher.get_patch_summary()
    print(f"\nPatch summary: total={summary['total_patches']}")
    assert summary['total_patches'] == 0  # No actual patches applied yet

    print("✓ Code Patcher tests passed")


def test_healing_orchestrator():
    """Test healing orchestrator."""
    print("\n" + "=" * 80)
    print("TEST: Healing Orchestrator")
    print("=" * 80)

    orchestrator = HealingOrchestrator()

    # Create test failures
    from prism.self_healer.failure_detector import TestFailure

    failure = TestFailure(
        test_name="test_login",
        file_path="tests/test_login.py",
        line_number=42,
        reason=FailureReason.ELEMENT_NOT_FOUND,
        locator_type="xpath",
        locator_value="//button[@id='login']",
        error_message="Element not found"
    )

    print(f"\nTest failure: {failure.test_name}")
    print(f"  Reason: {failure.reason.value}")
    print(f"  Locator: {failure.locator_type}:{failure.locator_value}")

    # Attempt healing (without registry/alternatives, should fail gracefully)
    result = orchestrator.heal_failure(failure, max_attempts=1, rerun_on_patch=False)

    print(f"\nHealing result:")
    print(f"  Healed: {result.healed}")
    print(f"  Attempts: {result.attempts}")
    print(f"  Patches applied: {len(result.patches_applied)}")

    # Test summary
    orchestrator.print_healing_summary()
    summary = orchestrator.get_healing_summary()

    assert summary['total_failures_processed'] == 1
    assert summary['healing_rate'] >= 0.0

    print("✓ Healing Orchestrator tests passed")


def test_integration():
    """Test integration of all components."""
    print("\n" + "=" * 80)
    print("TEST: Integration")
    print("=" * 80)

    # Create orchestrator with all components
    orchestrator = HealingOrchestrator()

    # Create multiple failures
    failures = [
        orchestrator.detector.analyze_error(
            test_name="test_button_click",
            file_path="tests/ui/test_buttons.py",
            line_number=15,
            error_message="Element not found: button with id 'submit-btn'"
        ),
        orchestrator.detector.analyze_error(
            test_name="test_form_timeout",
            file_path="tests/ui/test_forms.py",
            line_number=42,
            error_message="Timeout: waiting for form submission"
        ),
        orchestrator.detector.analyze_error(
            test_name="test_modal_visibility",
            file_path="tests/ui/test_modals.py",
            line_number=58,
            error_message="Modal not visible"
        ),
    ]

    print(f"\nCreated {len(failures)} test failures")

    # Attempt to heal all
    results = orchestrator.heal_failures(failures, max_attempts=1, rerun_on_patch=False)

    print(f"Healing results: {len(results)}")
    for result in results:
        status = "✓" if result.healed else "✗"
        print(f"  {status} {result.failure.test_name}")

    # Print final summary
    orchestrator.print_healing_summary()

    summary = orchestrator.get_healing_summary()
    assert summary['total_failures_processed'] >= 3

    print("✓ Integration tests passed")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("FLAW #7: SELF-HEALING ORCHESTRATOR TESTS")
    print("=" * 80)

    try:
        test_failure_detector()
        test_locator_finder()
        test_code_patcher()
        test_healing_orchestrator()
        test_integration()

        print("\n" + "=" * 80)
        print("✓ ALL TESTS PASSED")
        print("=" * 80)

    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        raise
