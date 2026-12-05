"""Find alternative locators for failed tests."""
import logging
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class LocatorCandidate:
    """Alternative locator candidate."""
    locator_type: str
    locator_value: str
    score: float
    success_rate: float
    source: str = "registry"


class LocatorFinder:
    """Find alternative locators for failed tests."""

    def __init__(self, registry=None, ranker=None):
        """Initialize locator finder.

        Args:
            registry: Optional LocatorRegistry instance
            ranker: Optional LocatorRanker for ML ranking
        """
        self.registry = registry
        self.ranker = ranker
        self.candidates_cache: Dict[Tuple[str, str], List[LocatorCandidate]] = {}

    def find_alternatives(
        self,
        original_locator_type: str,
        original_locator_value: str,
        page_name: Optional[str] = None,
        limit: int = 5
    ) -> List[LocatorCandidate]:
        """Find alternative locators for a failed locator.

        Args:
            original_locator_type: Type of original failed locator
            original_locator_value: Value of original failed locator
            page_name: Optional page name for context
            limit: Maximum number of candidates to return

        Returns:
            List of alternative locator candidates ranked by score
        """
        cache_key = (original_locator_type, original_locator_value)

        if cache_key in self.candidates_cache:
            logger.debug(f"Returning cached alternatives for {cache_key}")
            return self.candidates_cache[cache_key][:limit]

        candidates = []

        if self.registry:
            # Find from registry
            candidates.extend(self._find_from_registry(
                original_locator_type,
                original_locator_value,
                page_name
            ))

        # Rank candidates
        if self.ranker:
            candidates = self._rank_candidates(candidates)
        else:
            # Fallback: sort by success rate
            candidates.sort(key=lambda x: x.success_rate, reverse=True)

        # Cache results
        self.candidates_cache[cache_key] = candidates

        logger.info(f"Found {len(candidates)} alternatives for {original_locator_type}:{original_locator_value}")

        return candidates[:limit]

    def _find_from_registry(
        self,
        original_type: str,
        original_value: str,
        page_name: Optional[str] = None
    ) -> List[LocatorCandidate]:
        """Find alternative locators from registry.

        Args:
            original_type: Original locator type
            original_value: Original locator value
            page_name: Optional page name

        Returns:
            List of candidate locators from registry
        """
        candidates = []

        try:
            with self.registry.db.connect() as conn:
                # Get alternative locators for same element
                query = """
                    SELECT DISTINCT
                        locator_type, locator_value,
                        success_rate, success_count, failure_count,
                        page_name
                    FROM locators
                    WHERE is_active = 1
                    AND (locator_type != ? OR locator_value != ?)
                """
                params = [original_type, original_value]

                # Filter by page if provided
                if page_name:
                    query += " AND page_name = ?"
                    params.append(page_name)

                query += " ORDER BY success_rate DESC"

                cursor = conn.execute(query, params)
                rows = cursor.fetchall()

                for row in rows:
                    # Skip exact duplicates
                    if (row["locator_type"] == original_type and
                        row["locator_value"] == original_value):
                        continue

                    # Only include locators with reasonable success rate
                    if row["success_rate"] < 0.3:
                        continue

                    candidate = LocatorCandidate(
                        locator_type=row["locator_type"],
                        locator_value=row["locator_value"],
                        score=row["success_rate"],  # Will be updated by ranker
                        success_rate=row["success_rate"],
                        source="registry"
                    )

                    candidates.append(candidate)

        except Exception as e:
            logger.error(f"Failed to find alternatives from registry: {e}")

        return candidates

    def _rank_candidates(self, candidates: List[LocatorCandidate]) -> List[LocatorCandidate]:
        """Rank candidates using ML ranker.

        Args:
            candidates: List of candidate locators

        Returns:
            Ranked list of candidates
        """
        ranked = []

        try:
            for candidate in candidates:
                # Use ranker to get ML score
                ml_score = self.ranker.rank_locator(
                    candidate.locator_type,
                    candidate.locator_value
                )

                # Combine ML score with success rate
                # Weight: 60% ML score, 40% success rate
                combined_score = (0.6 * ml_score) + (0.4 * candidate.success_rate)
                candidate.score = combined_score

                ranked.append(candidate)

        except Exception as e:
            logger.error(f"Failed to rank candidates: {e}")
            # Fallback: use original candidates
            return candidates

        # Sort by score
        ranked.sort(key=lambda x: x.score, reverse=True)

        return ranked

    def get_best_alternative(
        self,
        original_locator_type: str,
        original_locator_value: str,
        page_name: Optional[str] = None,
        min_score: float = 0.5
    ) -> Optional[LocatorCandidate]:
        """Get the best alternative locator.

        Args:
            original_locator_type: Type of original failed locator
            original_locator_value: Value of original failed locator
            page_name: Optional page name
            min_score: Minimum score threshold

        Returns:
            Best alternative or None if no good match found
        """
        alternatives = self.find_alternatives(
            original_locator_type,
            original_locator_value,
            page_name,
            limit=1
        )

        if alternatives and alternatives[0].score >= min_score:
            return alternatives[0]

        return None

    def clear_cache(self):
        """Clear the candidates cache."""
        self.candidates_cache.clear()
        logger.debug("Cleared locator candidates cache")

    def print_candidates(self, candidates: List[LocatorCandidate]):
        """Print candidate locators.

        Args:
            candidates: List of candidates to print
        """
        print("\n" + "=" * 80)
        print("ALTERNATIVE LOCATOR CANDIDATES")
        print("=" * 80)

        for i, candidate in enumerate(candidates, 1):
            print(f"\n{i}. {candidate.locator_type}:{candidate.locator_value}")
            print(f"   Score: {candidate.score:.3f}")
            print(f"   Success Rate: {candidate.success_rate:.1%}")
            print(f"   Source: {candidate.source}")

        print("=" * 80)
