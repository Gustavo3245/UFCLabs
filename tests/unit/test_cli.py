"""Testes unitários para a CLI do UfcLabs."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from ufclabs import __version__, cli
from ufclabs.exceptions import DatabaseError

runner = CliRunner()


def test_version_command() -> None:
    result = runner.invoke(cli.app, ["version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == f"ufclabs {__version__}"


def test_db_check_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "check_connection", lambda: True)

    result = runner.invoke(cli.app, ["db", "check"])

    assert result.exit_code == 0
    assert "validada com sucesso" in result.stdout


def test_db_check_handles_database_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail() -> bool:
        raise DatabaseError("postgres offline")

    monkeypatch.setattr(cli, "check_connection", _fail)

    result = runner.invoke(cli.app, ["db", "check"])

    assert result.exit_code == 1
    assert "postgres offline" in result.stderr


def test_db_init_applies_migrations(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_conn = MagicMock()

    @contextmanager
    def _fake_get_connection(*args: Any, **kwargs: Any) -> Any:
        yield fake_conn

    monkeypatch.setattr(cli, "get_connection", _fake_get_connection)
    monkeypatch.setattr(
        cli,
        "apply_sql_migrations",
        lambda conn, path: ["001_initial_schema.sql"],
    )

    result = runner.invoke(cli.app, ["db", "init", "--sql-dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "001_initial_schema.sql" in result.stdout
