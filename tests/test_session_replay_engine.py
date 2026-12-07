import pytest
from datetime import datetime
from pathlib import Path
import tempfile

from prism.session_replay_engine.models import (
    EventType,
    RecordedSession,
    ReplayStatus,
    Scenario,
    ScenarioVariation,
    SessionEvent,
    ReplayResult,
)
from prism.session_replay_engine.engine import (
    SessionRecorder,
    ScenarioExtractor,
    ScenarioReplayer,
    DiffDetector,
    SessionReplayEngine,
)


class TestEventType:
    def test_event_type_values(self):
        assert EventType.UI_ACTION.value == "ui_action"
        assert EventType.API_CALL.value == "api_call"
        assert EventType.ASSERTION.value == "assertion"
        assert EventType.NAVIGATION.value == "navigation"


class TestSessionEvent:
    def test_ui_action_event(self):
        event = SessionEvent(
            event_type=EventType.UI_ACTION,
            selector=".submit-btn",
            value="click",
        )
        assert event.event_type == EventType.UI_ACTION
        assert event.selector == ".submit-btn"

    def test_api_call_event(self):
        event = SessionEvent(
            event_type=EventType.API_CALL,
            url="/api/users",
            method="GET",
            status_code=200,
            response_body={"users": []},
        )
        assert event.url == "/api/users"
        assert event.method == "GET"
        assert event.status_code == 200

    def test_event_with_error(self):
        event = SessionEvent(
            event_type=EventType.ERROR,
            error_message="Element not found",
        )
        assert event.error_message == "Element not found"

    def test_event_string_representation(self):
        event = SessionEvent(
            event_type=EventType.UI_ACTION,
            selector=".btn",
            value="click",
        )
        assert "click" in str(event).lower()


class TestRecordedSession:
    def test_session_creation(self):
        session = RecordedSession(
            session_id="sess_001",
            name="Login Flow",
            base_url="http://localhost:3000",
        )
        assert session.session_id == "sess_001"
        assert session.name == "Login Flow"
        assert session.event_count() == 0

    def test_add_event(self):
        session = RecordedSession(session_id="sess_001", name="Test")
        event = SessionEvent(event_type=EventType.UI_ACTION, selector=".btn")
        session.add_event(event)

        assert session.event_count() == 1
        assert session.events[0] == event

    def test_multiple_events(self):
        session = RecordedSession(session_id="sess_001", name="Test")
        for i in range(5):
            event = SessionEvent(event_type=EventType.UI_ACTION, selector=f".elem_{i}")
            session.add_event(event)

        assert session.event_count() == 5

    def test_ui_action_count(self):
        session = RecordedSession(session_id="sess_001", name="Test")
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".input"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))

        assert session.ui_action_count() == 2

    def test_api_call_count(self):
        session = RecordedSession(session_id="sess_001", name="Test")
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/users"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/posts"))

        assert session.api_call_count() == 2

    def test_get_events_by_type(self):
        session = RecordedSession(session_id="sess_001", name="Test")
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".input"))

        ui_events = session.get_events_by_type(EventType.UI_ACTION)
        assert len(ui_events) == 2

    def test_duration_seconds(self):
        session = RecordedSession(session_id="sess_001", name="Test", duration_ms=5000.0)
        assert session.duration_seconds() == 5.0

    def test_session_with_tags(self):
        session = RecordedSession(
            session_id="sess_001",
            name="Test",
            tags=["critical", "login", "slow"],
        )
        assert len(session.tags) == 3
        assert "critical" in session.tags


class TestScenarioVariation:
    def test_variation_creation(self):
        variation = ScenarioVariation(
            name="Invalid credentials",
            changes={"value": "wrong_password"},
        )
        assert variation.name == "Invalid credentials"
        assert variation.changes["value"] == "wrong_password"

    def test_apply_variation_to_event(self):
        variation = ScenarioVariation(
            name="Change input",
            changes={"value": "modified_value"},
        )
        original_event = SessionEvent(
            event_type=EventType.UI_ACTION,
            selector=".input",
            value="original_value",
        )
        modified_event = variation.apply_to_event(original_event)

        assert modified_event.value == "modified_value"
        assert original_event.value == "original_value"


class TestScenario:
    def test_scenario_creation(self):
        scenario = Scenario(
            scenario_id="scen_001",
            name="User Login",
            description="Complete user login flow",
        )
        assert scenario.scenario_id == "scen_001"
        assert scenario.name == "User Login"
        assert scenario.event_count() == 0

    def test_add_event_to_scenario(self):
        scenario = Scenario(scenario_id="scen_001", name="Test")
        event = SessionEvent(event_type=EventType.UI_ACTION, selector=".btn")
        scenario.add_event(event)

        assert scenario.event_count() == 1

    def test_add_variation(self):
        scenario = Scenario(scenario_id="scen_001", name="Test")
        variation = ScenarioVariation(name="Variation 1")
        scenario.add_variation(variation)

        assert scenario.has_variations()
        assert len(scenario.variations) == 1

    def test_get_ui_actions(self):
        scenario = Scenario(scenario_id="scen_001", name="Test")
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        scenario.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".input"))

        ui_actions = scenario.get_ui_actions()
        assert len(ui_actions) == 2

    def test_get_api_calls(self):
        scenario = Scenario(scenario_id="scen_001", name="Test")
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        scenario.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/users"))
        scenario.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/posts"))

        api_calls = scenario.get_api_calls()
        assert len(api_calls) == 2

    def test_get_assertions(self):
        scenario = Scenario(scenario_id="scen_001", name="Test")
        scenario.add_event(SessionEvent(event_type=EventType.ASSERTION, selector=".result"))
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))

        assertions = scenario.get_assertions()
        assert len(assertions) == 1


