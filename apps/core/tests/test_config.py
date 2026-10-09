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


def test_edge_database_url_defaults_to_its_own_role() -> None:
    settings = Settings()
    assert "aurum_edge" in settings.edge_database_url
    assert settings.edge_database_url.startswith("postgresql+psycopg://")


# --- Marketdata provider credentials (Milestone 15 Part F) -------------------


def test_marketdata_provider_credentials_default_to_none() -> None:
    settings = Settings()
    assert settings.marketdata_lse_api_key is None
    assert settings.marketdata_oanda_account_token is None
    assert settings.marketdata_twelve_data_api_key is None
    assert settings.marketdata_massive_api_key is None
    assert settings.marketdata_finnhub_api_key is None


@pytest.mark.parametrize(
    ("env_var", "settings_field"),
    [
        ("AURUM_MARKETDATA_LSE_API_KEY", "marketdata_lse_api_key"),
        ("AURUM_MARKETDATA_OANDA_ACCOUNT_TOKEN", "marketdata_oanda_account_token"),
        ("AURUM_MARKETDATA_TWELVE_DATA_API_KEY", "marketdata_twelve_data_api_key"),
        ("AURUM_MARKETDATA_MASSIVE_API_KEY", "marketdata_massive_api_key"),
        ("AURUM_MARKETDATA_FINNHUB_API_KEY", "marketdata_finnhub_api_key"),
    ],
)
def test_get_settings_reads_marketdata_credential_from_env(
    monkeypatch: pytest.MonkeyPatch, env_var: str, settings_field: str
) -> None:
    monkeypatch.setenv(env_var, "test-credential-value-not-a-real-secret")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert (
            getattr(settings, settings_field)
            == "test-credential-value-not-a-real-secret"
        )
    finally:
        get_settings.cache_clear()


def test_get_settings_leaves_marketdata_credential_none_when_env_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("AURUM_MARKETDATA_OANDA_ACCOUNT_TOKEN", raising=False)
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert settings.marketdata_oanda_account_token is None
    finally:
        get_settings.cache_clear()


def test_default_marketdata_adapter_is_the_live_vendor_not_synthetic() -> None:
    """A misconfigured deployment must fail closed on a missing key, never
    fall back to synthetic data (P-11).

    `"fixture"` serves test-only synthetic bars. When it was the default,
    any deployment that forgot to set `AURUM_MARKETDATA_ADAPTER` produced
    plausible-looking data from nowhere instead of an error — so this
    default is a correctness property, not a preference, and is pinned
    here so it cannot silently regress.
    """
    assert Settings().marketdata_adapter == "london_strategic_edge"
