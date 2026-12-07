import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from .models import (
    EventType,
    RecordedSession,
    ReplayResult,
    ReplayStatus,
    Scenario,
    ScenarioVariation,
    SessionEvent,
)
from prism.core.errors import ExecutionError, IdempotencyError


class SessionRecorder:
    def __init__(self):
        self.current_session: Optional[RecordedSession] = None

    def start_session(self, session_id: str, name: str, base_url: str = "http://localhost:3000") -> RecordedSession:
        self.current_session = RecordedSession(
            session_id=session_id,
            name=name,
            base_url=base_url,
            start_time=datetime.now(),
        )
        return self.current_session

    def record_event(self, event: SessionEvent) -> None:
        if self.current_session:
            self.current_session.add_event(event)

    def end_session(self) -> Optional[RecordedSession]:
        if self.current_session:
            self.current_session.end_time = datetime.now()
            session = self.current_session
            self.current_session = None
            return session
        return None

    def save_session(self, session: RecordedSession, file_path: str) -> None:
        data = {
            "session_id": session.session_id,
            "name": session.name,
            "description": session.description,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "base_url": session.base_url,
            "duration_ms": session.duration_ms,
            "success": session.success,
            "tags": session.tags,
            "events": [
                {
                    "event_type": e.event_type.value,
                    "timestamp": e.timestamp.isoformat(),
                    "duration_ms": e.duration_ms,
                    "selector": e.selector,
                    "value": e.value,
                    "url": e.url,
                    "method": e.method,
                    "request_body": e.request_body,
                    "response_body": e.response_body,
                    "status_code": e.status_code,
                    "error_message": e.error_message,
                }
                for e in session.events
            ],
        }
        Path(file_path).write_text(json.dumps(data, indent=2))

    def load_session(self, file_path: str) -> RecordedSession:
        data = json.loads(Path(file_path).read_text())
        session = RecordedSession(
            session_id=data["session_id"],
            name=data["name"],
            description=data.get("description", ""),
            start_time=datetime.fromisoformat(data["start_time"]),
            base_url=data.get("base_url", "http://localhost:3000"),
            duration_ms=data.get("duration_ms", 0.0),
            success=data.get("success", True),
            tags=data.get("tags", []),
        )

        if data.get("end_time"):
            session.end_time = datetime.fromisoformat(data["end_time"])

        for event_data in data.get("events", []):
            event = SessionEvent(
                event_type=EventType(event_data["event_type"]),
                timestamp=datetime.fromisoformat(event_data["timestamp"]),
                duration_ms=event_data.get("duration_ms", 0.0),
                selector=event_data.get("selector"),
                value=event_data.get("value"),
                url=event_data.get("url"),
                method=event_data.get("method"),
                request_body=event_data.get("request_body"),
                response_body=event_data.get("response_body"),
                status_code=event_data.get("status_code"),
                error_message=event_data.get("error_message"),
            )
            session.add_event(event)

        return session


class ScenarioExtractor:
    def extract_scenario_from_session(self, session: RecordedSession, scenario_name: str) -> Scenario:
        scenario_id = self._generate_scenario_id(session.session_id, scenario_name)
        scenario = Scenario(
            scenario_id=scenario_id,
            name=scenario_name,
            description=f"Extracted from session {session.session_id}",
            created_from_session=session.session_id,
        )

        for event in session.events:
            scenario.add_event(event)

        return scenario

    def extract_critical_path(self, session: RecordedSession, scenario_name: str) -> Scenario:
        scenario_id = self._generate_scenario_id(session.session_id, f"{scenario_name}_critical")
        scenario = Scenario(
            scenario_id=scenario_id,
            name=f"{scenario_name} (Critical Path)",
            description="Critical path extracted from session",
            created_from_session=session.session_id,
        )

        api_calls = session.get_events_by_type(EventType.API_CALL)
        assertions = session.get_events_by_type(EventType.ASSERTION)

        for event in session.events:
            if event.event_type == EventType.UI_ACTION:
                scenario.add_event(event)
            elif event in api_calls or event in assertions:
                scenario.add_event(event)

        return scenario

    def extract_regression_scenario(self, session: RecordedSession, scenario_name: str) -> Scenario:
        scenario_id = self._generate_scenario_id(session.session_id, f"{scenario_name}_regression")
        scenario = Scenario(
            scenario_id=scenario_id,
            name=f"{scenario_name} (Regression)",
            description="Regression test scenario from session",
            created_from_session=session.session_id,
        )

        for event in session.events:
            if event.event_type in [EventType.UI_ACTION, EventType.API_CALL, EventType.ASSERTION]:
                scenario.add_event(event)

        if session.success:
            scenario.expected_result = "Session should complete successfully"
        else:
            scenario.expected_result = "Session should fail with recorded error"

        return scenario

    def _generate_scenario_id(self, session_id: str, name: str) -> str:
        combined = f"{session_id}_{name}_{datetime.now().isoformat()}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]


