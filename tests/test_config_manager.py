import pytest
import json
import tempfile
import os
from pathlib import Path

from prism.config_manager.models import (
    Environment,
    FeatureFlags,
    PrismConfig,
    ConfigProfile,
    ConfigValidation,
)
from prism.config_manager.manager import ConfigManager, EnvironmentResolver


class TestEnvironment:
    def test_environment_values(self):
        assert Environment.LOCAL.value == "local"
        assert Environment.DEVELOPMENT.value == "development"
        assert Environment.STAGING.value == "staging"
        assert Environment.PRODUCTION.value == "production"


class TestFeatureFlags:
    def test_flags_creation(self):
        flags = FeatureFlags()
        assert flags.enable_api_scanning is True
        assert flags.enable_caching is True
        assert flags.enable_parallel_execution is False

    def test_is_enabled(self):
        flags = FeatureFlags(enable_api_scanning=True, enable_caching=False)
        assert flags.is_enabled("enable_api_scanning")
        assert not flags.is_enabled("enable_caching")

    def test_set_flag(self):
        flags = FeatureFlags()
        flags.set_flag("enable_api_scanning", False)
        assert not flags.enable_api_scanning

    def test_custom_flags(self):
        flags = FeatureFlags()
        flags.set_flag("custom_flag", True)
        assert flags.is_enabled("custom_flag")


class TestConfigValidation:
    def test_validation_creation(self):
        validation = ConfigValidation()
        assert validation.is_valid
        assert not validation.has_errors()

    def test_add_error(self):
        validation = ConfigValidation()
        validation.add_error("Invalid config")
        assert not validation.is_valid
        assert validation.has_errors()

    def test_add_warning(self):
        validation = ConfigValidation()
        validation.add_warning("Warning message")
        assert validation.has_warnings()
        assert validation.is_valid


class TestConfigProfile:
    def test_profile_creation(self):
        profile = ConfigProfile(
            name="dev",
            environment=Environment.DEVELOPMENT,
            description="Development profile",
        )
        assert profile.name == "dev"
        assert profile.environment == Environment.DEVELOPMENT

    def test_profile_with_settings(self):
        profile = ConfigProfile(
            name="prod",
            environment=Environment.PRODUCTION,
            settings={"key": "value"},
        )
        assert profile.settings["key"] == "value"

    def test_profile_empty_name_raises_error(self):
        with pytest.raises(Exception):
            ConfigProfile(name="", environment=Environment.LOCAL)


class TestPrismConfig:
    def test_config_creation(self):
        config = PrismConfig()
        assert config.environment == Environment.LOCAL
        assert config.base_url == "http://localhost:3000"
        assert config.api_timeout_seconds == 30

    def test_config_with_custom_values(self):
        config = PrismConfig(
            environment=Environment.PRODUCTION,
            base_url="https://api.example.com",
            api_timeout_seconds=60,
        )
        assert config.environment == Environment.PRODUCTION
        assert config.api_timeout_seconds == 60

    def test_config_validation_errors(self):
        with pytest.raises(Exception):
            PrismConfig(api_timeout_seconds=-1)

    def test_add_profile(self):
        config = PrismConfig()
        profile = ConfigProfile(name="dev", environment=Environment.DEVELOPMENT)
        config.add_profile(profile)

        assert config.get_profile("dev") == profile

    def test_set_and_get_secret(self):
        config = PrismConfig()
        config.set_secret("api_key", "secret_value")
        assert config.get_secret("api_key") == "secret_value"
        assert config.has_secret("api_key")

    def test_to_dict(self):
        config = PrismConfig(environment=Environment.DEVELOPMENT)
        config_dict = config.to_dict()
        assert config_dict["environment"] == "development"
        assert config_dict["base_url"] == "http://localhost:3000"

    def test_validate(self):
        config = PrismConfig()
        validation = config.validate()
        assert validation.is_valid

    def test_validate_with_errors(self):
        with pytest.raises(Exception):
            config = PrismConfig(api_timeout_seconds=0)


