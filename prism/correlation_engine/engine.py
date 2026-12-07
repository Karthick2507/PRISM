"""Correlation Engine - Links UI actions with API calls (FLAW #12)"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict

from prism.network_interceptor import CapturedHTTPCall, UIInteraction

from .models import (
    Correlation,
    CorrelationGraph,
    CorrelationScore,
    ParallelGroup,
    CorrelationAnalysis,
    CorrelationConfidenceLevel,
    CallDependency,
)


class TimingCorrelator:
    """Correlate UI actions with API calls using timing"""

    # Configuration
    TIMEOUT_MS = 5000  # API call must happen within 5 seconds of UI action
    GROUPING_THRESHOLD_MS = 500  # Group calls within 500ms together
    TIMING_PROXIMITY_THRESHOLD_MS = 100  # Very close timing

    def correlate_by_timing(
        self, ui_action: UIInteraction, api_calls: List[CapturedHTTPCall]
    ) -> List[Correlation]:
        """Find API calls triggered by UI action using timing"""
        correlations = []

        # Find API calls that happened after the UI action
        relevant_calls = [
            call
            for call in api_calls
            if (
                ui_action.timestamp < call.timestamp
                and self._is_within_timeout(ui_action.timestamp, call.timestamp)
            )
        ]

        if not relevant_calls:
            return correlations

        # Sort by timestamp
        relevant_calls.sort(key=lambda c: c.timestamp)

        # Group calls that happened close together
        grouped_calls = self._group_calls_by_timing(relevant_calls)

        for group in grouped_calls:
            confidence = self._calculate_confidence(ui_action, group)

            correlation = Correlation(
                ui_action_id=ui_action.id,
                api_call_ids=[call.id for call in group],
                causality_confidence=confidence,
                execution_order=[call.id for call in group],
                delay_ms=self._calculate_delay(ui_action.timestamp, group[0].timestamp),
                correlation_method="timing",
                total_duration_ms=self._calculate_total_duration(group),
                successful=all(c.response_status < 400 for c in group if c.response_status > 0),
            )

            correlations.append(correlation)

        return correlations

    def _is_within_timeout(self, ui_time: datetime, call_time: datetime) -> bool:
        """Check if API call is within timeout window"""
        delta = (call_time - ui_time).total_seconds() * 1000
        return 0 <= delta < self.TIMEOUT_MS

    def _group_calls_by_timing(
        self, calls: List[CapturedHTTPCall]
    ) -> List[List[CapturedHTTPCall]]:
        """Group API calls that likely belong to same UI action"""
        if not calls:
            return []

        groups = [[calls[0]]]

        for call in calls[1:]:
            last_call = groups[-1][-1]
            time_diff = (call.timestamp - last_call.timestamp).total_seconds() * 1000

            if time_diff < self.GROUPING_THRESHOLD_MS:
                groups[-1].append(call)
            else:
                groups.append([call])

        return groups

    def _calculate_confidence(
        self, ui_action: UIInteraction, api_calls: List[CapturedHTTPCall]
    ) -> float:
        """Calculate confidence score for correlation"""
        score = CorrelationScore()

        # Timing proximity factor
        min_delay = min(
            (call.timestamp - ui_action.timestamp).total_seconds() * 1000
            for call in api_calls
        )

        if min_delay <= self.TIMING_PROXIMITY_THRESHOLD_MS:
            score.proximity_factor = 1.0
        elif min_delay <= 1000:
            score.proximity_factor = 0.8
        elif min_delay <= 2000:
            score.proximity_factor = 0.6
        else:
            score.proximity_factor = 0.4

        score.timing_score = score.proximity_factor

        # Number of calls factor (single call is more confident)
        if len(api_calls) == 1:
            score.count_factor = 1.0
        elif len(api_calls) <= 3:
            score.count_factor = 0.9
        else:
            score.count_factor = 0.75

        # Pattern matching
        if self._matches_ui_intent(ui_action, api_calls):
            score.pattern_match_score = 0.95
        else:
            score.pattern_match_score = 0.5

        # Calculate final score
        score.final_score = min(
            1.0,
            (score.timing_score * 0.5 + score.pattern_match_score * 0.3 + score.count_factor * 0.2),
        )

        return score.final_score

    def _matches_ui_intent(
        self, ui_action: UIInteraction, api_calls: List[CapturedHTTPCall]
    ) -> bool:
        """Check if API calls match the UI action's intent"""
        # Map UI action types to expected HTTP methods
        intent_patterns = {
            "click": ["POST", "PUT", "DELETE", "GET"],
            "fill": ["GET"],
            "navigate": ["GET"],
            "submit": ["POST", "PUT"],
            "select": ["GET"],
        }

        expected_methods = intent_patterns.get(ui_action.type, ["GET"])
        actual_methods = {call.method for call in api_calls}

        # If at least one call matches the expected pattern
        return bool(actual_methods & set(expected_methods))

    @staticmethod
    def _calculate_delay(ui_time: datetime, first_call_time: datetime) -> int:
        """Calculate delay between UI action and first API call"""
        return int((first_call_time - ui_time).total_seconds() * 1000)

    @staticmethod
    def _calculate_total_duration(api_calls: List[CapturedHTTPCall]) -> int:
        """Calculate total duration for all API calls"""
        if not api_calls:
            return 0

        sorted_calls = sorted(api_calls, key=lambda c: c.timestamp)
        first_time = sorted_calls[0].timestamp
        last_call = sorted_calls[-1]
        last_time = last_call.timestamp + timedelta(milliseconds=last_call.duration_ms)

        return int((last_time - first_time).total_seconds() * 1000)


