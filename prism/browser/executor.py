"""Locator executor - Find elements and interact with them."""
import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of element interaction."""
    success: bool
    locator_type: str
    locator_value: str
    action: str
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: float = 0.0


class LocatorExecutor:
    """Execute interactions on elements using locators."""

    def __init__(self, page):
        """Initialize executor with page reference.

        Args:
            page: Playwright Page instance
        """
        self.page = page
        self.timeout = 30000  # ms

    async def find_element(self, locator_type: str, locator_value: str):
        """Find element by locator.

        Args:
            locator_type: id, css, xpath, text, etc.
            locator_value: Locator value

        Returns:
            Playwright Locator or None
        """
        try:
            selector = self._build_selector(locator_type, locator_value)
            locator = self.page.locator(selector)

            # Verify element exists
            await locator.first.wait_for(timeout=self.timeout)
            return locator

        except Exception as e:
            logger.debug(f"Element not found: {locator_type}={locator_value} ({e})")
            return None

    async def click(
        self,
        locator_type: str,
        locator_value: str,
        retry_on_fail: bool = False
    ) -> ExecutionResult:
        """Click element.

        Args:
            locator_type: Locator type
            locator_value: Locator value
            retry_on_fail: Retry if click fails

        Returns:
            ExecutionResult
        """
        import time
        start_time = time.time()

        try:
            locator = await self.find_element(locator_type, locator_value)

            if not locator:
                return ExecutionResult(
                    success=False,
                    locator_type=locator_type,
                    locator_value=locator_value,
                    action="click",
                    error="Element not found",
                    execution_time_ms=(time.time() - start_time) * 1000
                )

            await locator.click(timeout=self.timeout)

            return ExecutionResult(
                success=True,
                locator_type=locator_type,
                locator_value=locator_value,
                action="click",
                execution_time_ms=(time.time() - start_time) * 1000
            )

        except Exception as e:
            return ExecutionResult(
                success=False,
                locator_type=locator_type,
                locator_value=locator_value,
                action="click",
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )

    async def fill(
        self,
        locator_type: str,
        locator_value: str,
        text: str
    ) -> ExecutionResult:
        """Fill input field.

        Args:
            locator_type: Locator type
            locator_value: Locator value
            text: Text to fill

        Returns:
            ExecutionResult
        """
        import time
        start_time = time.time()

        try:
            locator = await self.find_element(locator_type, locator_value)

            if not locator:
                return ExecutionResult(
                    success=False,
                    locator_type=locator_type,
                    locator_value=locator_value,
                    action="fill",
                    error="Element not found",
                    execution_time_ms=(time.time() - start_time) * 1000
                )

            await locator.fill(text, timeout=self.timeout)

            return ExecutionResult(
                success=True,
                locator_type=locator_type,
                locator_value=locator_value,
                action="fill",
                result=text,
                execution_time_ms=(time.time() - start_time) * 1000
            )

        except Exception as e:
            return ExecutionResult(
                success=False,
                locator_type=locator_type,
                locator_value=locator_value,
                action="fill",
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )

    async def get_text(self, locator_type: str, locator_value: str) -> ExecutionResult:
        """Get element text.

        Args:
            locator_type: Locator type
            locator_value: Locator value

        Returns:
            ExecutionResult with text content
        """
        import time
        start_time = time.time()

        try:
            locator = await self.find_element(locator_type, locator_value)

            if not locator:
                return ExecutionResult(
                    success=False,
                    locator_type=locator_type,
                    locator_value=locator_value,
                    action="get_text",
                    error="Element not found",
                    execution_time_ms=(time.time() - start_time) * 1000
                )

            text = await locator.text_content(timeout=self.timeout)

            return ExecutionResult(
                success=True,
                locator_type=locator_type,
                locator_value=locator_value,
                action="get_text",
                result=text,
                execution_time_ms=(time.time() - start_time) * 1000
            )

        except Exception as e:
            return ExecutionResult(
                success=False,
                locator_type=locator_type,
                locator_value=locator_value,
                action="get_text",
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )

    async def is_visible(self, locator_type: str, locator_value: str) -> bool:
        """Check if element is visible.

        Args:
            locator_type: Locator type
            locator_value: Locator value

        Returns:
            True if visible, False otherwise
        """
        try:
            locator = await self.find_element(locator_type, locator_value)

            if not locator:
                return False

            return await locator.is_visible(timeout=1000)

        except Exception:
            return False

    async def wait_for_element(
        self,
        locator_type: str,
        locator_value: str,
        timeout: int = 30000
    ) -> bool:
        """Wait for element to appear.

        Args:
            locator_type: Locator type
            locator_value: Locator value
            timeout: Timeout in ms

        Returns:
            True if found, False on timeout
        """
        try:
            locator = await self.find_element(locator_type, locator_value)
            if locator:
                await locator.wait_for(state="visible", timeout=timeout)
                return True
            return False

        except Exception:
            return False

    def _build_selector(self, locator_type: str, locator_value: str) -> str:
        """Build Playwright selector from locator.

        Args:
            locator_type: Type of locator
            locator_value: Locator value

        Returns:
            Playwright selector string
        """
        if locator_type == "id":
            return f"#{locator_value}"
        elif locator_type == "css":
            return locator_value
        elif locator_type == "xpath":
            return f"xpath={locator_value}"
        elif locator_type == "text":
            return f"text={locator_value}"
        elif locator_type == "data-testid":
            return f"[data-testid='{locator_value}']"
        elif locator_type == "aria-label":
            return f"[aria-label='{locator_value}']"
        elif locator_type == "class":
            return f".{locator_value}"
        elif locator_type == "name":
            return f"[name='{locator_value}']"
        else:
            # Fallback to CSS
            return locator_value
