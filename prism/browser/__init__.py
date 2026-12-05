"""Browser automation layer - Unified Playwright API."""
from prism.browser.manager import BrowserManager, BrowserPool
from prism.browser.executor import LocatorExecutor
from prism.browser.metrics import PerformanceMetrics

__all__ = ["BrowserManager", "BrowserPool", "LocatorExecutor", "PerformanceMetrics"]
