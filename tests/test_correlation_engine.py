"""Tests for Correlation Engine (FLAW #12)"""

from datetime import datetime, timedelta
import pytest

from prism.network_interceptor import CapturedHTTPCall, UIInteraction
from prism.correlation_engine import (
    CorrelationEngine,
    TimingCorrelator,
    ContentCorrelator,
    CausalityGraphBuilder,
)


@pytest.fixture
def sample_ui_interactions():
    """Create sample UI interactions"""
    base_time = datetime.now()
    return [
        UIInteraction(
            id="action_1",
            type="click",
            selector="[data-testid='submit']",
            timestamp=base_time,
        ),
        UIInteraction(
            id="action_2",
            type="fill",
            selector="[name='search']",
            value="python",
            timestamp=base_time + timedelta(seconds=2),
        ),
        UIInteraction(
            id="action_3",
            type="navigate",
            selector="page",
            timestamp=base_time + timedelta(seconds=5),
        ),
    ]


@pytest.fixture
def sample_api_calls():
    """Create sample API calls"""
    base_time = datetime.now()
    return [
        # Related to action_1
        CapturedHTTPCall(
            id="call_1",
            timestamp=base_time + timedelta(milliseconds=50),
            method="POST",
            url="https://api.example.com/users",
            response_status=201,
            duration_ms=100,
        ),
        CapturedHTTPCall(
            id="call_2",
            timestamp=base_time + timedelta(milliseconds=200),
            method="GET",
            url="https://api.example.com/users/1",
            response_status=200,
            duration_ms=50,
        ),
        # Related to action_2
        CapturedHTTPCall(
            id="call_3",
            timestamp=base_time + timedelta(seconds=2, milliseconds=100),
            method="GET",
            url="https://api.example.com/search?q=python",
            response_status=200,
            duration_ms=200,
        ),
        # Related to action_3
        CapturedHTTPCall(
            id="call_4",
            timestamp=base_time + timedelta(seconds=5, milliseconds=50),
            method="GET",
            url="https://api.example.com/page",
            response_status=200,
            duration_ms=150,
        ),
        # Orphaned call (no UI action)
        CapturedHTTPCall(
            id="call_5",
            timestamp=base_time + timedelta(seconds=20),
            method="GET",
            url="https://api.example.com/background",
            response_status=200,
            duration_ms=100,
        ),
    ]


class TestTimingCorrelator:
    """Test timing-based correlation"""

    def test_correlate_by_timing_basic(self, sample_ui_interactions, sample_api_calls):
        """Test basic timing correlation"""
        correlator = TimingCorrelator()
        ui_action = sample_ui_interactions[0]

        correlations = correlator.correlate_by_timing(ui_action, sample_api_calls)

        assert len(correlations) > 0
        assert all(c.ui_action_id == "action_1" for c in correlations)

    def test_correlate_within_timeout(self, sample_ui_interactions, sample_api_calls):
        """Test that only calls within timeout are included"""
        correlator = TimingCorrelator()
        ui_action = sample_ui_interactions[0]

        correlations = correlator.correlate_by_timing(ui_action, sample_api_calls)

        # Orphaned call should not be included
        all_call_ids = []
        for c in correlations:
            all_call_ids.extend(c.api_call_ids)

        assert "call_5" not in all_call_ids

    def test_timing_groups_calls(self, sample_ui_interactions, sample_api_calls):
        """Test that calls are grouped by timing"""
        correlator = TimingCorrelator()
        ui_action = sample_ui_interactions[0]

        correlations = correlator.correlate_by_timing(ui_action, sample_api_calls)

        # First two calls should be grouped together (within 500ms)
        # But there might be more correlations because call_3 is within timeout
        assert len(correlations) >= 1
        # At least the first group should have 2 calls (call_1 and call_2)
        assert len(correlations[0].api_call_ids) == 2

    def test_confidence_calculation(self, sample_ui_interactions, sample_api_calls):
        """Test confidence score calculation"""
        correlator = TimingCorrelator()
        ui_action = sample_ui_interactions[0]

        correlations = correlator.correlate_by_timing(ui_action, sample_api_calls)

        assert len(correlations) > 0
        correlation = correlations[0]
        assert 0.0 <= correlation.causality_confidence <= 1.0
        assert correlation.causality_confidence > 0.5  # Should be high confidence

    def test_matches_ui_intent(self):
        """Test UI intent matching"""
        correlator = TimingCorrelator()

        # Click action should match POST, PUT, DELETE, GET
        click_action = UIInteraction(
            id="action_click", type="click", selector="[btn]", timestamp=datetime.now()
        )

        post_call = CapturedHTTPCall(
            id="call_post",
            timestamp=datetime.now() + timedelta(milliseconds=100),
            method="POST",
            url="https://api.example.com/data",
            response_status=201,
        )

        assert correlator._matches_ui_intent(click_action, [post_call])

        # Fill action should mostly match GET
        fill_action = UIInteraction(
            id="action_fill",
            type="fill",
            selector="[search]",
            value="test",
            timestamp=datetime.now(),
        )

        get_call = CapturedHTTPCall(
            id="call_get",
            timestamp=datetime.now() + timedelta(milliseconds=100),
            method="GET",
            url="https://api.example.com/search",
            response_status=200,
        )

        assert correlator._matches_ui_intent(fill_action, [get_call])

    def test_delay_calculation(self, sample_ui_interactions, sample_api_calls):
        """Test delay calculation"""
        correlator = TimingCorrelator()
        ui_action = sample_ui_interactions[0]

        correlations = correlator.correlate_by_timing(ui_action, sample_api_calls)

        # Should have small delay (around 50ms for first call)
        assert correlations[0].delay_ms < 200


