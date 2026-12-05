"""Feature extraction for locator ranking ML model."""
from dataclasses import dataclass, field
from typing import Dict, List
import re
from datetime import datetime


@dataclass
class LocatorFeatures:
    """Features extracted from a locator."""
    # Locator properties
    locator_type: str
    locator_value: str

    # Engineered features
    features: Dict[str, float] = field(default_factory=dict)
    target: float = 0.0  # 1.0 if successful, 0.0 if failed

    def __post_init__(self):
        """Initialize feature dictionary."""
        if not self.features:
            self.features = {}


class FeatureExtractor:
    """Extract features from locators for ML model."""

    # Locator type mappings
    LOCATOR_TYPES = {
        "id": 1,
        "css": 2,
        "xpath": 3,
        "text": 4,
        "aria-label": 5,
        "data-testid": 6,
        "class": 7,
        "name": 8,
        "placeholder": 9,
        "value": 10,
    }

    @classmethod
    def extract_features(
        cls,
        locator_type: str,
        locator_value: str,
        success_history: float = 0.5,
        age_days: int = 1,
        page_stability: float = 0.8,
        element_visibility: bool = True,
    ) -> LocatorFeatures:
        """Extract all features from a locator."""
        features = LocatorFeatures(
            locator_type=locator_type,
            locator_value=locator_value
        )

        # Feature group 1: Locator type features
        features.features["locator_type_id"] = cls.LOCATOR_TYPES.get(locator_type, 0)
        features.features["is_id"] = 1.0 if locator_type == "id" else 0.0
        features.features["is_css"] = 1.0 if locator_type == "css" else 0.0
        features.features["is_xpath"] = 1.0 if locator_type == "xpath" else 0.0

        # Feature group 2: Locator complexity
        features.features["locator_length"] = float(len(locator_value))
        features.features["normalized_length"] = min(len(locator_value) / 500.0, 1.0)

        # Feature group 3: Specificity features
        specificity = cls._calculate_specificity(locator_type, locator_value)
        features.features["specificity_score"] = specificity
        features.features["specificity_level"] = cls._classify_specificity(specificity)

        # Feature group 4: Attribute rarity
        features.features["attribute_count"] = float(cls._count_attributes(locator_value))
        features.features["unique_selectors"] = float(cls._count_unique_selectors(locator_value))

        # Feature group 5: Hierarchy features
        hierarchy_depth = cls._calculate_hierarchy_depth(locator_value)
        features.features["hierarchy_depth"] = hierarchy_depth
        features.features["hierarchy_complexity"] = min(hierarchy_depth / 10.0, 1.0)

        # Feature group 6: Text features
        features.features["contains_text"] = 1.0 if "text" in locator_type or "text(" in locator_value else 0.0
        features.features["text_specificity"] = cls._calculate_text_specificity(locator_value)

        # Feature group 7: Position features
        features.features["contains_position"] = 1.0 if any(x in locator_value for x in ["[1]", "[2]", "[0]"]) else 0.0
        features.features["position_reliance"] = cls._calculate_position_reliance(locator_value)

        # Feature group 8: Attribute patterns
        features.features["has_data_attributes"] = 1.0 if "data-" in locator_value else 0.0
        features.features["has_aria_attributes"] = 1.0 if "aria-" in locator_value else 0.0

        # Feature group 9: Historical performance
        features.features["success_history"] = success_history
        features.features["failure_rate"] = 1.0 - success_history

        # Feature group 10: Temporal features
        features.features["locator_age_days"] = float(age_days)
        features.features["age_normalized"] = min(age_days / 365.0, 1.0)

        # Feature group 11: Page stability
        features.features["page_stability"] = page_stability

        # Feature group 12: Element visibility
        features.features["element_visible"] = 1.0 if element_visibility else 0.0

        return features

    @classmethod
    def _calculate_specificity(cls, locator_type: str, locator_value: str) -> float:
        """Calculate specificity score (0.0-1.0)."""
        specificity = 0.0

        # ID selectors are most specific
        if locator_type == "id":
            specificity = 1.0
        # Data-testid and aria-label are very specific
        elif locator_type in ["data-testid", "aria-label"]:
            specificity = 0.95
        # CSS selectors with IDs are specific
        elif locator_type == "css" and "#" in locator_value:
            specificity = 0.9
        # XPath with IDs
        elif locator_type == "xpath" and "@id=" in locator_value:
            specificity = 0.85
        # CSS class selectors
        elif locator_type == "css" and "." in locator_value:
            specificity = 0.7
        # XPath with multiple conditions
        elif locator_type == "xpath" and "[" in locator_value:
            specificity = 0.6
        # Text-based selectors
        elif locator_type == "text":
            specificity = 0.5
        # Generic selectors
        else:
            specificity = 0.3

        return specificity

    @classmethod
    def _classify_specificity(cls, specificity: float) -> float:
        """Normalize specificity to 0-10 scale."""
        return specificity * 10.0

    @classmethod
    def _count_attributes(cls, locator_value: str) -> int:
        """Count number of attributes in selector."""
        count = 0
        count += locator_value.count("[")  # XPath predicates
        count += locator_value.count(".")  # CSS classes
        count += locator_value.count("#")  # IDs
        return min(count, 20)  # Cap at 20

    @classmethod
    def _count_unique_selectors(cls, locator_value: str) -> int:
        """Count unique selectors/attributes."""
        # Simple heuristic: count commas (CSS) or slashes (XPath)
        return max(locator_value.count(","), locator_value.count("/")) // 2

    @classmethod
    def _calculate_hierarchy_depth(cls, locator_value: str) -> float:
        """Calculate element hierarchy depth."""
        if "//" in locator_value:
            # XPath descendant
            return float(locator_value.count("/")) * 1.5
        elif " " in locator_value:
            # CSS descendant
            return float(locator_value.count(" ")) + 1
        else:
            # Single element
            return 1.0

    @classmethod
    def _calculate_text_specificity(cls, locator_value: str) -> float:
        """Calculate how specific text-based selection is."""
        if "text()" in locator_value:
            # text() selectors are less specific
            return 0.3
        elif "contains" in locator_value:
            # contains() is medium specificity
            return 0.5
        elif "starts-with" in locator_value:
            # starts-with is more specific
            return 0.7
        else:
            return 0.0

    @classmethod
    def _calculate_position_reliance(cls, locator_value: str) -> float:
        """Calculate how much locator relies on position."""
        position_patterns = [r"\[\d+\]", r"first\(\)", r"last\(\)", r"nth"]
        matches = sum(1 for pattern in position_patterns if re.search(pattern, locator_value))
        return min(matches / 5.0, 1.0)

    @classmethod
    def extract_batch_features(
        cls,
        locators: List[tuple],
        **kwargs
    ) -> List[LocatorFeatures]:
        """Extract features from multiple locators.

        Args:
            locators: List of (locator_type, locator_value) tuples
            **kwargs: Additional parameters passed to extract_features

        Returns:
            List of LocatorFeatures
        """
        features_list = []
        for locator_type, locator_value in locators:
            features = cls.extract_features(locator_type, locator_value, **kwargs)
            features_list.append(features)

        return features_list
