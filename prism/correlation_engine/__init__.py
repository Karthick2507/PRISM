"""Correlation Engine (FLAW #12) - Links UI actions with API calls"""

from .models import (
    Correlation,
    CorrelationGraph,
    CorrelationScore,
    ParallelGroup,
    CorrelationAnalysis,
    CallDependency,
    CorrelationConfidenceLevel,
)
from .engine import (
    CorrelationEngine,
    TimingCorrelator,
    ContentCorrelator,
    CausalityGraphBuilder,
)

__all__ = [
    "CorrelationEngine",
    "TimingCorrelator",
    "ContentCorrelator",
    "CausalityGraphBuilder",
    "Correlation",
    "CorrelationGraph",
    "CorrelationScore",
    "ParallelGroup",
    "CorrelationAnalysis",
    "CallDependency",
    "CorrelationConfidenceLevel",
]