class ContentCorrelator:
    """Correlate UI actions with API calls based on content matching"""

    def correlate_by_content(
        self, ui_action: UIInteraction, api_calls: List[CapturedHTTPCall]
    ) -> List[Correlation]:
        """Find API calls that contain data from UI action"""
        correlations = []

        if not ui_action.value:
            return correlations

        for call in api_calls:
            if self._contains_value(call, ui_action.value):
                # High confidence if content matches
                correlation = Correlation(
                    ui_action_id=ui_action.id,
                    api_call_ids=[call.id],
                    causality_confidence=0.9,
                    execution_order=[call.id],
                    correlation_method="content",
                )

                correlations.append(correlation)

        return correlations

    @staticmethod
    def _contains_value(call: CapturedHTTPCall, value: str) -> bool:
        """Check if API call contains the value from UI action"""
        # Check in URL
        if value.lower() in call.url.lower():
            return True

        # Check in query params
        for param_value in call.query_params.values():
            if value.lower() in str(param_value).lower():
                return True

        # Check in request body
        if call.request_body and value.lower() in call.request_body.lower():
            return True

        return False


class CausalityGraphBuilder:
    """Build dependency graph of API calls"""

    def build_graph(self, correlations: List[Correlation]) -> CorrelationGraph:
        """Build complete causality graph"""
        # Count unique API calls that have been correlated
        unique_correlated_calls = set()
        for correlation in correlations:
            unique_correlated_calls.update(correlation.api_call_ids)

        graph = CorrelationGraph(
            correlations=correlations,
            total_api_calls=sum(len(c.api_call_ids) for c in correlations),
            correlated_calls=len(unique_correlated_calls),
            average_confidence=(
                sum(c.causality_confidence for c in correlations) / len(correlations)
                if correlations
                else 0.0
            ),
        )

        # Find causality chains
        graph.causality_chains = self._find_chains(correlations)

        # Find parallel groups
        graph.parallel_groups = self._find_parallel_groups(correlations)

        # Find critical paths (main user flows)
        graph.critical_paths = self._find_critical_paths(correlations)

        return graph

    @staticmethod
    def _find_chains(correlations: List[Correlation]) -> List[List[str]]:
        """Find sequential chains of API calls"""
        chains = []

        for correlation in correlations:
            # Each correlation's execution_order is a potential chain
            if len(correlation.execution_order) > 1:
                chains.append(correlation.execution_order)

        return chains

    @staticmethod
    def _find_parallel_groups(correlations: List[Correlation]) -> List[List[str]]:
        """Find API calls that run in parallel"""
        parallel_groups = []

        for correlation in correlations:
            # Calls within the same correlation that happen close together
            if len(correlation.api_call_ids) > 1:
                parallel_groups.append(correlation.api_call_ids)

        return parallel_groups

    @staticmethod
    def _find_critical_paths(correlations: List[Correlation]) -> List[List[str]]:
        """Find main user flows (critical paths)"""
        # Sort by confidence and return top paths
        sorted_correlations = sorted(
            correlations, key=lambda c: c.causality_confidence, reverse=True
        )

        paths = []
        for correlation in sorted_correlations[:5]:  # Top 5 paths
            if correlation.execution_order:
                paths.append(correlation.execution_order)

        return paths


