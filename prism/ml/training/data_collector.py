"""Collect training data from locator registry."""
import logging
from typing import List, Tuple, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class TrainingRecord:
    """Single training record."""
    locator_type: str
    locator_value: str
    success: bool
    success_rate: float
    age_days: int
    page_name: Optional[str] = None


class TrainingDataCollector:
    """Collect training data from registry."""

    def __init__(self, registry):
        """Initialize collector.

        Args:
            registry: LocatorRegistry instance
        """
        self.registry = registry
        self.records: List[TrainingRecord] = []

    def collect_all(self, min_success_rate: float = 0.0) -> List[TrainingRecord]:
        """Collect all training data from registry.

        Args:
            min_success_rate: Filter by minimum success rate

        Returns:
            List of training records
        """
        self.records = []

        try:
            with self.registry.db.connect() as conn:
                # Get all locators with their stats
                cursor = conn.execute(
                    """SELECT
                       id, locator_type, locator_value,
                       success_rate, success_count, failure_count,
                       created_at, page_name
                       FROM locators
                       WHERE is_active = 1
                       ORDER BY success_rate DESC"""
                )

                rows = cursor.fetchall()

                for row in rows:
                    success = row["success_count"] > row["failure_count"]

                    # Filter by minimum success rate
                    if row["success_rate"] < min_success_rate:
                        continue

                    # Calculate age in days
                    from datetime import datetime
                    created = datetime.fromisoformat(row["created_at"])
                    age_days = (datetime.now() - created).days

                    record = TrainingRecord(
                        locator_type=row["locator_type"],
                        locator_value=row["locator_value"],
                        success=success,
                        success_rate=row["success_rate"],
                        age_days=age_days,
                        page_name=row["page_name"]
                    )

                    self.records.append(record)

                logger.info(f"Collected {len(self.records)} training records")
                return self.records

        except Exception as e:
            logger.error(f"Failed to collect training data: {e}")
            return []

    def collect_by_page(self, page_name: str) -> List[TrainingRecord]:
        """Collect training data for specific page.

        Args:
            page_name: Page name to filter by

        Returns:
            List of training records for page
        """
        self.records = []

        try:
            with self.registry.db.connect() as conn:
                cursor = conn.execute(
                    """SELECT
                       id, locator_type, locator_value,
                       success_rate, success_count, failure_count,
                       created_at, page_name
                       FROM locators
                       WHERE is_active = 1 AND page_name = ?
                       ORDER BY success_rate DESC""",
                    (page_name,)
                )

                rows = cursor.fetchall()

                for row in rows:
                    success = row["success_count"] > row["failure_count"]

                    from datetime import datetime
                    created = datetime.fromisoformat(row["created_at"])
                    age_days = (datetime.now() - created).days

                    record = TrainingRecord(
                        locator_type=row["locator_type"],
                        locator_value=row["locator_value"],
                        success=success,
                        success_rate=row["success_rate"],
                        age_days=age_days,
                        page_name=row["page_name"]
                    )

                    self.records.append(record)

                logger.info(f"Collected {len(self.records)} records for page {page_name}")
                return self.records

        except Exception as e:
            logger.error(f"Failed to collect data for page {page_name}: {e}")
            return []

    def collect_by_success_threshold(self, min_success_rate: float = 0.5) -> Tuple[List[TrainingRecord], List[TrainingRecord]]:
        """Collect training data split by success threshold.

        Args:
            min_success_rate: Threshold for success (default 50%)

        Returns:
            Tuple of (successful_records, failed_records)
        """
        self.collect_all()

        successful = [r for r in self.records if r.success_rate >= min_success_rate]
        failed = [r for r in self.records if r.success_rate < min_success_rate]

        logger.info(f"Split data: {len(successful)} successful, {len(failed)} failed")
        return successful, failed

    def get_stats(self) -> dict:
        """Get statistics about collected data.

        Returns:
            Statistics dictionary
        """
        if not self.records:
            return {}

        total = len(self.records)
        successful = sum(1 for r in self.records if r.success)

        success_rates = [r.success_rate for r in self.records]
        ages = [r.age_days for r in self.records]

        type_counts = {}
        for r in self.records:
            type_counts[r.locator_type] = type_counts.get(r.locator_type, 0) + 1

        return {
            "total_records": total,
            "successful_records": successful,
            "failed_records": total - successful,
            "success_rate_overall": successful / total if total > 0 else 0,
            "avg_success_rate": sum(success_rates) / len(success_rates) if success_rates else 0,
            "avg_age_days": sum(ages) / len(ages) if ages else 0,
            "locator_type_distribution": type_counts,
        }

    def print_stats(self):
        """Print data collection statistics."""
        stats = self.get_stats()

        print("\n" + "=" * 80)
        print("TRAINING DATA COLLECTION STATISTICS")
        print("=" * 80)

        print(f"\nTotal Records: {stats.get('total_records', 0)}")
        print(f"Successful: {stats.get('successful_records', 0)} ({stats.get('success_rate_overall', 0):.1%})")
        print(f"Failed: {stats.get('failed_records', 0)}")

        print(f"\nAverage Success Rate: {stats.get('avg_success_rate', 0):.1%}")
        print(f"Average Locator Age: {stats.get('avg_age_days', 0):.1f} days")

        print("\nLocator Type Distribution:")
        for loc_type, count in stats.get('locator_type_distribution', {}).items():
            pct = count / stats.get('total_records', 1) * 100
            print(f"  {loc_type:15} {count:4} ({pct:5.1f}%)")

        print("=" * 80)
