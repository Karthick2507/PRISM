"""Browser manager - Launch, close, and pool Playwright browsers."""
import asyncio
import logging
from typing import Optional, List, Dict
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class BrowserInstance:
    """Represents a browser instance."""
    id: str
    browser_type: str  # chromium, firefox, webkit
    browser: Optional[object] = None
    context: Optional[object] = None
    pages: List[object] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_used_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True

    def mark_used(self):
        """Update last used timestamp."""
        self.last_used_at = datetime.now()


class BrowserManager:
    """Manage single browser instance."""

    def __init__(
        self,
        browser_type: str = "chromium",
        headless: bool = False,
        timeout: int = 30000,
        slow_mo: int = 0,
    ):
        """Initialize browser manager.

        Args:
            browser_type: chromium, firefox, webkit
            headless: Run in headless mode
            timeout: Timeout in milliseconds
            slow_mo: Slow motion delay in ms
        """
        self.browser_type = browser_type
        self.headless = headless
        self.timeout = timeout
        self.slow_mo = slow_mo
        self.browser = None
        self.context = None
        self.pages: List[object] = []

    async def launch(self, **kwargs):
        """Launch browser instance."""
        try:
            from playwright.async_api import async_playwright

            playwright = await async_playwright().start()

            # Get browser factory
            if self.browser_type == "chromium":
                browser_factory = playwright.chromium
            elif self.browser_type == "firefox":
                browser_factory = playwright.firefox
            elif self.browser_type == "webkit":
                browser_factory = playwright.webkit
            else:
                raise ValueError(f"Unsupported browser type: {self.browser_type}")

            # Launch browser
            self.browser = await browser_factory.launch(
                headless=self.headless,
                **kwargs
            )

            # Create context
            self.context = await self.browser.new_context()

            logger.info(f"Browser launched: {self.browser_type}")
            return self.browser

        except Exception as e:
            logger.error(f"Failed to launch browser: {e}")
            raise

    async def close(self):
        """Close browser instance."""
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()

            self.browser = None
            self.context = None
            self.pages = []

            logger.info("Browser closed")

        except Exception as e:
            logger.error(f"Failed to close browser: {e}")

    async def new_page(self):
        """Open new page."""
        if not self.context:
            raise RuntimeError("Browser not launched")

        try:
            page = await self.context.new_page()
            self.pages.append(page)
            logger.debug(f"New page opened (total: {len(self.pages)})")
            return page

        except Exception as e:
            logger.error(f"Failed to open new page: {e}")
            raise

    async def close_page(self, page):
        """Close specific page."""
        try:
            if page in self.pages:
                self.pages.remove(page)
            await page.close()
            logger.debug(f"Page closed (remaining: {len(self.pages)})")

        except Exception as e:
            logger.error(f"Failed to close page: {e}")

    async def close_all_pages(self):
        """Close all pages."""
        try:
            for page in self.pages:
                await page.close()
            self.pages = []
            logger.info("All pages closed")

        except Exception as e:
            logger.error(f"Failed to close all pages: {e}")

    @property
    def is_running(self) -> bool:
        """Check if browser is running."""
        return self.browser is not None


class BrowserPool:
    """Pool of browser instances for parallel execution."""

    def __init__(
        self,
        max_browsers: int = 5,
        browser_type: str = "chromium",
        headless: bool = False,
        timeout: int = 30000,
    ):
        """Initialize browser pool.

        Args:
            max_browsers: Maximum number of parallel browsers
            browser_type: chromium, firefox, webkit
            headless: Run in headless mode
            timeout: Timeout in milliseconds
        """
        self.max_browsers = max_browsers
        self.browser_type = browser_type
        self.headless = headless
        self.timeout = timeout
        self.browsers: Dict[str, BrowserInstance] = {}
        self.available: asyncio.Queue = asyncio.Queue(maxsize=max_browsers)

    async def initialize(self):
        """Initialize browser pool."""
        logger.info(f"Initializing browser pool with {self.max_browsers} browsers")

        for i in range(self.max_browsers):
            browser_id = f"browser_{i}"
            manager = BrowserManager(
                browser_type=self.browser_type,
                headless=self.headless,
                timeout=self.timeout,
            )

            try:
                await manager.launch()
                instance = BrowserInstance(
                    id=browser_id,
                    browser_type=self.browser_type,
                    browser=manager.browser,
                    context=manager.context,
                )
                self.browsers[browser_id] = instance
                await self.available.put(browser_id)

            except Exception as e:
                logger.error(f"Failed to initialize browser {browser_id}: {e}")

    async def acquire(self, timeout: int = 30) -> Optional[BrowserInstance]:
        """Acquire browser from pool."""
        try:
            browser_id = await asyncio.wait_for(self.available.get(), timeout=timeout)
            instance = self.browsers[browser_id]
            instance.mark_used()
            logger.debug(f"Browser acquired: {browser_id}")
            return instance

        except asyncio.TimeoutError:
            logger.warning("Timeout waiting for available browser")
            return None

    async def release(self, instance: BrowserInstance):
        """Release browser back to pool."""
        await self.available.put(instance.id)
        logger.debug(f"Browser released: {instance.id}")

    async def shutdown(self):
        """Shutdown all browsers in pool."""
        logger.info("Shutting down browser pool")

        for instance in self.browsers.values():
            try:
                if instance.context:
                    await instance.context.close()
                if instance.browser:
                    await instance.browser.close()
            except Exception as e:
                logger.error(f"Error closing browser {instance.id}: {e}")

        self.browsers = {}

    @property
    def available_count(self) -> int:
        """Get number of available browsers."""
        return self.available.qsize()

    @property
    def busy_count(self) -> int:
        """Get number of busy browsers."""
        return self.max_browsers - self.available_count
