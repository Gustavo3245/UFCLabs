"""Gerenciamento de conexões PostgreSQL via psycopg v3."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import dict_row

from ufclabs.config import Settings, get_settings
from ufclabs.exceptions import DatabaseError
from ufclabs.utils.logging import get_logger

logger = get_logger(__name__)


@contextmanager
def get_connection(
    settings: Settings | None = None,
) -> Iterator[psycopg.Connection[dict[str, Any]]]:
    """Abre uma conexão transacional com o PostgreSQL e garante fechamento limpo."""
    cfg = settings or get_settings()
    try:
        conn = psycopg.connect(cfg.get_database_dsn(), row_factory=dict_row)
    except psycopg.Error as exc:
        logger.error("db_connection_failed", error=str(exc))
        raise DatabaseError(f"Não foi possível conectar ao PostgreSQL: {exc}") from exc

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_connection(settings: Settings | None = None) -> bool:
    """Valida conectividade executando uma consulta leve (`SELECT 1`)."""
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 AS ok")
        row = cur.fetchone()
        return bool(row and row.get("ok") == 1)