class TestReplayResult:
    def test_result_creation(self):
        result = ReplayResult(
            scenario_id="scen_001",
            status=ReplayStatus.SUCCESS,
            events_total=5,
        )
        assert result.scenario_id == "scen_001"
        assert result.status == ReplayStatus.SUCCESS

    def test_success_rate(self):
        result = ReplayResult(
            scenario_id="scen_001",
            status=ReplayStatus.SUCCESS,
            events_total=10,
            events_replayed=10,
        )
        assert result.success_rate() == 100.0

    def test_partial_success_rate(self):
        result = ReplayResult(
            scenario_id="scen_001",
            status=ReplayStatus.PARTIAL,
            events_total=10,
            events_replayed=7,
        )
        assert result.success_rate() == 70.0

    def test_add_error(self):
        result = ReplayResult(scenario_id="scen_001", status=ReplayStatus.FAILED)
        result.add_error("Element not found")
        assert result.has_errors()
        assert len(result.errors) == 1

    def test_add_failure(self):
        result = ReplayResult(scenario_id="scen_001", status=ReplayStatus.FAILED)
        result.add_failure("Assertion failed")
        assert result.has_failures()
        assert len(result.failures) == 1


class TestSessionRecorder:
    def test_start_session(self):
        recorder = SessionRecorder()
        session = recorder.start_session("sess_001", "Test Session")
        assert session.session_id == "sess_001"
        assert session.name == "Test Session"

    def test_record_event(self):
        recorder = SessionRecorder()
        recorder.start_session("sess_001", "Test")
        event = SessionEvent(event_type=EventType.UI_ACTION, selector=".btn")
        recorder.record_event(event)

        assert recorder.current_session.event_count() == 1

    def test_end_session(self):
        recorder = SessionRecorder()
        recorder.start_session("sess_001", "Test")
        recorder.record_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session = recorder.end_session()

        assert session is not None
        assert session.end_time is not None

    def test_save_and_load_session(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            recorder = SessionRecorder()
            session = recorder.start_session("sess_001", "Test Session")
            session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
            session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))
            recorder.end_session()

            file_path = Path(tmpdir) / "session.json"
            recorder.save_session(session, str(file_path))

            loaded_session = recorder.load_session(str(file_path))
            assert loaded_session.session_id == "sess_001"
            assert loaded_session.event_count() == 2


class TestScenarioExtractor:
    def test_extract_scenario_from_session(self):
        extractor = ScenarioExtractor()
        session = RecordedSession(session_id="sess_001", name="Test")
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))

        scenario = extractor.extract_scenario_from_session(session, "Test Scenario")
        assert scenario.name == "Test Scenario"
        assert scenario.event_count() == 2

    def test_extract_critical_path(self):
        extractor = ScenarioExtractor()
        session = RecordedSession(session_id="sess_001", name="Test")
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn1"))
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn2"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))

        scenario = extractor.extract_critical_path(session, "Critical")
        assert "Critical Path" in scenario.name
        assert scenario.event_count() > 0

    def test_extract_regression_scenario(self):
        extractor = ScenarioExtractor()
        session = RecordedSession(session_id="sess_001", name="Test", success=True)
        session.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))

        scenario = extractor.extract_regression_scenario(session, "Regression")
        assert "Regression" in scenario.name
        assert scenario.expected_result == "Session should complete successfully"


class TestScenarioReplayer:
    def test_replay_scenario(self):
        replayer = ScenarioReplayer()
        scenario = Scenario(scenario_id="scen_001", name="Test")
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        scenario.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test", method="GET"))

        result = replayer.replay_scenario(scenario)
        assert result.scenario_id == "scen_001"
        assert result.events_replayed == 2

    def test_replay_with_variation(self):
        replayer = ScenarioReplayer()
        scenario = Scenario(scenario_id="scen_001", name="Test")
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".input", value="original"))

        variation = ScenarioVariation(
            name="Modified",
            changes={"value": "modified"},
        )

        result = replayer.replay_scenario_with_variation(scenario, variation)
        assert result.metadata.get("variation") == "Modified"
        assert result.events_replayed == 1