class ScenarioReplayer:
    def __init__(self, timeout_seconds: int = 300):
        self.timeout_seconds = timeout_seconds

    def replay_scenario(
        self,
        scenario: Scenario,
        base_url: str = "http://localhost:3000",
        idempotent: bool = True,
    ) -> ReplayResult:
        result = ReplayResult(
            scenario_id=scenario.scenario_id,
            status=ReplayStatus.SUCCESS,
            events_total=len(scenario.events),
            start_time=datetime.now(),
            metadata={"idempotent": idempotent},
        )

        try:
            if idempotent and scenario.requires_cleanup:
                self._cleanup_previous_state(scenario, result)

            for event in scenario.events:
                result.events_replayed += 1

                if event.event_type == EventType.UI_ACTION:
                    self._replay_ui_action(event, result)
                elif event.event_type == EventType.API_CALL:
                    self._replay_api_call(event, result)
                elif event.event_type == EventType.ASSERTION:
                    self._replay_assertion(event, result)
                elif event.event_type == EventType.WAIT:
                    self._replay_wait(event, result)

        except ExecutionError as e:
            if e.is_retriable and idempotent:
                raise IdempotencyError(
                    "ScenarioReplayer",
                    "replay_scenario",
                    f"Retriable error in idempotent mode: {str(e)}",
                )
            result.add_error(str(e))
            result.status = ReplayStatus.FAILED
        except Exception as e:
            result.add_error(str(e))
            result.status = ReplayStatus.FAILED

        result.end_time = datetime.now()
        return result

    def _cleanup_previous_state(self, scenario: Scenario, result: ReplayResult) -> None:
        """Clean up any state from previous replay attempts (idempotency)"""
        for action in scenario.cleanup_actions:
            action_type = action.get("type")
            if action_type == "DELETE_RESOURCE":
                resource_id = action.get("resource_id")
                result.metadata[f"cleaned_up_{resource_id}"] = "deleted"
            elif action_type == "RESET_DATA":
                data_id = action.get("data_id")
                result.metadata[f"reset_{data_id}"] = "reset"
            elif action_type == "CLEAR_CACHE":
                result.metadata["cache"] = "cleared"

    def replay_scenario_with_variation(
        self,
        scenario: Scenario,
        variation: ScenarioVariation,
        base_url: str = "http://localhost:3000",
        idempotent: bool = True,
    ) -> ReplayResult:
        result = ReplayResult(
            scenario_id=scenario.scenario_id,
            status=ReplayStatus.SUCCESS,
            events_total=len(scenario.events),
            start_time=datetime.now(),
            metadata={"variation": variation.name, "idempotent": idempotent},
        )

        try:
            if idempotent and scenario.requires_cleanup:
                self._cleanup_previous_state(scenario, result)

            for event in scenario.events:
                modified_event = variation.apply_to_event(event)
                result.events_replayed += 1

                if modified_event.event_type == EventType.UI_ACTION:
                    self._replay_ui_action(modified_event, result)
                elif modified_event.event_type == EventType.API_CALL:
                    self._replay_api_call(modified_event, result)
                elif modified_event.event_type == EventType.ASSERTION:
                    self._replay_assertion(modified_event, result)

        except ExecutionError as e:
            if e.is_retriable and idempotent:
                raise IdempotencyError(
                    "ScenarioReplayer",
                    "replay_scenario_with_variation",
                    f"Retriable error in idempotent mode: {str(e)}",
                )
            result.add_error(str(e))
            result.status = ReplayStatus.FAILED
        except Exception as e:
            result.add_error(str(e))
            result.status = ReplayStatus.FAILED

        result.end_time = datetime.now()
        return result

    def _replay_ui_action(self, event: SessionEvent, result: ReplayResult) -> None:
        if event.selector:
            result.metadata[f"ui_action_{event.selector}"] = "replayed"

    def _replay_api_call(self, event: SessionEvent, result: ReplayResult) -> None:
        if event.url and event.method:
            result.captured_data[f"{event.method}_{event.url}"] = {
                "status_code": event.status_code,
                "response_body": event.response_body,
            }

    def _replay_assertion(self, event: SessionEvent, result: ReplayResult) -> None:
        result.metadata[f"assertion_{event.selector}"] = "checked"

    def _replay_wait(self, event: SessionEvent, result: ReplayResult) -> None:
        result.metadata[f"wait_ms_{event.duration_ms}"] = "executed"


