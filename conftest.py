"""
PRISM root conftest.py.

Minimal pytest fixtures for shadow_coding + self_healing development.
Plugin consumers bring their own fixtures.
"""
from __future__ import annotations

from typing import Generator

import pytest
from playwright.sync_api import Browser, BrowserContext, Page

from prism.config.settings import Settings


# Get global settings
settings = Settings.get()


@pytest.fixture(scope="session")
def browser_type_launch_args():
    return {
        "headless": getattr(settings.browser, 'headless', True),
        "slow_mo": getattr(settings.browser, 'slow_mo_ms', 0),
        "args": ["--no-sandbox", "--disable-dev-shm-usage"],
    }


@pytest.fixture(scope="function")
def browser_context_args():
    return {"viewport": getattr(settings.browser, 'viewport', {"width": 1280, "height": 720})}


@pytest.fixture(scope="function")
def page(browser: Browser, browser_context_args: dict) -> Generator[Page, None, None]:
    context: BrowserContext = browser.new_context(**browser_context_args)
    pg: Page = context.new_page()
    pg.set_default_timeout(getattr(settings.browser, 'action_timeout_ms', 30000))
    pg.set_default_navigation_timeout(getattr(settings.browser, 'navigation_timeout_ms', 30000))
    yield pg
    context.close()
