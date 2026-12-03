"""Testes unitários para o módulo de configurações."""

from __future__ import annotations

import pytest

from ufclabs.config import Settings, get_settings


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UFCLABS_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("UFCLABS_LOG_LEVEL", raising=False)
    monkeypatch.delenv("UFCLABS_SCRAPE_DELAY_SEC", raising=False)

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.get_database_dsn() == "postgresql://ufclabs:ufclabs@localhost:5433/ufclabs"
    assert settings.log_level == "INFO"
    assert settings.log_json is False
    assert settings.scrape_delay_sec == pytest.approx(0.75)
    assert settings.scrape_max_retries == 3


def test_settings_accepts_database_url_alias(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UFCLABS_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://ci:secret@neon.tech:5432/ufclabs")

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.get_database_dsn() == "postgresql://ci:secret@neon.tech:5432/ufclabs"


def test_settings_overrides_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UFCLABS_DATABASE_URL", "postgresql://user:pass@db.example.com:5432/prod")
    monkeypatch.setenv("UFCLABS_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("UFCLABS_LOG_JSON", "true")
    monkeypatch.setenv("UFCLABS_SCRAPE_DELAY_SEC", "1.5")

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.get_database_dsn() == "postgresql://user:pass@db.example.com:5432/prod"
    assert "pass" not in repr(settings.database_url)
    assert settings.log_level == "DEBUG"
    assert settings.log_json is True
    assert settings.scrape_delay_sec == pytest.approx(1.5)


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