class TestEnvironmentResolver:
    def test_get_environment_default(self):
        # Clear env var if set
        os.environ.pop("PRISM_ENV", None)
        env = EnvironmentResolver.get_environment()
        assert env == Environment.LOCAL

    def test_get_base_url_default(self):
        os.environ.pop("PRISM_BASE_URL", None)
        url = EnvironmentResolver.get_base_url()
        assert url == "http://localhost:3000"

    def test_get_log_level_default(self):
        os.environ.pop("PRISM_LOG_LEVEL", None)
        level = EnvironmentResolver.get_log_level()
        assert level == "INFO"

    def test_get_api_timeout_default(self):
        os.environ.pop("PRISM_API_TIMEOUT", None)
        timeout = EnvironmentResolver.get_api_timeout()
        assert timeout == 30

    def test_get_feature_flag_default(self):
        os.environ.pop("PRISM_FLAG_ENABLE_API_SCANNING", None)
        flag = EnvironmentResolver.get_feature_flag("enable_api_scanning")
        assert flag is True

    def test_resolve_config(self):
        os.environ.pop("PRISM_ENV", None)
        config = EnvironmentResolver.resolve_config()
        assert config.environment == Environment.LOCAL
        assert config.api_timeout_seconds == 30


class TestConfigManager:
    def test_manager_creation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            assert manager.config_dir == Path(tmpdir)

    def test_save_and_load_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            config = PrismConfig(environment=Environment.DEVELOPMENT)
            manager.set_config(config)
            manager.save_config()

            loaded_config = manager.load_config()
            assert loaded_config.environment == Environment.DEVELOPMENT

    def test_save_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            config = PrismConfig(environment=Environment.PRODUCTION)
            manager.save_profile("prod", config)

            profiles = manager.list_profiles()
            assert "prod" in profiles

    def test_load_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            config = PrismConfig(environment=Environment.STAGING)
            manager.save_profile("staging", config)

            loaded_config = manager.load_profile("staging")
            assert loaded_config.environment == Environment.STAGING

    def test_list_profiles(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            manager.save_profile("dev", PrismConfig())
            manager.save_profile("prod", PrismConfig())

            profiles = manager.list_profiles()
            assert "dev" in profiles
            assert "prod" in profiles

    def test_merge_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            manager.set_config(PrismConfig())
            manager.merge_config({"api_timeout_seconds": 60})

            config = manager.get_config()
            assert config.api_timeout_seconds == 60

    def test_reset_to_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            manager.set_config(
                PrismConfig(
                    api_timeout_seconds=60,
                    environment=Environment.PRODUCTION,
                )
            )
            manager.reset_to_defaults()

            config = manager.get_config()
            assert config.api_timeout_seconds == 30
            assert config.environment == Environment.LOCAL

    def test_validate_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            manager.set_config(PrismConfig())
            validation = manager.validate_config()
            assert validation.is_valid

    def test_get_config_deep_copy(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            config1 = manager.get_config()
            config1.api_timeout_seconds = 60

            config2 = manager.get_config()
            assert config2.api_timeout_seconds == 30


class TestComplexScenarios:
    def test_full_workflow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)

            dev_config = PrismConfig(
                environment=Environment.DEVELOPMENT,
                base_url="http://localhost:3000",
                api_timeout_seconds=30,
            )

            prod_config = PrismConfig(
                environment=Environment.PRODUCTION,
                base_url="https://api.example.com",
                api_timeout_seconds=60,
            )

            manager.save_profile("development", dev_config)
            manager.save_profile("production", prod_config)

            profiles = manager.list_profiles()
            assert len(profiles) == 2

            dev_loaded = manager.load_profile("development")
            assert dev_loaded.api_timeout_seconds == 30

            prod_loaded = manager.load_profile("production")
            assert prod_loaded.api_timeout_seconds == 60

    def test_feature_flags_management(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            config = PrismConfig()

            config.feature_flags.enable_parallel_execution = True
            config.feature_flags.enable_detailed_logging = True

            manager.set_config(config)
            manager.save_config()

            loaded = manager.load_config()
            assert loaded.feature_flags.enable_parallel_execution
            assert loaded.feature_flags.enable_detailed_logging

    def test_secrets_management(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)
            config = PrismConfig()

            config.set_secret("db_password", "secret123")
            config.set_secret("api_token", "token456")

            assert config.has_secret("db_password")
            assert config.get_secret("api_token") == "token456"

    def test_multiple_configurations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ConfigManager(tmpdir)

            for i in range(5):
                config = PrismConfig(api_timeout_seconds=30 + i * 10)
                manager.save_profile(f"config_{i}", config)

            profiles = manager.list_profiles()
            assert len(profiles) == 5
