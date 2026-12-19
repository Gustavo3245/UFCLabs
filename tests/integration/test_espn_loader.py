"""Testes de integração para o loader UPSERT idempotente da ESPN no PostgreSQL."""

from __future__ import annotations

from decimal import Decimal

import pytest

from ufclabs.db import (
    get_connection,
    get_existing_completed_event_ids,
    get_existing_fighter_ids,
    persist_espn_event_bundle,
)
from ufclabs.models import (
    RawEspnEvent,
    RawEspnFight,
    RawEspnFighter,
    RawEspnFightStat,
    RawEspnJudgeScorecard,
)
from ufclabs.scrapers.espn.client import EspnEventBundle

_TEST_EVENT_ID = "test-espn-event-001"
_TEST_FIGHTER_A = "test-espn-fighter-a"
_TEST_FIGHTER_B = "test-espn-fighter-b"
_TEST_FIGHT_1 = "test-espn-fight-1"
_TEST_FIGHT_2 = "test-espn-fight-2"


def _cleanup_test_rows() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM raw.espn_judge_scorecards WHERE fight_id IN (%s, %s)",
            (_TEST_FIGHT_1, _TEST_FIGHT_2),
        )
        cur.execute(
            "DELETE FROM raw.espn_fight_stats WHERE fight_id IN (%s, %s)",
            (_TEST_FIGHT_1, _TEST_FIGHT_2),
        )
        cur.execute("DELETE FROM raw.espn_fights WHERE event_id = %s", (_TEST_EVENT_ID,))
        cur.execute(
            "DELETE FROM raw.espn_fighters WHERE fighter_id IN (%s, %s)",
            (_TEST_FIGHTER_A, _TEST_FIGHTER_B),
        )
        cur.execute("DELETE FROM raw.espn_events WHERE event_id = %s", (_TEST_EVENT_ID,))


@pytest.mark.integration
def test_persist_espn_bundle_is_idempotent_and_syncs_upcoming_bouts() -> None:
    _cleanup_test_rows()
    try:
        fighters = [
            RawEspnFighter(
                fighter_id=_TEST_FIGHTER_A,
                fighter_url="https://example.test/athletes/a",
                full_name="Alex Test",
                height_inches=Decimal("76.0"),
                weight_lbs=Decimal("205.0"),
                citizenship="Brazil",
                country_code="BRA",
            ),
            RawEspnFighter(
                fighter_id=_TEST_FIGHTER_B,
                fighter_url="https://example.test/athletes/b",
                full_name="John Test",
                citizenship="USA",
                country_code="USA",
            ),
        ]

        upcoming_bundle_v1 = EspnEventBundle(
            event=RawEspnEvent(
                event_id=_TEST_EVENT_ID,
                event_url="https://example.test/events/1",
                name="UFC Test Night",
                season_year=2026,
                status="upcoming",
            ),
            fighters=fighters,
            fights=[
                RawEspnFight(
                    fight_id=_TEST_FIGHT_1,
                    fight_url="https://example.test/fights/1",
                    event_id=_TEST_EVENT_ID,
                    bout_order=1,
                    fighter_a_id=_TEST_FIGHTER_A,
                    fighter_b_id=_TEST_FIGHTER_B,
                    status="upcoming",
                ),
                RawEspnFight(
                    fight_id=_TEST_FIGHT_2,
                    fight_url="https://example.test/fights/2",
                    event_id=_TEST_EVENT_ID,
                    bout_order=2,
                    fighter_a_id=_TEST_FIGHTER_B,
                    fighter_b_id=_TEST_FIGHTER_A,
                    status="upcoming",
                ),
            ],
            fight_stats=[],
            judge_scorecards=[],
        )

        # 1a execução: insere 2 lutas upcoming
        with get_connection() as conn:
            persist_espn_event_bundle(conn, upcoming_bundle_v1)

        # 2a execução: luta 2 foi cancelada -> deve remover luta 2 sem duplicar luta 1
        upcoming_bundle_v2 = EspnEventBundle(
            event=upcoming_bundle_v1.event,
            fighters=fighters,
            fights=[upcoming_bundle_v1.fights[0]],
            fight_stats=[],
            judge_scorecards=[],
        )
        with get_connection() as conn:
            counts = persist_espn_event_bundle(conn, upcoming_bundle_v2)

        assert counts["removed_upcoming_fights"] == 1

        # 3a execução: evento foi concluído com stats e scorecards (rodar 2x = idempotente)
        completed_bundle = EspnEventBundle(
            event=RawEspnEvent(
                event_id=_TEST_EVENT_ID,
                event_url="https://example.test/events/1",
                name="UFC Test Night (Final)",
                season_year=2026,
                status="completed",
            ),
            fighters=fighters,
            fights=[
                RawEspnFight(
                    fight_id=_TEST_FIGHT_1,
                    fight_url="https://example.test/fights/1",
                    event_id=_TEST_EVENT_ID,
                    bout_order=1,
                    fighter_a_id=_TEST_FIGHTER_A,
                    fighter_b_id=_TEST_FIGHTER_B,
                    winner_id=_TEST_FIGHTER_A,
                    method_display_raw="Decision - Unanimous",
                    finish_round=3,
                    status="completed",
                )
            ],
            fight_stats=[
                RawEspnFightStat(
                    fight_id=_TEST_FIGHT_1,
                    fighter_id=_TEST_FIGHTER_A,
                    sig_str_landed=40,
                    sig_str_attempted=80,
                    ctrl_time_sec=120,
                )
            ],
            judge_scorecards=[
                RawEspnJudgeScorecard(
                    fight_id=_TEST_FIGHT_1,
                    fighter_id=_TEST_FIGHTER_A,
                    official_id="judge-1",
                    judge_name="Judge Test",
                    score_order=1,
                    score_value=Decimal("30.0"),
                )
            ],
        )

        with get_connection() as conn:
            persist_espn_event_bundle(conn, completed_bundle)
            persist_espn_event_bundle(conn, completed_bundle)
            completed_ids = get_existing_completed_event_ids(conn)
            fighter_ids = get_existing_fighter_ids(conn)
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT count(*) AS cnt FROM raw.espn_fights WHERE event_id = %s",
                    (_TEST_EVENT_ID,),
                )
                row = cur.fetchone()
                assert row is not None and row["cnt"] == 1

        assert _TEST_EVENT_ID in completed_ids
        assert {_TEST_FIGHTER_A, _TEST_FIGHTER_B}.issubset(fighter_ids)
    finally:
        _cleanup_test_rows()
