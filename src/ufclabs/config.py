"""Configurações centralizadas da aplicação UfcLabs via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Parâmetros de execução carregados de variáveis de ambiente ou arquivo `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="UFCLABS_",
        extra="ignore",
    )

    database_url: SecretStr = Field(
        default=SecretStr("postgresql://ufclabs:ufclabs@localhost:5433/ufclabs"),
        validation_alias=AliasChoices("UFCLABS_DATABASE_URL", "DATABASE_URL"),
        description="Connection string PostgreSQL (UFCLABS_DATABASE_URL ou DATABASE_URL).",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Nível mínimo de log estruturado.",
    )
    log_json: bool = Field(
        default=False,
        description="Quando True, serializa logs em JSON (recomendado em CI/produção).",
    )

    http_timeout_connect_sec: float = Field(default=10.0, gt=0)
    http_timeout_read_sec: float = Field(default=20.0, gt=0)
    scrape_delay_sec: float = Field(
        default=0.75,
        ge=0.0,
        description="Intervalo educado em segundos entre requisições HTTP.",
    )
    scrape_max_retries: int = Field(default=3, ge=0, le=10)
    user_agent: str = Field(
        default="UfcLabsBot/0.1 (+https://github.com/ufclabs; contato educacional/analitico)",
        description="User-Agent enviado pelos scrapers HTTP.",
    )

    sql_dir: Path = Field(default=PROJECT_ROOT / "sql")
    overrides_path: Path = Field(default=PROJECT_ROOT / "data" / "overrides.csv")

    def get_database_dsn(self) -> str:
        """Retorna a connection string em texto puro para uso interno pelo driver psycopg."""
        return self.database_url.get_secret_value()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retorna instância cacheada de `Settings`."""
    return Settings()