class CorrelationEngine:
    """Main Correlation Engine - Coordinates all correlation analysis"""

    def __init__(self):
        self.timing_correlator = TimingCorrelator()
        self.content_correlator = ContentCorrelator()
        self.graph_builder = CausalityGraphBuilder()

    def correlate_all(
        self, ui_interactions: List[UIInteraction], api_calls: List[CapturedHTTPCall]
    ) -> CorrelationGraph:
        """Correlate all UI actions with API calls"""
        correlations = []

        for ui_action in ui_interactions:
            # Try timing-based correlation first
            timing_correlations = self.timing_correlator.correlate_by_timing(
                ui_action, api_calls
            )
            correlations.extend(timing_correlations)

            # Also try content-based correlation
            content_correlations = self.content_correlator.correlate_by_content(
                ui_action, api_calls
            )

            # Merge with timing correlations if they overlap
            for content_corr in content_correlations:
                # Check if already in timing correlations
                if not any(
                    tc.api_call_ids == content_corr.api_call_ids for tc in timing_correlations
                ):
                    correlations.append(content_corr)

        # Build the correlation graph
        graph = self.graph_builder.build_graph(correlations)

        # Analyze for orphaned calls and unexplained actions
        graph = self._analyze_orphans(graph, ui_interactions, api_calls)

        return graph

    def _analyze_orphans(
        self,
        graph: CorrelationGraph,
        ui_interactions: List[UIInteraction],
        api_calls: List[CapturedHTTPCall],
    ) -> CorrelationGraph:
        """Find orphaned API calls and unexplained UI actions"""
        # Find orphaned API calls (not correlated with any UI action)
        correlated_call_ids = set()
        for correlation in graph.correlations:
            correlated_call_ids.update(correlation.api_call_ids)

        orphaned_calls = [
            call.id for call in api_calls if call.id not in correlated_call_ids
        ]
        graph.orphaned_api_calls = orphaned_calls
        graph.uncorrelated_calls = len(orphaned_calls)

        # Find unexplained UI actions (no API calls)
        correlated_ui_ids = {c.ui_action_id for c in graph.correlations}
        unexplained_actions = [
            action.id for action in ui_interactions if action.id not in correlated_ui_ids
        ]
        graph.unexplained_ui_actions = unexplained_actions

        return graph

    def generate_analysis(self, graph: CorrelationGraph) -> CorrelationAnalysis:
        """Generate high-level analysis of correlations"""
        analysis = CorrelationAnalysis(total_correlations=len(graph.correlations))

        # Count by confidence level
        for correlation in graph.correlations:
            if correlation.causality_confidence >= 0.7:
                analysis.high_confidence_count += 1
            elif correlation.causality_confidence >= 0.4:
                analysis.medium_confidence_count += 1
            else:
                analysis.low_confidence_count += 1

        # Timing analysis
        delays = [c.delay_ms for c in graph.correlations if c.delay_ms > 0]
        if delays:
            analysis.average_api_delay_ms = int(sum(delays) / len(delays))
            analysis.max_api_delay_ms = max(delays)
            analysis.min_api_delay_ms = min(delays)

        # Flow analysis
        if graph.causality_chains:
            analysis.primary_flow = graph.causality_chains[0]
            analysis.alternative_flows = graph.causality_chains[1:]

        # Issues
        analysis.orphaned_api_calls = graph.orphaned_api_calls
        analysis.unexplained_ui_actions = graph.unexplained_ui_actions

        return analysis

    def find_dependencies(self, graph: CorrelationGraph) -> List[CallDependency]:
        """Find dependencies between API calls"""
        dependencies = []

        # For now, we detect dependencies based on execution order within correlations
        for correlation in graph.correlations:
            execution_order = correlation.execution_order
            if len(execution_order) > 1:
                for i in range(len(execution_order) - 1):
                    source_id = execution_order[i]
                    dependent_id = execution_order[i + 1]

                    # Calls that execute sequentially might have output dependency
                    dependency = CallDependency(
                        source_call_id=source_id,
                        dependent_call_id=dependent_id,
                        dependency_type="output_data",
                        confidence=0.7,  # Moderate confidence
                    )
                    dependencies.append(dependency)

        return dependencies

    def group_parallel_calls(
        self, correlations: List[Correlation]
    ) -> List[ParallelGroup]:
        """Group API calls that execute in parallel"""
        groups = []

        for correlation in correlations:
            if len(correlation.api_call_ids) > 1:
                # All calls in a correlation are considered parallel
                group = ParallelGroup(
                    call_ids=correlation.api_call_ids,
                    start_time_ms=0,  # Would need actual timing data
                    end_time_ms=correlation.total_duration_ms,
                    ui_action_ids=[correlation.ui_action_id],
                )
                groups.append(group)

        return groups

    def generate_flow_summary(self, graph: CorrelationGraph) -> Dict[str, any]:
        """Generate a human-readable flow summary"""
        summary = {
            "total_ui_actions": len(set(c.ui_action_id for c in graph.correlations)),
            "total_api_calls": graph.total_api_calls,
            "correlation_ratio": (
                graph.correlated_calls / graph.total_api_calls
                if graph.total_api_calls > 0
                else 0
            ),
            "average_confidence": graph.average_confidence,
            "primary_flow_length": len(graph.critical_paths[0]) if graph.critical_paths else 0,
            "parallel_call_groups": len(graph.parallel_groups),
            "orphaned_calls": len(graph.orphaned_api_calls),
            "unexplained_actions": len(graph.unexplained_ui_actions),
        }

        return summary
