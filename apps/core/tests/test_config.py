"""Proves environment-driven configuration loads and validates correctly."""

import pytest

from aurum_core.common.config import Settings, get_settings


def test_default_settings_are_valid() -> None:
    settings = Settings()
    assert settings.environment == "dev"
    assert settings.port == 8000


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValueError, match="AURUM_ENVIRONMENT"):
        Settings(environment="not-a-real-environment")


def test_invalid_port_is_rejected() -> None:
    with pytest.raises(ValueError, match="AURUM_PORT"):
        Settings(port=0)


def test_default_database_urls_are_per_module_and_distinct() -> None:
    settings = Settings()
    urls = {
        settings.registry_database_url,
        settings.audit_database_url,
        settings.decisions_database_url,
    }
    assert len(urls) == 3, "each module must have its own connection URL/role"


def test_non_postgres_database_url_is_rejected() -> None:
    with pytest.raises(ValueError, match="registry_database_url"):
        Settings(registry_database_url="sqlite:///not-allowed.db")
