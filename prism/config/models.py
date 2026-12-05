"""Pydantic configuration models."""
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class BrowserConfig(BaseModel):
    """Browser configuration."""

    headless: bool = Field(default=False, description="Run browser in headless mode")
    browser_type: str = Field(
        default="chromium",
        description="Browser type: chromium, firefox, webkit"
    )
    timeout: int = Field(default=30000, description="Timeout in milliseconds")
    slow_mo: int = Field(default=0, description="Slow motion delay in ms")

    @field_validator("browser_type")
    @classmethod
    def validate_browser_type(cls, v):
        """Validate browser type."""
        valid_types = ["chromium", "firefox", "webkit"]
        if v not in valid_types:
            raise ValueError(f"browser_type must be one of {valid_types}")
        return v

    class Config:
        """Model config."""
        env_prefix = "PRISM_BROWSER_"


class PlaywrightConfig(BaseModel):
    """Playwright framework configuration."""

    launch_args: List[str] = Field(
        default_factory=lambda: ["--disable-blink-features=AutomationControlled"],
        description="Playwright launch arguments"
    )
    context_args: Optional[dict] = Field(
        default=None,
        description="Playwright context arguments"
    )
    viewport_width: int = Field(default=1920, description="Viewport width")
    viewport_height: int = Field(default=1080, description="Viewport height")

    class Config:
        """Model config."""
        env_prefix = "PRISM_PLAYWRIGHT_"


class MLConfig(BaseModel):
    """Machine Learning configuration."""

    model_type: str = Field(default="catboost", description="ML model type")
    model_path: str = Field(
        default="Prism_view/self_healing/ml/models/locator_ranker.pkl",
        description="Path to trained model"
    )
    confidence_threshold: float = Field(
        default=0.8,
        description="Minimum confidence for predictions"
    )
    top_k: int = Field(default=3, description="Return top-k predictions")
    enable_mlflow: bool = Field(default=False, description="Enable MLflow tracking")
    mlflow_uri: str = Field(default="http://localhost:5000", description="MLflow server URI")

    @field_validator("confidence_threshold")
    @classmethod
    def validate_confidence(cls, v):
        """Validate confidence threshold."""
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence_threshold must be between 0.0 and 1.0")
        return v

    class Config:
        """Model config."""
        env_prefix = "PRISM_ML_"


class RegistryConfig(BaseModel):
    """Locator registry configuration."""

    db_path: str = Field(
        default="Data/locators/locator_registry.db",
        description="SQLite database path"
    )
    auto_backup: bool = Field(default=True, description="Automatic backup on changes")
    backup_dir: str = Field(default="Data/backups", description="Backup directory")
    enable_transactions: bool = Field(default=True, description="Enable ACID transactions")
    audit_retention_days: int = Field(default=90, description="Keep audit logs for N days")

    class Config:
        """Model config."""
        env_prefix = "PRISM_REGISTRY_"


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Logging level")
    format: str = Field(
        default="[%(asctime)s] %(name)s - %(levelname)s - %(message)s",
        description="Log message format"
    )
    file_path: Optional[str] = Field(default="logs/prism.log", description="Log file path")
    console_output: bool = Field(default=True, description="Output to console")
    file_output: bool = Field(default=True, description="Output to file")

    @field_validator("level")
    @classmethod
    def validate_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v not in valid_levels:
            raise ValueError(f"level must be one of {valid_levels}")
        return v

    class Config:
        """Model config."""
        env_prefix = "PRISM_LOGGING_"


class PrismSettings(BaseModel):
    """Root PRISM settings."""

    app_name: str = Field(default="PRISM", description="Application name")
    version: str = Field(default="2.0.0", description="Application version")
    environment: str = Field(default="development", description="Environment: development, staging, production")
    debug: bool = Field(default=False, description="Debug mode")

    # Nested configurations
    browser: BrowserConfig = Field(default_factory=BrowserConfig, description="Browser config")
    playwright: PlaywrightConfig = Field(default_factory=PlaywrightConfig, description="Playwright config")
    ml: MLConfig = Field(default_factory=MLConfig, description="ML config")
    registry: RegistryConfig = Field(default_factory=RegistryConfig, description="Registry config")
    logging: LoggingConfig = Field(default_factory=LoggingConfig, description="Logging config")

    # Feature flags
    enable_shadow_coding: bool = Field(default=True, description="Enable shadow coding")
    enable_self_healing: bool = Field(default=True, description="Enable self-healing")
    enable_ml_ranking: bool = Field(default=True, description="Enable ML locator ranking")

    # Performance
    max_parallel_browsers: int = Field(default=5, description="Max parallel browser instances")
    cache_locators: bool = Field(default=True, description="Cache locators in memory")
    cache_ttl_seconds: int = Field(default=3600, description="Cache TTL in seconds")

    class Config:
        """Model config."""
        env_prefix = "PRISM_"
        env_nested_delimiter = "__"

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v):
        """Validate environment."""
        valid_envs = ["development", "staging", "production"]
        if v not in valid_envs:
            raise ValueError(f"environment must be one of {valid_envs}")
        return v

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return self.model_dump()

    def to_json(self) -> str:
        """Convert to JSON."""
        return self.model_dump_json(indent=2)
