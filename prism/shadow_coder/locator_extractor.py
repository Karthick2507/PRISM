"""Extract optimal locators from recorded events."""
import logging
import re
from typing import Optional, List
from prism.browser.page import PageEvent
from prism.core.ml import LocatorRanker

logger = logging.getLogger(__name__)


class LocatorExtractor:
    """Extract and rank locators from page events."""

    def __init__(self, use_ml_ranking: bool = True):
        """Initialize locator extractor.

        Args:
            use_ml_ranking: Use ML model to rank alternatives
        """
        self.use_ml_ranking = use_ml_ranking
        self.ranker = LocatorRanker() if use_ml_ranking else None

    def extract_locators(self, event: PageEvent) -> List[tuple]:
        """Extract all possible locators from event.

        Returns:
            List of (locator_type, locator_value) tuples
        """
        locators = []

        # Extract from event locator
        if event.locator_type and event.locator_value:
            locators.append((event.locator_type, event.locator_value))

        # Generate alternative locators
        alternatives = self._generate_alternatives(event)
        locators.extend(alternatives)

        # Remove duplicates while preserving order
        seen = set()
        unique_locators = []
        for loc in locators:
            if loc not in seen:
                seen.add(loc)
                unique_locators.append(loc)

        return unique_locators

    def rank_locators(self, event: PageEvent) -> List[tuple]:
        """Extract and rank locators by quality.

        Returns:
            List of (locator_type, locator_value) sorted by quality
        """
        locators = self.extract_locators(event)

        if not self.use_ml_ranking or not self.ranker:
            return locators

        # Use ML ranker if available
        try:
            ranked = self.ranker.rank_locators(locators, top_k=len(locators))
            return [(t, v) for t, v, _ in ranked]
        except Exception as e:
            logger.debug(f"ML ranking failed, returning default order: {e}")
            return locators

    def get_best_locator(self, event: PageEvent) -> Optional[tuple]:
        """Get best single locator from event.

        Returns:
            Best (locator_type, locator_value) tuple or None
        """
        ranked = self.rank_locators(event)
        return ranked[0] if ranked else None

    def _generate_alternatives(self, event: PageEvent) -> List[tuple]:
        """Generate alternative locators for event.

        Returns:
            List of alternative locators
        """
        alternatives = []

        # By element text
        if event.element_text:
            alternatives.append(("text", event.element_text))
            alternatives.append(("xpath", f"//{event.element_tag or '*'}[contains(text(), '{event.element_text}')]"))

        # By element tag + text (if no ID or specific selector)
        if event.element_tag and event.element_text:
            alternatives.append(("xpath", f"//{ event.element_tag}[text()='{event.element_text}']"))

        # By position (last resort)
        if event.element_tag:
            alternatives.append(("xpath", f"//{event.element_tag}[last()]"))

        # By data-* attributes (if any)
        if event.metadata.get("data_attributes"):
            for attr, value in event.metadata["data_attributes"].items():
                alternatives.append(("xpath", f"//[{attr}='{value}']"))

        # By aria-label
        if event.metadata.get("aria_label"):
            alternatives.append(("aria-label", event.metadata["aria_label"]))

        # By class names
        if event.metadata.get("classes"):
            classes = event.metadata["classes"]
            if classes:
                # Try primary class
                primary_class = classes[0]
                alternatives.append(("class", primary_class))
                # Try class combination
                if len(classes) > 1:
                    alternatives.append(("css", f".{'.'.join(classes[:2])}"))

        return alternatives

    def _build_xpath_by_hierarchy(self, event: PageEvent) -> Optional[str]:
        """Build XPath using element hierarchy.

        Returns:
            XPath string or None
        """
        if not event.element_tag:
            return None

        path = f"//{event.element_tag}"

        # Add predicates
        predicates = []

        if event.element_text:
            predicates.append(f"contains(text(), '{event.element_text}')")

        if event.metadata.get("class"):
            class_val = event.metadata["class"]
            predicates.append(f"contains(@class, '{class_val}')")

        if predicates:
            path += f"[{' and '.join(predicates)}]"

        return path


class LocatorQuality:
    """Assess quality of locators."""

    @staticmethod
    def score_locator(locator_type: str, locator_value: str) -> float:
        """Score locator quality (0.0-1.0).

        Args:
            locator_type: Type of locator
            locator_value: Locator value

        Returns:
            Quality score
        """
        score = 0.0

        # Type scores
        type_scores = {
            "id": 1.0,
            "data-testid": 0.95,
            "aria-label": 0.9,
            "css": 0.7,
            "xpath": 0.6,
            "text": 0.5,
            "class": 0.4,
            "name": 0.4,
        }

        score = type_scores.get(locator_type, 0.3)

        # Adjust based on specificity
        if locator_type == "xpath":
            # Count predicates
            predicate_count = locator_value.count("[")
            score += min(predicate_count * 0.1, 0.3)

        elif locator_type == "css":
            # Count selectors
            selector_count = locator_value.count(" ")
            score += min(selector_count * 0.05, 0.2)

        # Length penalty (avoid overly long selectors)
        if len(locator_value) > 200:
            score -= 0.1
        elif len(locator_value) > 100:
            score -= 0.05

        return max(0.0, min(score, 1.0))  # Clamp to 0-1