class TestContentCorrelator:
    """Test content-based correlation"""

    def test_correlate_by_content_matching(self):
        """Test content matching correlation"""
        base_time = datetime.now()

        ui_action = UIInteraction(
            id="action_search",
            type="fill",
            selector="[search]",
            value="python",
            timestamp=base_time,
        )

        api_call = CapturedHTTPCall(
            id="call_search",
            timestamp=base_time + timedelta(milliseconds=100),
            method="GET",
            url="https://api.example.com/search?q=python",
            response_status=200,
        )

        correlator = ContentCorrelator()
        correlations = correlator.correlate_by_content(ui_action, [api_call])

        assert len(correlations) == 1
        assert correlations[0].causality_confidence > 0.8

    def test_correlate_by_content_in_body(self):
        """Test content matching in request body"""
        base_time = datetime.now()

        ui_action = UIInteraction(
            id="action_create",
            type="submit",
            selector="[form]",
            value="john@example.com",
            timestamp=base_time,
        )

        api_call = CapturedHTTPCall(
            id="call_create",
            timestamp=base_time + timedelta(milliseconds=100),
            method="POST",
            url="https://api.example.com/users",
            request_body='{"email":"john@example.com","name":"John"}',
            response_status=201,
        )

        correlator = ContentCorrelator()
        correlations = correlator.correlate_by_content(ui_action, [api_call])

        assert len(correlations) == 1

    def test_no_content_match(self):
        """Test when content doesn't match"""
        base_time = datetime.now()

        ui_action = UIInteraction(
            id="action_search",
            type="fill",
            selector="[search]",
            value="python",
            timestamp=base_time,
        )

        api_call = CapturedHTTPCall(
            id="call_other",
            timestamp=base_time + timedelta(milliseconds=100),
            method="GET",
            url="https://api.example.com/data",
            response_status=200,
        )

        correlator = ContentCorrelator()
        correlations = correlator.correlate_by_content(ui_action, [api_call])

        assert len(correlations) == 0


class TestCausalityGraphBuilder:
    """Test causality graph building"""

    def test_build_graph(self, sample_ui_interactions, sample_api_calls):
        """Test building causality graph"""
        correlator = TimingCorrelator()
        correlations = []

        for ui_action in sample_ui_interactions:
            correlations.extend(correlator.correlate_by_timing(ui_action, sample_api_calls))

        builder = CausalityGraphBuilder()
        graph = builder.build_graph(correlations)

        assert len(graph.correlations) > 0
        assert graph.total_api_calls > 0

    def test_find_chains(self, sample_ui_interactions, sample_api_calls):
        """Test finding call chains"""
        correlator = TimingCorrelator()
        correlations = []

        for ui_action in sample_ui_interactions:
            correlations.extend(correlator.correlate_by_timing(ui_action, sample_api_calls))

        builder = CausalityGraphBuilder()
        chains = builder._find_chains(correlations)

        # Should find at least one chain (action_1 triggers call_1 and call_2)
        assert len(chains) > 0

    def test_find_parallel_groups(self, sample_ui_interactions, sample_api_calls):
        """Test finding parallel call groups"""
        correlator = TimingCorrelator()
        correlations = []

        for ui_action in sample_ui_interactions:
            correlations.extend(correlator.correlate_by_timing(ui_action, sample_api_calls))

        builder = CausalityGraphBuilder()
        groups = builder._find_parallel_groups(correlations)

        # Should find parallel groups (action_1 triggers call_1 and call_2)
        assert len(groups) > 0


