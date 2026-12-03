"""Aplicação idempotente das migrations SQL iniciais em `sql/`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import psycopg

from ufclabs.exceptions import DatabaseError
from ufclabs.utils.logging import get_logger

logger = get_logger(__name__)


def list_sql_migrations(sql_dir: Path) -> list[Path]:
    """Lista arquivos `.sql` ordenados lexicograficamente em `sql_dir`."""
    if not sql_dir.exists() or not sql_dir.is_dir():
        raise DatabaseError(f"Diretório de migrations SQL não encontrado: {sql_dir}")

    migrations = sorted(sql_dir.glob("*.sql"))
    if not migrations:
        raise DatabaseError(f"Nenhum arquivo .sql encontrado em: {sql_dir}")
    return migrations


def apply_sql_migrations(
    conn: psycopg.Connection[Any],
    sql_dir: Path,
) -> list[str]:
    """Executa cada migration SQL em ordem e retorna os nomes aplicados."""
    migrations = list_sql_migrations(sql_dir)
    applied: list[str] = []

    try:
        with conn.cursor() as cur:
            for migration_path in migrations:
                sql_script = migration_path.read_text(encoding="utf-8")
                logger.info("db_applying_migration", migration=migration_path.name)
                cur.execute(sql_script)
                applied.append(migration_path.name)
    except psycopg.Error as exc:
        logger.error("db_migration_failed", error=str(exc))
        raise DatabaseError(f"Falha ao aplicar migrations SQL: {exc}") from exc

    logger.info("db_migrations_completed", count=len(applied), migrations=applied)
    return applied
