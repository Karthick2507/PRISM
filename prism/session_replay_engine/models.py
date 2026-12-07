from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
from prism.core.errors import ValidationError


class EventType(str, Enum):
    UI_ACTION = "ui_action"
    API_CALL = "api_call"
    ASSERTION = "assertion"
    NAVIGATION = "navigation"
    WAIT = "wait"
    ERROR = "error"
    STATE_CHANGE = "state_change"


class ReplayStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"
    SKIPPED = "skipped"


@dataclass
class SessionEvent:
    event_type: EventType
    timestamp: datetime = field(default_factory=datetime.now)
    duration_ms: float = 0.0
    selector: Optional[str] = None
    value: Optional[str] = None
    url: Optional[str] = None
    method: Optional[str] = None
    request_body: Optional[Dict[str, Any]] = None
    response_body: Optional[Dict[str, Any]] = None
    status_code: Optional[int] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        if self.event_type == EventType.UI_ACTION:
            return f"{self.event_type.value}({self.selector}, {self.value})"
        elif self.event_type == EventType.API_CALL:
            return f"{self.method} {self.url}"
        return str(self.event_type.value)


@dataclass
class RecordedSession:
    session_id: str
    name: str
    description: str = ""
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    events: List[SessionEvent] = field(default_factory=list)
    base_url: str = "http://localhost:3000"
    duration_ms: float = 0.0
    success: bool = True
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_event(self, event: SessionEvent) -> None:
        self.events.append(event)

    def duration_seconds(self) -> float:
        if self.end_time:
            delta = self.end_time - self.start_time
            return delta.total_seconds()
        return self.duration_ms / 1000.0

    def event_count(self) -> int:
        return len(self.events)

    def ui_action_count(self) -> int:
        return sum(1 for e in self.events if e.event_type == EventType.UI_ACTION)

    def api_call_count(self) -> int:
        return sum(1 for e in self.events if e.event_type == EventType.API_CALL)

    def get_events_by_type(self, event_type: EventType) -> List[SessionEvent]:
        return [e for e in self.events if e.event_type == event_type]


@dataclass
class ScenarioVariation:
    name: str
    changes: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    expected_outcome: Optional[str] = None

    def apply_to_event(self, event: SessionEvent) -> SessionEvent:
        modified = SessionEvent(
            event_type=event.event_type,
            timestamp=event.timestamp,
            duration_ms=event.duration_ms,
            selector=event.selector,
            value=event.value,
            url=event.url,
            method=event.method,
            request_body=event.request_body,
            response_body=event.response_body,
            status_code=event.status_code,
            error_message=event.error_message,
            metadata=event.metadata.copy(),
        )

        for key, value in self.changes.items():
            if hasattr(modified, key):
                setattr(modified, key, value)

        return modified


@dataclass
class Scenario:
    scenario_id: str
    name: str
    description: str = ""
    events: List[SessionEvent] = field(default_factory=list)
    expected_result: str = ""
    variations: List[ScenarioVariation] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    created_from_session: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_modified: datetime = field(default_factory=datetime.now)
    requires_cleanup: bool = False
    cleanup_actions: List[Dict[str, Any]] = field(default_factory=list)

    def add_event(self, event: SessionEvent) -> None:
        self.events.append(event)

    def add_variation(self, variation: ScenarioVariation) -> None:
        self.variations.append(variation)

    def event_count(self) -> int:
        return len(self.events)

    def has_variations(self) -> bool:
        return len(self.variations) > 0

    def get_ui_actions(self) -> List[SessionEvent]:
        return [e for e in self.events if e.event_type == EventType.UI_ACTION]

    def get_api_calls(self) -> List[SessionEvent]:
        return [e for e in self.events if e.event_type == EventType.API_CALL]

    def get_assertions(self) -> List[SessionEvent]:
        return [e for e in self.events if e.event_type == EventType.ASSERTION]


@dataclass
class ReplayResult:
    scenario_id: str
    status: ReplayStatus
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    events_replayed: int = 0
    events_total: int = 0
    errors: List[str] = field(default_factory=list)
    failures: List[str] = field(default_factory=list)
    captured_data: Dict[str, Any] = field(default_factory=dict)
    screenshots: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def success_rate(self) -> float:
        if self.events_total == 0:
            return 0.0
        return (self.events_replayed / self.events_total) * 100.0

    def has_errors(self) -> bool:
        return len(self.errors) > 0

    def has_failures(self) -> bool:
        return len(self.failures) > 0

    def elapsed_seconds(self) -> float:
        if self.end_time:
            delta = self.end_time - self.start_time
            return delta.total_seconds()
        return self.duration_ms / 1000.0

    def add_error(self, error: str) -> None:
        self.errors.append(error)

    def add_failure(self, failure: str) -> None:
        self.failures.append(failure)