class TestCorrelationEngine:
    """Test main Correlation Engine"""

    def test_correlate_all(self, sample_ui_interactions, sample_api_calls):
        """Test full correlation analysis"""
        engine = CorrelationEngine()
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        assert len(graph.correlations) > 0
        assert graph.total_api_calls > 0

    def test_analyze_orphans(self, sample_ui_interactions, sample_api_calls):
        """Test orphan detection"""
        engine = CorrelationEngine()
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        # Should detect the orphaned call_5
        assert len(graph.orphaned_api_calls) > 0
        assert "call_5" in graph.orphaned_api_calls

    def test_generate_analysis(self, sample_ui_interactions, sample_api_calls):
        """Test analysis generation"""
        engine = CorrelationEngine()
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        analysis = engine.generate_analysis(graph)

        assert analysis.total_correlations > 0
        assert analysis.average_api_delay_ms >= 0

    def test_find_dependencies(self, sample_ui_interactions, sample_api_calls):
        """Test finding call dependencies"""
        engine = CorrelationEngine()
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        dependencies = engine.find_dependencies(graph)

        # Should find some dependencies (call_1 → call_2)
        assert len(dependencies) > 0

    def test_group_parallel_calls(self, sample_ui_interactions, sample_api_calls):
        """Test grouping parallel calls"""
        engine = CorrelationEngine()
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        groups = engine.group_parallel_calls(graph.correlations)

        # Should find parallel groups
        assert len(groups) > 0

    def test_flow_summary(self, sample_ui_interactions, sample_api_calls):
        """Test flow summary generation"""
        engine = CorrelationEngine()
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        summary = engine.generate_flow_summary(graph)

        assert "total_ui_actions" in summary
        assert "total_api_calls" in summary
        assert "correlation_ratio" in summary
        assert "orphaned_calls" in summary
        assert summary["orphaned_calls"] > 0


class TestCorrelationIntegration:
    """Integration tests for Correlation Engine"""

    def test_full_workflow(self, sample_ui_interactions, sample_api_calls):
        """Test complete correlation workflow"""
        engine = CorrelationEngine()

        # Correlate
        graph = engine.correlate_all(sample_ui_interactions, sample_api_calls)

        # Analyze
        analysis = engine.generate_analysis(graph)

        # Find dependencies
        dependencies = engine.find_dependencies(graph)

        # Generate summary
        summary = engine.generate_flow_summary(graph)

        # Verify completeness
        assert len(graph.correlations) > 0
        assert analysis.total_correlations > 0
        assert isinstance(summary, dict)
        assert "correlation_ratio" in summary

    def test_mixed_correlation_methods(self):
        """Test mixing timing and content correlation"""
        base_time = datetime.now()

        # UI action with value
        ui_action = UIInteraction(
            id="action_mixed",
            type="fill",
            selector="[search]",
            value="test",
            timestamp=base_time,
        )

        # API call that matches timing AND content
        api_call = CapturedHTTPCall(
            id="call_match",
            timestamp=base_time + timedelta(milliseconds=50),
            method="GET",
            url="https://api.example.com/search?q=test",
            response_status=200,
        )

        engine = CorrelationEngine()
        graph = engine.correlate_all([ui_action], [api_call])

        # Should have correlations from both methods
        assert len(graph.correlations) > 0

    def test_complex_flow(self):
        """Test complex multi-action flow"""
        base_time = datetime.now()

        # Three UI actions
        ui_actions = [
            UIInteraction(
                id="action_1",
                type="click",
                selector="[btn-create]",
                timestamp=base_time,
            ),
            UIInteraction(
                id="action_2",
                type="fill",
                selector="[input-name]",
                value="John",
                timestamp=base_time + timedelta(milliseconds=200),
            ),
            UIInteraction(
                id="action_3",
                type="submit",
                selector="[btn-submit]",
                timestamp=base_time + timedelta(seconds=1),
            ),
        ]

        # Multiple API calls
        api_calls = [
            CapturedHTTPCall(
                id="call_1",
                timestamp=base_time + timedelta(milliseconds=50),
                method="GET",
                url="https://api.example.com/form",
                response_status=200,
                duration_ms=100,
            ),
            CapturedHTTPCall(
                id="call_2",
                timestamp=base_time + timedelta(milliseconds=250),
                method="GET",
                url="https://api.example.com/validate?name=John",
                response_status=200,
                duration_ms=50,
            ),
            CapturedHTTPCall(
                id="call_3",
                timestamp=base_time + timedelta(seconds=1, milliseconds=100),
                method="POST",
                url="https://api.example.com/users",
                request_body='{"name":"John"}',
                response_status=201,
                duration_ms=200,
            ),
        ]

        engine = CorrelationEngine()
        graph = engine.correlate_all(ui_actions, api_calls)

        # Should correlate all actions with their API calls
        assert len(graph.correlations) >= 3
        # All 3 API calls should be correlated
        assert graph.correlated_calls == 3
        assert graph.uncorrelated_calls == 0