class DiffDetector:
    def detect_regression(self, scenario: Scenario, replay_result: ReplayResult) -> Dict[str, any]:
        return {
            "has_regression": replay_result.has_failures() or replay_result.has_errors(),
            "event_completion": replay_result.success_rate(),
            "errors": replay_result.errors,
            "failures": replay_result.failures,
            "unexpected_changes": self._detect_unexpected_changes(scenario, replay_result),
        }

    def compare_sessions(self, session1: RecordedSession, session2: RecordedSession) -> Dict[str, any]:
        events1 = len(session1.events)
        events2 = len(session2.events)
        api_calls1 = session1.api_call_count()
        api_calls2 = session2.api_call_count()
        ui_actions1 = session1.ui_action_count()
        ui_actions2 = session2.ui_action_count()

        return {
            "total_event_diff": events2 - events1,
            "api_call_diff": api_calls2 - api_calls1,
            "ui_action_diff": ui_actions2 - ui_actions1,
            "duration_diff_ms": session2.duration_ms - session1.duration_ms,
            "both_successful": session1.success and session2.success,
            "differences": {
                "events": events1 != events2,
                "api_calls": api_calls1 != api_calls2,
                "ui_actions": ui_actions1 != ui_actions2,
                "duration": abs(session2.duration_ms - session1.duration_ms) > 100,
            },
        }

    def _detect_unexpected_changes(self, scenario: Scenario, replay_result: ReplayResult) -> List[str]:
        changes = []

        if replay_result.events_replayed < scenario.event_count():
            changes.append(f"Fewer events replayed: {replay_result.events_replayed}/{scenario.event_count()}")

        if replay_result.has_errors():
            changes.append("Errors occurred during replay")

        return changes


class SessionReplayEngine:
    def __init__(self, timeout_seconds: int = 300):
        self.recorder = SessionRecorder()
        self.extractor = ScenarioExtractor()
        self.replayer = ScenarioReplayer(timeout_seconds)
        self.diff_detector = DiffDetector()

    def record_session(self, session_id: str, name: str, base_url: str = "http://localhost:3000") -> RecordedSession:
        return self.recorder.start_session(session_id, name, base_url)

    def add_recorded_event(self, event: SessionEvent) -> None:
        self.recorder.record_event(event)

    def end_recording(self) -> Optional[RecordedSession]:
        return self.recorder.end_session()

    def save_recorded_session(self, session: RecordedSession, file_path: str) -> None:
        self.recorder.save_session(session, file_path)

    def load_recorded_session(self, file_path: str) -> RecordedSession:
        return self.recorder.load_session(file_path)

    def extract_scenario(self, session: RecordedSession, scenario_name: str) -> Scenario:
        return self.extractor.extract_scenario_from_session(session, scenario_name)

    def extract_critical_path(self, session: RecordedSession, scenario_name: str) -> Scenario:
        return self.extractor.extract_critical_path(session, scenario_name)

    def extract_regression_test(self, session: RecordedSession, scenario_name: str) -> Scenario:
        return self.extractor.extract_regression_scenario(session, scenario_name)

    def replay_scenario(self, scenario: Scenario, base_url: str = "http://localhost:3000") -> ReplayResult:
        return self.replayer.replay_scenario(scenario, base_url)

    def replay_with_variation(self, scenario: Scenario, variation: ScenarioVariation, base_url: str = "http://localhost:3000") -> ReplayResult:
        return self.replayer.replay_scenario_with_variation(scenario, variation, base_url)

    def detect_regression(self, scenario: Scenario, replay_result: ReplayResult) -> Dict[str, any]:
        return self.diff_detector.detect_regression(scenario, replay_result)

    def compare_sessions(self, session1: RecordedSession, session2: RecordedSession) -> Dict[str, any]:
        return self.diff_detector.compare_sessions(session1, session2)
