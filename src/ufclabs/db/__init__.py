"""Camada de acesso a dados PostgreSQL (conexão e loaders da camada raw)."""

from __future__ import annotations

from ufclabs.db.bootstrap import apply_sql_migrations, list_sql_migrations
from ufclabs.db.connection import check_connection, get_connection
from ufclabs.db.espn_loader import (
    get_existing_completed_event_ids,
    get_existing_fighter_ids,
    persist_espn_event_bundle,
    sync_upcoming_event_fights,
    upsert_espn_events,
    upsert_espn_fight_stats,
    upsert_espn_fighters,
    upsert_espn_fights,
    upsert_espn_judge_scorecards,
)

__all__ = [
    "apply_sql_migrations",
    "check_connection",
    "get_connection",
    "get_existing_completed_event_ids",
    "get_existing_fighter_ids",
    "list_sql_migrations",
    "persist_espn_event_bundle",
    "sync_upcoming_event_fights",
    "upsert_espn_events",
    "upsert_espn_fight_stats",
    "upsert_espn_fighters",
    "upsert_espn_fights",
    "upsert_espn_judge_scorecards",
]
