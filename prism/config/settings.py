"""Global settings manager - Singleton access to configuration."""
import logging
from typing import Optional

from prism.config.models import PrismSettings
from prism.config.loader import ConfigLoader

logger = logging.getLogger(__name__)


class Settings:
    """Global PRISM settings manager (singleton pattern)."""

    _instance: Optional["Settings"] = None
    _settings: Optional[PrismSettings] = None

    def __new__(cls):
        """Implement singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize settings from default paths."""
        self._settings = ConfigLoader.from_default_paths()

    @classmethod
    def get(cls) -> PrismSettings:
        """Get global settings instance."""
        if cls._settings is None:
            instance = cls()
            return instance._settings
        return cls._settings

    @classmethod
    def set(cls, settings: PrismSettings):
        """Set global settings."""
        cls._settings = settings
        logger.info("Global settings updated")

    @classmethod
    def load(
        cls,
        json_path: Optional[str] = None,
        yaml_path: Optional[str] = None,
        use_env: bool = True,
    ):
        """Load settings from files."""
        settings = ConfigLoader.from_files(json_path, yaml_path, use_env)
        cls.set(settings)
        return settings

    @classmethod
    def reset(cls):
        """Reset to default settings."""
        cls._settings = PrismSettings()
        logger.info("Settings reset to defaults")

    @classmethod
    def save(cls, file_path: str = "prism_config.json"):
        """Save current settings to file."""
        if cls._settings:
            return ConfigLoader.save_config(cls._settings, file_path)
        return False

    @classmethod
    def print_config(cls):
        """Print current configuration."""
        if cls._settings:
            print("\n" + "=" * 80)
            print("PRISM CONFIGURATION")
            print("=" * 80)
            print(cls._settings.to_json())
            print("=" * 80)

    @classmethod
    def validate(cls) -> bool:
        """Validate current settings."""
        try:
            if cls._settings:
                # Re-validate by creating from dict
                data = cls._settings.model_dump()
                PrismSettings(**data)
                logger.info("Settings validation passed")
                return True
        except Exception as e:
            logger.error(f"Settings validation failed: {e}")
            return False


# Convenience shortcuts
def get_settings() -> PrismSettings:
    """Get global settings."""
    return Settings.get()


def configure(json_path=None, yaml_path=None, use_env=True):
    """Load and configure settings."""
    return Settings.load(json_path, yaml_path, use_env)
