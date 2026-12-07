import json
import os
from pathlib import Path
from typing import Any, Dict, Optional
import copy

from .models import (
    Environment,
    FeatureFlags,
    PrismConfig,
    ConfigProfile,
    ConfigValidation,
)
from prism.core.errors import ValidationError


class EnvironmentResolver:
    """Resolves configuration from environment variables and system settings"""

    @staticmethod
    def get_environment() -> Environment:
        env_str = os.getenv("PRISM_ENV", "local").lower()
        try:
            return Environment(env_str)
        except ValueError:
            return Environment.LOCAL

    @staticmethod
    def get_base_url() -> str:
        return os.getenv("PRISM_BASE_URL", "http://localhost:3000")

    @staticmethod
    def get_log_level() -> str:
        return os.getenv("PRISM_LOG_LEVEL", "INFO")

    @staticmethod
    def get_api_timeout() -> int:
        try:
            return int(os.getenv("PRISM_API_TIMEOUT", "30"))
        except ValueError:
            return 30

    @staticmethod
    def get_test_timeout() -> int:
        try:
            return int(os.getenv("PRISM_TEST_TIMEOUT", "300"))
        except ValueError:
            return 300

    @staticmethod
    def get_max_retries() -> int:
        try:
            return int(os.getenv("PRISM_MAX_RETRIES", "3"))
        except ValueError:
            return 3

    @staticmethod
    def get_feature_flag(flag_name: str) -> bool:
        value = os.getenv(f"PRISM_FLAG_{flag_name.upper()}", "true").lower()
        return value in ("true", "1", "yes", "on")

    @staticmethod
    def get_secret(key: str) -> Optional[str]:
        return os.getenv(f"PRISM_SECRET_{key.upper()}")

    @classmethod
    def resolve_config(cls) -> PrismConfig:
        """Resolve configuration from environment variables"""
        config = PrismConfig(
            environment=cls.get_environment(),
            base_url=cls.get_base_url(),
            api_timeout_seconds=cls.get_api_timeout(),
            test_timeout_seconds=cls.get_test_timeout(),
            max_retries=cls.get_max_retries(),
            log_level=cls.get_log_level(),
        )

        config.feature_flags.enable_api_scanning = cls.get_feature_flag("enable_api_scanning")
        config.feature_flags.enable_pattern_extraction = cls.get_feature_flag("enable_pattern_extraction")
        config.feature_flags.enable_network_interception = cls.get_feature_flag("enable_network_interception")
        config.feature_flags.enable_correlation = cls.get_feature_flag("enable_correlation")
        config.feature_flags.enable_test_generation = cls.get_feature_flag("enable_test_generation")
        config.feature_flags.enable_caching = cls.get_feature_flag("enable_caching")
        config.feature_flags.enable_parallel_execution = cls.get_feature_flag("enable_parallel_execution")

        return config


