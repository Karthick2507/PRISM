"""Performance metrics tracking."""
import logging
import time
from dataclasses import dataclass, field
from typing import Dict, List
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class MetricsSnapshot:
    """Snapshot of performance metrics."""
    action: str
    execution_time_ms: float
    success: bool
    timestamp: float = field(default_factory=time.time)


class PerformanceMetrics:
    """Track performance metrics for browser interactions."""

    def __init__(self):
        """Initialize metrics tracker."""
        self.snapshots: List[MetricsSnapshot] = []
        self.action_stats: Dict[str, Dict] = defaultdict(lambda: {
            "count": 0,
            "total_time": 0.0,
            "min_time": float('inf'),
            "max_time": 0.0,
            "success_count": 0,
            "failure_count": 0,
        })

    def record(self, action: str, execution_time_ms: float, success: bool = True):
        """Record a metric.

        Args:
            action: Action type (click, fill, get_text, etc.)
            execution_time_ms: Execution time in milliseconds
            success: Whether action succeeded
        """
        snapshot = MetricsSnapshot(
            action=action,
            execution_time_ms=execution_time_ms,
            success=success
        )
        self.snapshots.append(snapshot)

        # Update stats
        stats = self.action_stats[action]
        stats["count"] += 1
        stats["total_time"] += execution_time_ms
        stats["min_time"] = min(stats["min_time"], execution_time_ms)
        stats["max_time"] = max(stats["max_time"], execution_time_ms)

        if success:
            stats["success_count"] += 1
        else:
            stats["failure_count"] += 1

    def get_stats(self, action: str = None) -> Dict:
        """Get statistics.

        Args:
            action: Specific action to get stats for, or None for all

        Returns:
            Statistics dictionary
        """
        if action:
            stats = self.action_stats.get(action, {})
            if stats.get("count", 0) > 0:
                return {
                    "action": action,
                    "count": stats["count"],
                    "total_time_ms": stats["total_time"],
                    "avg_time_ms": stats["total_time"] / stats["count"],
                    "min_time_ms": stats["min_time"],
                    "max_time_ms": stats["max_time"],
                    "success_rate": stats["success_count"] / stats["count"],
                    "success_count": stats["success_count"],
                    "failure_count": stats["failure_count"],
                }
            return {}

        # Return all stats
        all_stats = {}
        for action, stats in self.action_stats.items():
            if stats.get("count", 0) > 0:
                all_stats[action] = {
                    "count": stats["count"],
                    "total_time_ms": stats["total_time"],
                    "avg_time_ms": stats["total_time"] / stats["count"],
                    "min_time_ms": stats["min_time"],
                    "max_time_ms": stats["max_time"],
                    "success_rate": stats["success_count"] / stats["count"],
                }

        return all_stats

    def get_total_time_ms(self) -> float:
        """Get total execution time.

        Returns:
            Total time in milliseconds
        """
        return sum(snapshot.execution_time_ms for snapshot in self.snapshots)

    def get_total_actions(self) -> int:
        """Get total number of actions."""
        return len(self.snapshots)

    def get_success_rate(self) -> float:
        """Get overall success rate.

        Returns:
            Success rate (0.0-1.0)
        """
        if not self.snapshots:
            return 0.0

        success_count = sum(1 for s in self.snapshots if s.success)
        return success_count / len(self.snapshots)

    def print_report(self):
        """Print metrics report."""
        print("\n" + "=" * 80)
        print("PERFORMANCE METRICS REPORT")
        print("=" * 80)

        print(f"\nTotal Actions: {self.get_total_actions()}")
        print(f"Total Time: {self.get_total_time_ms():.2f}ms")
        print(f"Overall Success Rate: {self.get_success_rate():.1%}")

        print("\nPer-Action Statistics:")
        print("-" * 80)

        for action, stats in sorted(self.action_stats.items()):
            if stats.get("count", 0) > 0:
                avg_time = stats["total_time"] / stats["count"]
                success_rate = stats["success_count"] / stats["count"]

                print(f"\n{action}:")
                print(f"  Count: {stats['count']}")
                print(f"  Avg Time: {avg_time:.2f}ms (min: {stats['min_time']:.2f}ms, max: {stats['max_time']:.2f}ms)")
                print(f"  Success Rate: {success_rate:.1%} ({stats['success_count']} / {stats['count']})")

        print("\n" + "=" * 80)

    def reset(self):
        """Reset all metrics."""
        self.snapshots = []
        self.action_stats = defaultdict(lambda: {
            "count": 0,
            "total_time": 0.0,
            "min_time": float('inf'),
            "max_time": 0.0,
            "success_count": 0,
            "failure_count": 0,
        })
        logger.info("Metrics reset")