class TestDiffDetector:
    def test_detect_regression(self):
        detector = DiffDetector()
        scenario = Scenario(scenario_id="scen_001", name="Test")
        scenario.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))

        result = ReplayResult(scenario_id="scen_001", status=ReplayStatus.SUCCESS, events_total=1, events_replayed=1)

        regression_data = detector.detect_regression(scenario, result)
        assert not regression_data["has_regression"]

    def test_compare_sessions(self):
        detector = DiffDetector()
        session1 = RecordedSession(session_id="sess_001", name="Test1", duration_ms=5000.0)
        session1.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session1.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))

        session2 = RecordedSession(session_id="sess_002", name="Test2", duration_ms=5500.0)
        session2.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        session2.add_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".input"))
        session2.add_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test"))

        comparison = detector.compare_sessions(session1, session2)
        assert comparison["total_event_diff"] == 1
        assert comparison["differences"]["events"] is True


class TestSessionReplayEngine:
    def test_engine_initialization(self):
        engine = SessionReplayEngine()
        assert engine.recorder is not None
        assert engine.extractor is not None
        assert engine.replayer is not None

    def test_full_recording_workflow(self):
        engine = SessionReplayEngine()
        session = engine.record_session("sess_001", "Login Test")

        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".email", value="test@example.com"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".password", value="password123"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".submit"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.API_CALL, url="/api/login", method="POST", status_code=200))

        final_session = engine.end_recording()
        assert final_session.event_count() == 4
        assert final_session.ui_action_count() == 3
        assert final_session.api_call_count() == 1

    def test_scenario_extraction_and_replay(self):
        engine = SessionReplayEngine()
        session = engine.record_session("sess_001", "Test")
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.API_CALL, url="/api/test", method="GET"))
        engine.end_recording()

        scenario = engine.extract_scenario(session, "Test Scenario")
        result = engine.replay_scenario(scenario)

        assert result.events_total == 2
        assert result.events_replayed == 2

    def test_regression_detection(self):
        engine = SessionReplayEngine()
        session = engine.record_session("sess_001", "Test")
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        engine.end_recording()

        scenario = engine.extract_scenario(session, "Test Scenario")
        result = engine.replay_scenario(scenario)

        regression_data = engine.detect_regression(scenario, result)
        assert isinstance(regression_data, dict)

    def test_session_comparison(self):
        engine = SessionReplayEngine()
        session1 = engine.record_session("sess_001", "Test1")
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        engine.end_recording()

        session2 = engine.record_session("sess_002", "Test2")
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".btn"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector=".input"))
        engine.end_recording()

        comparison = engine.compare_sessions(session1, session2)
        assert comparison["total_event_diff"] == 1


class TestComplexScenarios:
    def test_full_login_workflow(self):
        engine = SessionReplayEngine()

        session = engine.record_session("login_001", "Complete Login", "http://localhost:3000")
        engine.add_recorded_event(SessionEvent(event_type=EventType.NAVIGATION, url="http://localhost:3000/login"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector="input#email", value="user@example.com"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector="input#password", value="secure_pass"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector="button.login"))
        engine.add_recorded_event(SessionEvent(
            event_type=EventType.API_CALL,
            url="/api/auth/login",
            method="POST",
            status_code=200,
            response_body={"token": "abc123", "user_id": 1}
        ))
        engine.add_recorded_event(SessionEvent(event_type=EventType.ASSERTION, selector=".dashboard"))

        session = engine.end_recording()
        assert session.event_count() == 6

        scenario = engine.extract_regression_test(session, "Login Regression")
        assert len(scenario.get_ui_actions()) == 3
        assert len(scenario.get_api_calls()) == 1

    def test_variation_testing(self):
        engine = SessionReplayEngine()

        session = engine.record_session("form_001", "Form Submission")
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector="input#name", value="John Doe"))
        engine.add_recorded_event(SessionEvent(event_type=EventType.UI_ACTION, selector="button.submit"))
        engine.end_recording()

        scenario = engine.extract_scenario(session, "Form Test")

        variation = ScenarioVariation(
            name="Invalid Input",
            changes={"value": ""},
            description="Test with empty name"
        )
        scenario.add_variation(variation)

        result = engine.replay_with_variation(scenario, variation)
        assert result.metadata["variation"] == "Invalid Input"

    def test_multi_step_workflow(self):
        engine = SessionReplayEngine()

        session = engine.record_session("workflow_001", "Multi-step Process")

        events = [
            SessionEvent(event_type=EventType.UI_ACTION, selector=".step1-btn"),
            SessionEvent(event_type=EventType.API_CALL, url="/api/step1", method="POST", status_code=200),
            SessionEvent(event_type=EventType.UI_ACTION, selector=".step2-btn"),
            SessionEvent(event_type=EventType.API_CALL, url="/api/step2", method="POST", status_code=200),
            SessionEvent(event_type=EventType.UI_ACTION, selector=".step3-btn"),
            SessionEvent(event_type=EventType.API_CALL, url="/api/step3", method="POST", status_code=201),
        ]

        for event in events:
            engine.add_recorded_event(event)

        session = engine.end_recording()

        scenario = engine.extract_critical_path(session, "Critical Path")
        result = engine.replay_scenario(scenario)

        assert result.success_rate() > 0
        assert result.events_replayed > 0
