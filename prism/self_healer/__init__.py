"""Self-healing module - Detect failures and fix locators."""
from prism.self_healer.failure_detector import FailureDetector, TestFailure
from prism.self_healer.locator_finder import LocatorFinder
from prism.self_healer.patcher import CodePatcher
from prism.self_healer.orchestrator import HealingOrchestrator

__all__ = ["FailureDetector", "TestFailure", "LocatorFinder", "CodePatcher", "HealingOrchestrator"]
