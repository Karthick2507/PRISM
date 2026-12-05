"""Recording session - Orchestrate shadow coding workflow."""
import logging
import uuid
from typing import Optional, List
from datetime import datetime
from prism.browser.page import PageRecorder, PageEvent
from prism.shadow_coder.transpiler import EventTranspiler
from prism.shadow_coder.locator_extractor import LocatorExtractor

logger = logging.getLogger(__name__)


class RecordingSession:
    """Manage a complete recording and generation session."""

    def __init__(
        self,
        page,
        language: str = "python",
        use_ml_ranking: bool = True,
        session_name: Optional[str] = None
    ):
        """Initialize recording session.

        Args:
            page: Playwright Page instance
            language: Target language for code generation
            use_ml_ranking: Use ML to rank locators
            session_name: Optional session name
        """
        self.session_id = str(uuid.uuid4())
        self.session_name = session_name or f"recording_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.page = page
        self.language = language

        # Initialize components
        self.recorder = PageRecorder(page)
        self.transpiler = EventTranspiler(language)
        self.locator_extractor = LocatorExtractor(use_ml_ranking)

        self.events: List[PageEvent] = []
        self.is_recording = False
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None

    async def start(self):
        """Start recording session."""
        try:
            self.is_recording = True
            self.start_time = datetime.now()
            self.events = []

            await self.recorder.start_recording()
            logger.info(f"Recording session started: {self.session_name}")

        except Exception as e:
            logger.error(f"Failed to start recording: {e}")
            self.is_recording = False
            raise

    async def stop(self) -> List[PageEvent]:
        """Stop recording and return events.

        Returns:
            List of recorded events
        """
        try:
            self.is_recording = False
            self.end_time = datetime.now()

            self.events = await self.recorder.stop_recording()
            logger.info(f"Recording session stopped: {self.session_name} ({len(self.events)} events)")

            return self.events

        except Exception as e:
            logger.error(f"Failed to stop recording: {e}")
            return self.events

    async def record_click(self, selector: str, element_tag: Optional[str] = None, element_text: Optional[str] = None):
        """Record a click event."""
        if self.is_recording:
            await self.recorder.record_click(selector, element_tag, element_text)

    async def record_input(self, selector: str, text: str, element_tag: Optional[str] = None):
        """Record an input event."""
        if self.is_recording:
            await self.recorder.record_input(selector, text, element_tag)

    async def record_navigation(self, url: str):
        """Record a navigation event."""
        if self.is_recording:
            await self.recorder.record_navigation(url)

    def generate_code(self, class_name: Optional[str] = None, with_imports: bool = True) -> str:
        """Generate test code from recorded events.

        Args:
            class_name: Optional class name
            with_imports: Include import statements

        Returns:
            Generated test code
        """
        if not self.events:
            logger.warning("No events recorded, generating empty test")

        class_name = class_name or self.session_name.replace('_', '')

        code = self.transpiler.transpile(self.events, class_name)
        logger.info(f"Generated {self.language} code ({len(code)} chars)")

        return code

    def get_locators(self, ranked: bool = True) -> dict:
        """Extract locators from recorded events.

        Args:
            ranked: Rank locators by quality

        Returns:
            Dictionary mapping event index to locator list
        """
        locators_map = {}

        for i, event in enumerate(self.events):
            if event.event_type in ["click", "input", "get_text"]:
                if ranked:
                    locators_map[i] = self.locator_extractor.rank_locators(event)
                else:
                    locators_map[i] = self.locator_extractor.extract_locators(event)

        return locators_map

    def optimize_locators(self):
        """Optimize locators in recorded events.

        Updates events with best locators.
        """
        for event in self.events:
            if event.event_type in ["click", "input", "get_text"]:
                best = self.locator_extractor.get_best_locator(event)
                if best:
                    event.locator_type, event.locator_value = best

        logger.info(f"Optimized locators in {len(self.events)} events")

    def get_summary(self) -> dict:
        """Get session summary.

        Returns:
            Session metadata and statistics
        """
        duration = None
        if self.start_time and self.end_time:
            duration = (self.end_time - self.start_time).total_seconds()

        event_types = {}
        for event in self.events:
            event_types[event.event_type] = event_types.get(event.event_type, 0) + 1

        return {
            "session_id": self.session_id,
            "session_name": self.session_name,
            "language": self.language,
            "total_events": len(self.events),
            "event_types": event_types,
            "duration_seconds": duration,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
        }

    def print_summary(self):
        """Print session summary."""
        summary = self.get_summary()

        print("\n" + "=" * 80)
        print("RECORDING SESSION SUMMARY")
        print("=" * 80)

        print(f"\nSession: {summary['session_name']}")
        print(f"Language: {summary['language']}")
        print(f"Total Events: {summary['total_events']}")

        if summary['event_types']:
            print("\nEvent Types:")
            for event_type, count in summary['event_types'].items():
                print(f"  {event_type}: {count}")

        if summary['duration_seconds']:
            print(f"\nDuration: {summary['duration_seconds']:.2f} seconds")

        print("=" * 80)
