"""Testes unitários para o módulo de conexão PostgreSQL."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import psycopg
import pytest

from ufclabs.config import Settings
from ufclabs.db.connection import check_connection, get_connection
from ufclabs.exceptions import DatabaseError


def _make_settings() -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url="postgresql://ufclabs:ufclabs@localhost:5432/ufclabs",  # type: ignore[arg-type]
    )


def test_get_connection_commits_and_closes(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_conn = MagicMock()
    monkeypatch.setattr(psycopg, "connect", lambda *args, **kwargs: fake_conn)

    with get_connection(_make_settings()) as conn:
        assert conn is fake_conn

    fake_conn.commit.assert_called_once()
    fake_conn.rollback.assert_not_called()
    fake_conn.close.assert_called_once()


def test_get_connection_rolls_back_on_error(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_conn = MagicMock()
    monkeypatch.setattr(psycopg, "connect", lambda *args, **kwargs: fake_conn)

    with pytest.raises(RuntimeError, match="boom"), get_connection(_make_settings()):
        raise RuntimeError("boom")

    fake_conn.commit.assert_not_called()
    fake_conn.rollback.assert_called_once()
    fake_conn.close.assert_called_once()


def test_get_connection_wraps_psycopg_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(*args: Any, **kwargs: Any) -> Any:
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(psycopg, "connect", _fail)

    with pytest.raises(DatabaseError, match="connection refused"), get_connection(_make_settings()):
        pass


def test_check_connection_returns_true(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_cursor = MagicMock()
    fake_cursor.fetchone.return_value = {"ok": 1}

    fake_conn = MagicMock()
    fake_conn.cursor.return_value.__enter__.return_value = fake_cursor
    monkeypatch.setattr(psycopg, "connect", lambda *args, **kwargs: fake_conn)

    assert check_connection(_make_settings()) is True
    fake_cursor.execute.assert_called_once_with("SELECT 1 AS ok")
