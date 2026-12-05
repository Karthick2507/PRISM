"""Orchestrate test self-healing workflow."""
import logging
from typing import Optional, Dict, List, Callable, Any
from dataclasses import dataclass

from prism.self_healer.failure_detector import FailureDetector, TestFailure
from prism.self_healer.locator_finder import LocatorFinder, LocatorCandidate
from prism.self_healer.patcher import CodePatcher, PatchResult

logger = logging.getLogger(__name__)


@dataclass
class HealingResult:
    """Result of healing attempt."""
    failure: TestFailure
    healed: bool
    attempts: int
    patches_applied: List[PatchResult]
    rerun_result: Optional[Any] = None


class HealingOrchestrator:
    """Orchestrate complete self-healing workflow."""

    def __init__(
        self,
        registry=None,
        ranker=None,
        rerun_callback: Optional[Callable] = None
    ):
        """Initialize healing orchestrator.

        Args:
            registry: Optional LocatorRegistry instance
            ranker: Optional LocatorRanker for ML ranking
            rerun_callback: Optional callback to rerun tests
        """
        self.detector = FailureDetector()
        self.finder = LocatorFinder(registry=registry, ranker=ranker)
        self.patcher = CodePatcher()
        self.rerun_callback = rerun_callback
        self.healing_results: List[HealingResult] = []

    def heal_failure(
        self,
        failure: TestFailure,
        max_attempts: int = 3,
        rerun_on_patch: bool = True
    ) -> HealingResult:
        """Attempt to heal a single test failure.

        Args:
            failure: TestFailure to heal
            max_attempts: Maximum healing attempts
            rerun_on_patch: Whether to rerun test after patch

        Returns:
            HealingResult with outcome
        """
        logger.info(f"Starting healing for {failure.test_name}")

        patches_applied = []
        healed = False
        attempt = 0
        rerun_result = None

        # Only heal if locator-related
        if not failure.locator_type or not failure.locator_value:
            logger.warning(f"Cannot heal {failure.test_name}: no locator info")
            result = HealingResult(
                failure=failure,
                healed=False,
                attempts=0,
                patches_applied=[]
            )
            self.healing_results.append(result)
            return result

        # Try alternatives
        while attempt < max_attempts and not healed:
            attempt += 1
            logger.info(f"Healing attempt {attempt}/{max_attempts} for {failure.test_name}")

            # Find alternatives
            alternatives = self.finder.find_alternatives(
                failure.locator_type,
                failure.locator_value,
                limit=3
            )

            if not alternatives:
                logger.warning(f"No alternatives found for {failure.test_name}")
                break

            # Try each alternative
            for alternative in alternatives:
                logger.info(f"Trying alternative: {alternative.locator_type}:{alternative.locator_value}")

                # Apply patch
                patch_result = self.patcher.patch_file(
                    failure.file_path,
                    failure.line_number,
                    failure.locator_type,
                    failure.locator_value,
                    alternative.locator_type,
                    alternative.locator_value
                )

                patches_applied.append(patch_result)

                if not patch_result.success:
                    logger.warning(f"Patch failed: {patch_result.error_message}")
                    continue

                # Rerun test if callback provided
                if rerun_on_patch and self.rerun_callback:
                    try:
                        rerun_result = self.rerun_callback(failure.file_path, failure.test_name)

                        if rerun_result and rerun_result.get("success"):
                            logger.info(f"Test passed after healing: {failure.test_name}")
                            healed = True
                            break
                        else:
                            logger.warning(f"Test still failing after patch: {failure.test_name}")
                            # Revert patch and try next alternative
                            self._revert_patch(patch_result)

                    except Exception as e:
                        logger.error(f"Error during test rerun: {e}")
                        self._revert_patch(patch_result)
                else:
                    # No rerun - consider patch successful if it was applied
                    healed = True
                    break

        # Mark failure as healed/not healed
        self.detector.mark_healed(failure, healed)

        result = HealingResult(
            failure=failure,
            healed=healed,
            attempts=attempt,
            patches_applied=patches_applied,
            rerun_result=rerun_result
        )

        self.healing_results.append(result)
        logger.info(f"Healing for {failure.test_name}: {'SUCCESS' if healed else 'FAILED'}")

        return result

    def heal_failures(
        self,
        failures: List[TestFailure],
        max_attempts: int = 3,
        rerun_on_patch: bool = True
    ) -> List[HealingResult]:
        """Heal multiple test failures.

        Args:
            failures: List of TestFailure objects
            max_attempts: Maximum healing attempts per failure
            rerun_on_patch: Whether to rerun tests after patches

        Returns:
            List of HealingResult objects
        """
        logger.info(f"Starting healing for {len(failures)} failures")

        results = []
        healable = [f for f in failures if f.reason.value in [
            "element_not_found",
            "element_not_visible",
            "timeout"
        ]]

        logger.info(f"Healable failures: {len(healable)}")

        for failure in healable:
            result = self.heal_failure(failure, max_attempts, rerun_on_patch)
            results.append(result)

        return results

    def _revert_patch(self, patch_result: PatchResult):
        """Revert a patch (restore original locator).

        Args:
            patch_result: PatchResult to revert
        """
        try:
            # Read file
            with open(patch_result.file_path, 'r') as f:
                lines = f.readlines()

            # Get line to revert
            line_idx = patch_result.line_number - 1
            if line_idx >= len(lines):
                return

            # Swap new and original locators
            line = lines[line_idx]
            new_line = line.replace(
                patch_result.new_locator,
                patch_result.original_locator
            )

            if line != new_line:
                lines[line_idx] = new_line

                # Write file
                with open(patch_result.file_path, 'w') as f:
                    f.writelines(lines)

                logger.info(f"Reverted patch: {patch_result.file_path}:{patch_result.line_number}")

        except Exception as e:
            logger.error(f"Failed to revert patch: {e}")

    def register_rerun_callback(self, callback: Callable):
        """Register callback for test rerun.

        Args:
            callback: Function that reruns a test
        """
        self.rerun_callback = callback
        logger.info("Registered rerun callback")

    def get_healing_summary(self) -> Dict:
        """Get summary of healing results.

        Returns:
            Summary dictionary
        """
        healed = sum(1 for r in self.healing_results if r.healed)
        total = len(self.healing_results)

        # Group by reason
        by_reason = {}
        for result in self.healing_results:
            reason = result.failure.reason.value
            by_reason[reason] = by_reason.get(reason, 0) + 1

        return {
            "total_failures_processed": total,
            "healed": healed,
            "not_healed": total - healed,
            "healing_rate": healed / total if total > 0 else 0,
            "failures_by_reason": by_reason,
            "total_patches_applied": sum(len(r.patches_applied) for r in self.healing_results),
        }

    def print_healing_summary(self):
        """Print healing summary."""
        summary = self.get_healing_summary()

        print("\n" + "=" * 80)
        print("SELF-HEALING SUMMARY")
        print("=" * 80)

        print(f"\nTotal Failures Processed: {summary['total_failures_processed']}")
        print(f"Healed: {summary['healed']}")
        print(f"Not Healed: {summary['not_healed']}")
        print(f"Healing Rate: {summary['healing_rate']:.1%}")

        print(f"\nTotal Patches Applied: {summary['total_patches_applied']}")

        print("\nFailures by Reason:")
        for reason, count in summary['failures_by_reason'].items():
            print(f"  {reason}: {count}")

        print("\nDetailed Results:")
        for i, result in enumerate(self.healing_results, 1):
            status = "✓ HEALED" if result.healed else "✗ FAILED"
            print(f"\n{i}. {result.failure.test_name} - {status}")
            print(f"   Attempts: {result.attempts}")
            print(f"   Patches: {len(result.patches_applied)}")
            print(f"   Reason: {result.failure.reason.value}")

        print("=" * 80)