class ConfigManager:
    """Manages PRISM configuration with persistence and validation"""

    def __init__(self, config_dir: str = "~/.prism"):
        self.config_dir = Path(config_dir).expanduser()
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        self.profiles_dir = self.config_dir / "profiles"
        self.profiles_dir.mkdir(exist_ok=True)
        self.current_config = PrismConfig()

    def load_config(self, config_file: Optional[str] = None) -> PrismConfig:
        """Load configuration from file"""
        file_path = Path(config_file or self.config_file)

        if not file_path.exists():
            raise ValidationError("ConfigManager", "load_config", f"Config file not found: {file_path}")

        try:
            with open(file_path, "r") as f:
                data = json.load(f)
                return self._dict_to_config(data)
        except json.JSONDecodeError as e:
            raise ValidationError("ConfigManager", "load_config", f"Invalid JSON in config file: {str(e)}")

    def save_config(self, config: Optional[PrismConfig] = None, config_file: Optional[str] = None) -> None:
        """Save configuration to file"""
        cfg = config or self.current_config
        file_path = Path(config_file or self.config_file)

        validation = cfg.validate()
        if validation.has_errors():
            raise ValidationError("ConfigManager", "save_config", f"Config validation failed: {', '.join(validation.errors)}")

        try:
            with open(file_path, "w") as f:
                json.dump(cfg.to_dict(), f, indent=2)
        except IOError as e:
            raise ValidationError("ConfigManager", "save_config", f"Failed to write config file: {str(e)}")

    def load_profile(self, profile_name: str) -> PrismConfig:
        """Load configuration from a profile"""
        profile_file = self.profiles_dir / f"{profile_name}.json"

        if not profile_file.exists():
            raise ValidationError("ConfigManager", "load_profile", f"Profile not found: {profile_name}")

        try:
            with open(profile_file, "r") as f:
                data = json.load(f)
                self.current_config = self._dict_to_config(data)
                return self.current_config
        except json.JSONDecodeError as e:
            raise ValidationError("ConfigManager", "load_profile", f"Invalid JSON in profile: {str(e)}")

    def save_profile(self, profile_name: str, config: Optional[PrismConfig] = None) -> None:
        """Save configuration as a profile"""
        cfg = config or self.current_config
        profile_file = self.profiles_dir / f"{profile_name}.json"

        validation = cfg.validate()
        if validation.has_errors():
            raise ValidationError("ConfigManager", "save_profile", f"Config validation failed: {', '.join(validation.errors)}")

        try:
            with open(profile_file, "w") as f:
                json.dump(cfg.to_dict(), f, indent=2)
        except IOError as e:
            raise ValidationError("ConfigManager", "save_profile", f"Failed to write profile: {str(e)}")

    def list_profiles(self) -> list[str]:
        """List available profiles"""
        profiles = [f.stem for f in self.profiles_dir.glob("*.json")]
        return sorted(profiles)

    def set_config(self, config: PrismConfig) -> None:
        """Set current configuration"""
        validation = config.validate()
        if validation.has_errors():
            raise ValidationError("ConfigManager", "set_config", f"Config validation failed: {', '.join(validation.errors)}")
        self.current_config = copy.deepcopy(config)

    def get_config(self) -> PrismConfig:
        """Get current configuration"""
        return copy.deepcopy(self.current_config)

    def merge_config(self, overrides: Dict[str, Any]) -> None:
        """Merge configuration overrides into current config"""
        for key, value in overrides.items():
            if hasattr(self.current_config, key):
                setattr(self.current_config, key, value)
            else:
                self.current_config.custom_settings[key] = value

    def reset_to_defaults(self) -> None:
        """Reset configuration to defaults"""
        self.current_config = PrismConfig()

    def reset_to_environment(self) -> None:
        """Reset configuration to environment-based settings"""
        self.current_config = EnvironmentResolver.resolve_config()

    def validate_config(self) -> ConfigValidation:
        """Validate current configuration"""
        return self.current_config.validate()

    def _dict_to_config(self, data: Dict[str, Any]) -> PrismConfig:
        """Convert dictionary to PrismConfig"""
        config = PrismConfig(
            environment=Environment(data.get("environment", "local")),
            base_url=data.get("base_url", "http://localhost:3000"),
            api_timeout_seconds=data.get("api_timeout_seconds", 30),
            test_timeout_seconds=data.get("test_timeout_seconds", 300),
            max_retries=data.get("max_retries", 3),
            log_level=data.get("log_level", "INFO"),
            custom_settings=data.get("custom_settings", {}),
            metadata=data.get("metadata", {}),
        )

        flags_data = data.get("feature_flags", {})
        config.feature_flags = FeatureFlags(
            enable_api_scanning=flags_data.get("enable_api_scanning", True),
            enable_pattern_extraction=flags_data.get("enable_pattern_extraction", True),
            enable_network_interception=flags_data.get("enable_network_interception", True),
            enable_correlation=flags_data.get("enable_correlation", True),
            enable_test_generation=flags_data.get("enable_test_generation", True),
            enable_hybrid_tests=flags_data.get("enable_hybrid_tests", True),
            enable_replay=flags_data.get("enable_replay", True),
            enable_anomaly_detection=flags_data.get("enable_anomaly_detection", True),
            enable_caching=flags_data.get("enable_caching", True),
            enable_parallel_execution=flags_data.get("enable_parallel_execution", False),
            enable_detailed_logging=flags_data.get("enable_detailed_logging", False),
            custom_flags=flags_data.get("custom_flags", {}),
        )

        return config
