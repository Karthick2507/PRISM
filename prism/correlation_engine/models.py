"""Data models for Correlation Engine (FLAW #12)"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class CorrelationConfidenceLevel(Enum):
    """Confidence levels for correlations"""
    VERY_HIGH = 0.9  # 0.9-1.0
    HIGH = 0.7  # 0.7-0.9
    MEDIUM = 0.5  # 0.5-0.7
    LOW = 0.3  # 0.3-0.5
    VERY_LOW = 0.0  # 0.0-0.3


@dataclass
class Correlation:
    """Links UI action to API calls it triggered"""
    ui_action_id: str  # Which UI action
    api_call_ids: List[str] = field(default_factory=list)  # Which API calls it triggered
    causality_confidence: float = 0.0  # 0.0-1.0 confidence score
    execution_order: List[str] = field(default_factory=list)  # Order of API calls
    delay_ms: int = 0  # Time between UI action and first API call
    correlation_method: str = "timing"  # timing, content, hybrid
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Additional details
    total_duration_ms: int = 0  # Total time for all API calls
    successful: bool = True  # All API calls succeeded
    error_details: Optional[str] = None  # Details if any call failed


@dataclass
class CorrelationScore:
    """Scoring details for a correlation"""
    timing_score: float = 0.0  # 0.0-1.0
    proximity_factor: float = 1.0  # How close is timing
    count_factor: float = 1.0  # Single call vs multiple
    content_match_score: float = 0.0  # 0.0-1.0
    pattern_match_score: float = 0.0  # 0.0-1.0
    final_score: float = 0.0  # Combined score


@dataclass
class CorrelationGraph:
    """Complete correlation graph showing all relationships"""
    correlations: List[Correlation] = field(default_factory=list)
    causality_chains: List[List[str]] = field(default_factory=list)  # Sequential API calls
    parallel_groups: List[List[str]] = field(default_factory=list)  # Parallel API calls

    # Statistics
    total_ui_actions: int = 0
    total_api_calls: int = 0
    correlated_calls: int = 0
    uncorrelated_calls: int = 0
    average_confidence: float = 0.0

    # Analysis
    critical_paths: List[List[str]] = field(default_factory=list)  # Main user flows


@dataclass
class CallDependency:
    """Represents dependency between API calls"""
    source_call_id: str  # First call
    dependent_call_id: str  # Call that depends on first
    dependency_type: str  # output_data, timing, shared_resource
    confidence: float = 0.0  # 0.0-1.0
    description: Optional[str] = None


@dataclass
class ParallelGroup:
    """Represents a group of parallel API calls"""
    call_ids: List[str] = field(default_factory=list)
    start_time_ms: int = 0
    end_time_ms: int = 0
    ui_action_ids: List[str] = field(default_factory=list)  # Which UI actions triggered them


@dataclass
class CorrelationAnalysis:
    """High-level analysis of correlations"""
    total_correlations: int = 0
    high_confidence_count: int = 0  # >= 0.7
    medium_confidence_count: int = 0  # 0.4-0.7
    low_confidence_count: int = 0  # < 0.4

    # Flow analysis
    primary_flow: Optional[List[str]] = None  # Main user flow
    alternative_flows: List[List[str]] = field(default_factory=list)
    edge_cases: List[str] = field(default_factory=list)

    # Timing analysis
    average_api_delay_ms: int = 0  # Avg ms between UI action and first API call
    max_api_delay_ms: int = 0
    min_api_delay_ms: int = 0

    # Issues found
    orphaned_api_calls: List[str] = field(default_factory=list)  # Calls without UI trigger
    unexplained_ui_actions: List[str] = field(default_factory=list)  # UI actions with no API calls
