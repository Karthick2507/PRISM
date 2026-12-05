"""Page wrapper with event recording capabilities."""
import logging
import json
from typing import Optional, List, Callable, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class PageEvent:
    """Captured page event."""
    event_type: str  # click, input, navigate, etc.
    timestamp: float
    locator_type: Optional[str] = None
    locator_value: Optional[str] = None
    text: Optional[str] = None
    url: Optional[str] = None
    element_tag: Optional[str] = None
    element_text: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "locator_type": self.locator_type,
            "locator_value": self.locator_value,
            "text": self.text,
            "url": self.url,
            "element_tag": self.element_tag,
            "element_text": self.element_text,
            "metadata": self.metadata,
        }


class PageRecorder:
    """Record interactions on a Playwright page."""

    def __init__(self, page):
        """Initialize page recorder.

        Args:
            page: Playwright Page instance
        """
        self.page = page
        self.events: List[PageEvent] = []
        self.is_recording = False
        self.callbacks: List[Callable] = []
        self.start_url: Optional[str] = None
        self.start_time: float = 0.0

    async def start_recording(self):
        """Start recording page interactions."""
        try:
            self.is_recording = True
            self.events = []
            self.start_url = self.page.url
            self.start_time = datetime.now().timestamp()

            # Register event listeners
            self.page.on("popup", self._on_popup)
            self.page.on("framenavigated", self._on_navigate)

            logger.info(f"Recording started on {self.start_url}")

        except Exception as e:
            logger.error(f"Failed to start recording: {e}")
            self.is_recording = False

    async def stop_recording(self) -> List[PageEvent]:
        """Stop recording and return events.

        Returns:
            List of recorded events
        """
        try:
            self.is_recording = False
            logger.info(f"Recording stopped. Captured {len(self.events)} events")
            return self.events

        except Exception as e:
            logger.error(f"Failed to stop recording: {e}")
            return self.events

    async def record_click(
        self,
        selector: str,
        element_tag: Optional[str] = None,
        element_text: Optional[str] = None
    ):
        """Record a click event.

        Args:
            selector: Element selector
            element_tag: HTML tag name
            element_text: Element text content
        """
        if not self.is_recording:
            return

        try:
            event = PageEvent(
                event_type="click",
                timestamp=datetime.now().timestamp(),
                locator_type="css",
                locator_value=selector,
                url=self.page.url,
                element_tag=element_tag,
                element_text=element_text,
            )

            self.events.append(event)
            await self._notify_callbacks(event)

            logger.debug(f"Click recorded: {selector}")

        except Exception as e:
            logger.error(f"Failed to record click: {e}")

    async def record_input(
        self,
        selector: str,
        text: str,
        element_tag: Optional[str] = None
    ):
        """Record input event.

        Args:
            selector: Element selector
            text: Text entered
            element_tag: HTML tag name
        """
        if not self.is_recording:
            return

        try:
            event = PageEvent(
                event_type="input",
                timestamp=datetime.now().timestamp(),
                locator_type="css",
                locator_value=selector,
                text=text,
                url=self.page.url,
                element_tag=element_tag,
            )

            self.events.append(event)
            await self._notify_callbacks(event)

            logger.debug(f"Input recorded: {selector} = {text[:50]}")

        except Exception as e:
            logger.error(f"Failed to record input: {e}")

    async def record_navigation(self, url: str):
        """Record navigation event.

        Args:
            url: Navigated URL
        """
        if not self.is_recording:
            return

        try:
            event = PageEvent(
                event_type="navigate",
                timestamp=datetime.now().timestamp(),
                url=url,
            )

            self.events.append(event)
            await self._notify_callbacks(event)

            logger.debug(f"Navigation recorded: {url}")

        except Exception as e:
            logger.error(f"Failed to record navigation: {e}")

    def add_callback(self, callback: Callable):
        """Add callback to be called on each event.

        Args:
            callback: Async callable(event: PageEvent)
        """
        self.callbacks.append(callback)

    def get_events(self) -> List[PageEvent]:
        """Get all recorded events.

        Returns:
            List of events
        """
        return self.events.copy()

    def clear_events(self):
        """Clear recorded events."""
        self.events = []

    async def _notify_callbacks(self, event: PageEvent):
        """Notify all callbacks of event.

        Args:
            event: The event that occurred
        """
        for callback in self.callbacks:
            try:
                if callable(callback):
                    result = callback(event)
                    # Check if it's a coroutine
                    if hasattr(result, '__await__'):
                        await result
            except Exception as e:
                logger.error(f"Error in event callback: {e}")

    def _on_popup(self, popup):
        """Handle popup event."""
        logger.debug(f"Popup detected: {popup.url}")

    def _on_navigate(self, frame):
        """Handle frame navigation event."""
        try:
            if frame == self.page.main_frame:
                # Only record main frame navigations
                pass
        except Exception as e:
            logger.debug(f"Navigation error: {e}")

    def export_events_json(self) -> str:
        """Export events as JSON.

        Returns:
            JSON string of events
        """
        events_list = [event.to_dict() for event in self.events]
        return json.dumps(events_list, indent=2)

    def print_events(self):
        """Print recorded events."""
        print("\n" + "=" * 80)
        print(f"RECORDED EVENTS ({len(self.events)} total)")
        print("=" * 80)

        for i, event in enumerate(self.events, 1):
            print(f"\n{i}. {event.event_type.upper()}")
            if event.url:
                print(f"   URL: {event.url}")
            if event.locator_value:
                print(f"   Locator: {event.locator_type}={event.locator_value}")
            if event.text:
                print(f"   Text: {event.text[:100]}")
            if event.element_text:
                print(f"   Element: {event.element_text[:100]}")

        print("\n" + "=" * 80)
