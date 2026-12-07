from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import json
from pathlib import Path

from prism.core.errors import ValidationError


class Environment(str, Enum):
    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


@dataclass
class FeatureFlags:
    enable_api_scanning: bool = True
    enable_pattern_extraction: bool = True
    enable_network_interception: bool = True
    enable_correlation: bool = True
    enable_test_generation: bool = True
    enable_hybrid_tests: bool = True
    enable_replay: bool = True
    enable_anomaly_detection: bool = True
    enable_caching: bool = True
    enable_parallel_execution: bool = False
    enable_detailed_logging: bool = False
    custom_flags: Dict[str, bool] = field(default_factory=dict)

    def is_enabled(self, flag_name: str) -> bool:
        if hasattr(self, flag_name):
            return getattr(self, flag_name)
        return self.custom_flags.get(flag_name, False)

    def set_flag(self, flag_name: str, value: bool) -> None:
        if hasattr(self, flag_name):
            setattr(self, flag_name, value)
        else:
            self.custom_flags[flag_name] = value


@dataclass
class ConfigValidation:
    is_valid: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_error(self, error: str) -> None:
        self.errors.append(error)
        self.is_valid = False

    def add_warning(self, warning: str) -> None:
        self.warnings.append(warning)

    def has_errors(self) -> bool:
        return len(self.errors) > 0

    def has_warnings(self) -> bool:
        return len(self.warnings) > 0


@dataclass
class ConfigProfile:
    name: str
    environment: Environment
    description: str = ""
    settings: Dict[str, Any] = field(default_factory=dict)
    feature_flags: FeatureFlags = field(default_factory=FeatureFlags)
    created_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.name or not self.name.strip():
            raise ValidationError("ConfigProfile", "__init__", "Profile name cannot be empty")


@dataclass
class PrismConfig:
    environment: Environment = Environment.LOCAL
    base_url: str = "http://localhost:3000"
    api_timeout_seconds: int = 30
    test_timeout_seconds: int = 300
    max_retries: int = 3
    log_level: str = "INFO"
    feature_flags: FeatureFlags = field(default_factory=FeatureFlags)
    profiles: Dict[str, ConfigProfile] = field(default_factory=dict)
    secrets: Dict[str, str] = field(default_factory=dict)
    custom_settings: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.api_timeout_seconds <= 0:
            raise ValidationError("PrismConfig", "__init__", "API timeout must be positive")
        if self.test_timeout_seconds <= 0:
            raise ValidationError("PrismConfig", "__init__", "Test timeout must be positive")
        if self.max_retries < 0:
            raise ValidationError("PrismConfig", "__init__", "Max retries cannot be negative")

    def add_profile(self, profile: ConfigProfile) -> None:
        self.profiles[profile.name] = profile

    def get_profile(self, name: str) -> Optional[ConfigProfile]:
        return self.profiles.get(name)

    def set_secret(self, key: str, value: str) -> None:
        self.secrets[key] = value

    def get_secret(self, key: str) -> Optional[str]:
        return self.secrets.get(key)

    def has_secret(self, key: str) -> bool:
        return key in self.secrets

    def to_dict(self) -> Dict[str, Any]:
        return {
            "environment": self.environment.value,
            "base_url": self.base_url,
            "api_timeout_seconds": self.api_timeout_seconds,
            "test_timeout_seconds": self.test_timeout_seconds,
            "max_retries": self.max_retries,
            "log_level": self.log_level,
            "feature_flags": {
                "enable_api_scanning": self.feature_flags.enable_api_scanning,
                "enable_pattern_extraction": self.feature_flags.enable_pattern_extraction,
                "enable_network_interception": self.feature_flags.enable_network_interception,
                "enable_correlation": self.feature_flags.enable_correlation,
                "enable_test_generation": self.feature_flags.enable_test_generation,
                "enable_hybrid_tests": self.feature_flags.enable_hybrid_tests,
                "enable_replay": self.feature_flags.enable_replay,
                "enable_anomaly_detection": self.feature_flags.enable_anomaly_detection,
                "enable_caching": self.feature_flags.enable_caching,
                "enable_parallel_execution": self.feature_flags.enable_parallel_execution,
                "enable_detailed_logging": self.feature_flags.enable_detailed_logging,
                "custom_flags": self.feature_flags.custom_flags,
            },
            "custom_settings": self.custom_settings,
            "metadata": self.metadata,
        }

    def validate(self) -> ConfigValidation:
        validation = ConfigValidation()

        if not self.base_url:
            validation.add_error("Base URL cannot be empty")

        if self.api_timeout_seconds <= 0:
            validation.add_error("API timeout must be positive")

        if self.test_timeout_seconds <= 0:
            validation.add_error("Test timeout must be positive")

        if self.environment == Environment.PRODUCTION and len(self.secrets) == 0:
            validation.add_warning("Production environment has no secrets configured")

        if self.max_retries > 10:
            validation.add_warning("Max retries exceeds recommended value of 10")

        return validation
