"""Testes unitários para aplicação idempotente das migrations SQL."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import psycopg
import pytest

from ufclabs.db.bootstrap import apply_sql_migrations, list_sql_migrations
from ufclabs.exceptions import DatabaseError


def test_list_sql_migrations_returns_sorted_files(tmp_path: Path) -> None:
    (tmp_path / "002_indexes.sql").write_text("SELECT 2;", encoding="utf-8")
    (tmp_path / "001_schema.sql").write_text("SELECT 1;", encoding="utf-8")
    (tmp_path / "README.md").write_text("ignore", encoding="utf-8")

    files = list_sql_migrations(tmp_path)

    assert [f.name for f in files] == ["001_schema.sql", "002_indexes.sql"]


def test_list_sql_migrations_raises_when_missing(tmp_path: Path) -> None:
    with pytest.raises(DatabaseError, match="não encontrado"):
        list_sql_migrations(tmp_path / "inexistente")


def test_list_sql_migrations_raises_when_empty(tmp_path: Path) -> None:
    with pytest.raises(DatabaseError, match=r"Nenhum arquivo \.sql"):
        list_sql_migrations(tmp_path)


def test_apply_sql_migrations_executes_in_order(tmp_path: Path) -> None:
    (tmp_path / "001_init.sql").write_text("CREATE SCHEMA IF NOT EXISTS raw;", encoding="utf-8")
    (tmp_path / "002_extra.sql").write_text("SELECT 1;", encoding="utf-8")

    fake_cursor = MagicMock()
    fake_conn = MagicMock()
    fake_conn.cursor.return_value.__enter__.return_value = fake_cursor

    applied = apply_sql_migrations(fake_conn, tmp_path)

    assert applied == ["001_init.sql", "002_extra.sql"]
    assert fake_cursor.execute.call_count == 2
    assert fake_cursor.execute.call_args_list[0].args[0] == "CREATE SCHEMA IF NOT EXISTS raw;"
    assert fake_cursor.execute.call_args_list[1].args[0] == "SELECT 1;"


def test_apply_sql_migrations_wraps_psycopg_error(tmp_path: Path) -> None:
    (tmp_path / "001_broken.sql").write_text("INVALID SQL;", encoding="utf-8")

    fake_cursor = MagicMock()
    fake_cursor.execute.side_effect = psycopg.ProgrammingError("syntax error")
    fake_conn = MagicMock()
    fake_conn.cursor.return_value.__enter__.return_value = fake_cursor

    with pytest.raises(DatabaseError, match="syntax error"):
        apply_sql_migrations(fake_conn, tmp_path)
