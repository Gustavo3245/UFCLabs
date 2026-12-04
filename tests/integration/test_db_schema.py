"""Testes de integração contra o PostgreSQL local (Docker) validando schemas e campos."""

from __future__ import annotations

import pytest

from ufclabs.config import get_settings
from ufclabs.db import apply_sql_migrations, check_connection, get_connection

EXPECTED_TABLES: dict[str, set[str]] = {
    "raw": {
        "ufcstats_events",
        "ufcstats_fighters",
        "ufcstats_fights",
        "ufcstats_round_stats",
        "ufc_rankings",
        "wikidata_fighters",
        "espn_events",
        "espn_fighters",
        "espn_fights",
        "espn_fight_stats",
        "espn_judge_scorecards",
    },
    "staging": {
        "events",
        "fighters",
        "fighter_external_ids",
        "fights",
        "fight_round_stats",
    },
    "marts": {
        "fighter_profiles",
        "weightclass_benchmarks",
        "upcoming_card_matchups",
    },
}

EXPECTED_RAW_COLUMNS: dict[str, set[str]] = {
    "ufcstats_events": {
        "event_id",
        "event_url",
        "name",
        "date_raw",
        "location_raw",
        "status",
        "scraped_at",
    },
    "ufcstats_fighters": {
        "fighter_id",
        "fighter_url",
        "first_name",
        "last_name",
        "nickname",
        "height_raw",
        "weight_raw",
        "reach_raw",
        "stance_raw",
        "dob_raw",
        "record_raw",
        "scraped_at",
    },
    "ufcstats_fights": {
        "fight_id",
        "fight_url",
        "event_id",
        "bout_order",
        "fighter_a_id",
        "fighter_b_id",
        "winner_id",
        "outcome_raw",
        "weight_class_raw",
        "method_raw",
        "round_raw",
        "time_raw",
        "time_format_raw",
        "referee_raw",
        "details_raw",
        "is_title_bout",
        "bonus_raw",
        "status",
        "scraped_at",
    },
    "ufcstats_round_stats": {
        "fight_id",
        "fighter_id",
        "round_number",
        "kd_raw",
        "sig_str_raw",
        "sig_str_pct_raw",
        "total_str_raw",
        "td_raw",
        "td_pct_raw",
        "sub_att_raw",
        "rev_raw",
        "ctrl_raw",
        "head_str_raw",
        "body_str_raw",
        "leg_str_raw",
        "distance_str_raw",
        "clinch_str_raw",
        "ground_str_raw",
        "scraped_at",
    },
}


@pytest.mark.integration
def test_postgres_connection_and_idempotent_bootstrap() -> None:
    settings = get_settings()
    assert check_connection(settings) is True

    with get_connection(settings) as conn:
        first_run = apply_sql_migrations(conn, settings.sql_dir)
    with get_connection(settings) as conn:
        second_run = apply_sql_migrations(conn, settings.sql_dir)

    assert first_run == ["001_initial_schema.sql", "002_espn_raw_schema.sql"]
    assert second_run == ["001_initial_schema.sql", "002_espn_raw_schema.sql"]


@pytest.mark.integration
def test_medallion_schemas_and_tables_exist() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema IN ('raw', 'staging', 'marts')
              AND table_type = 'BASE TABLE'
            """
        )
        rows = cur.fetchall()

    found: dict[str, set[str]] = {"raw": set(), "staging": set(), "marts": set()}
    for row in rows:
        found[str(row["table_schema"])].add(str(row["table_name"]))

    for schema_name, expected in EXPECTED_TABLES.items():
        assert expected.issubset(found[schema_name]), (
            f"Tabelas ausentes em {schema_name}: {expected - found[schema_name]}"
        )


@pytest.mark.integration
@pytest.mark.parametrize(("table_name", "expected_cols"), EXPECTED_RAW_COLUMNS.items())
def test_raw_ufcstats_columns_match_contract(table_name: str, expected_cols: set[str]) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'raw' AND table_name = %s
            """,
            (table_name,),
        )
        actual_cols = {str(row["column_name"]) for row in cur.fetchall()}

    assert actual_cols == expected_cols


@pytest.mark.integration
def test_raw_status_check_constraint_rejects_invalid_value() -> None:
    import psycopg

    with (
        pytest.raises(psycopg.errors.CheckViolation),
        get_connection() as conn,
        conn.cursor() as cur,
    ):
        cur.execute(
            """
            INSERT INTO raw.ufcstats_events (event_id, event_url, name, status)
            VALUES ('deadbeef', 'http://ufcstats.com/event-details/deadbeef', 'Test', 'invalid')
            """
        )
