"""Configuration loader - Load from files and environment variables."""
import json
import os
import logging
from pathlib import Path
from typing import Optional

from prism.config.models import PrismSettings

logger = logging.getLogger(__name__)


class ConfigLoader:
    """Load and validate configuration from multiple sources."""

    @staticmethod
    def load_json(file_path: str) -> dict:
        """Load configuration from JSON file."""
        path = Path(file_path)

        if not path.exists():
            logger.warning(f"Config file not found: {file_path}")
            return {}

        try:
            with open(path, 'r') as f:
                data = json.load(f)
            logger.info(f"Loaded config from {file_path}")
            return data

        except Exception as e:
            logger.error(f"Failed to load JSON config from {file_path}: {e}")
            return {}

    @staticmethod
    def load_yaml(file_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            import yaml
        except ImportError:
            logger.warning("PyYAML not installed, skipping YAML config")
            return {}

        path = Path(file_path)

        if not path.exists():
            logger.warning(f"Config file not found: {file_path}")
            return {}

        try:
            with open(path, 'r') as f:
                data = yaml.safe_load(f)
            logger.info(f"Loaded config from {file_path}")
            return data or {}

        except Exception as e:
            logger.error(f"Failed to load YAML config from {file_path}: {e}")
            return {}

    @staticmethod
    def load_env() -> dict:
        """Load configuration from environment variables."""
        env_data = {}
        prefix = "PRISM_"

        for key, value in os.environ.items():
            if key.startswith(prefix):
                # Remove prefix and convert to lowercase
                config_key = key[len(prefix):].lower()
                env_data[config_key] = value

        if env_data:
            logger.info(f"Loaded {len(env_data)} config values from environment")

        return env_data

    @staticmethod
    def merge_configs(*configs: dict) -> dict:
        """Merge multiple config dictionaries (later overrides earlier)."""
        merged = {}

        for config in configs:
            for key, value in config.items():
                if isinstance(value, dict) and key in merged and isinstance(merged[key], dict):
                    # Recursively merge nested dicts
                    merged[key] = ConfigLoader.merge_configs(merged[key], value)
                else:
                    merged[key] = value

        return merged

    @classmethod
    def from_files(
        cls,
        json_path: Optional[str] = None,
        yaml_path: Optional[str] = None,
        use_env: bool = True,
    ) -> PrismSettings:
        """Load configuration from files and environment."""
        configs = []

        # Load from files
        if json_path:
            configs.append(cls.load_json(json_path))

        if yaml_path:
            configs.append(cls.load_yaml(yaml_path))

        # Load from environment
        if use_env:
            configs.append(cls.load_env())

        # Merge all configs
        merged = cls.merge_configs(*configs)

        try:
            settings = PrismSettings(**merged)
            logger.info("Configuration loaded and validated successfully")
            return settings

        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            logger.warning("Using default configuration")
            return PrismSettings()

    @classmethod
    def from_default_paths(cls) -> PrismSettings:
        """Load configuration from default paths."""
        default_paths = [
            "Prism_view/shadow_coding/prism_config.json",
            "config.json",
            ".env",
        ]

        json_path = None
        yaml_path = None

        for path in default_paths:
            p = Path(path)
            if p.exists():
                if path.endswith('.json'):
                    json_path = path
                elif path.endswith(('.yml', '.yaml')):
                    yaml_path = path

        return cls.from_files(json_path=json_path, yaml_path=yaml_path, use_env=True)

    @classmethod
    def save_config(cls, settings: PrismSettings, file_path: str = "prism_config.json"):
        """Save configuration to JSON file."""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(path, 'w') as f:
                f.write(settings.to_json())
            logger.info(f"Configuration saved to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to save config to {file_path}: {e}")
            return False
