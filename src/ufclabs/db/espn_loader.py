"""Loaders UPSERT idempotentes da ESPN MMA API para o schema `raw` do PostgreSQL."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg

from ufclabs.models import (
    RawEspnEvent,
    RawEspnFight,
    RawEspnFighter,
    RawEspnFightStat,
    RawEspnJudgeScorecard,
)
from ufclabs.scrapers.espn.client import EspnEventBundle
from ufclabs.utils.logging import get_logger

logger = get_logger(__name__)

_UPSERT_EVENT_SQL = """
INSERT INTO raw.espn_events (
    event_id, event_url, name, short_name, season_year, event_date_raw,
    venue_name, city, state, country, status, scraped_at
)
VALUES (
    %(event_id)s, %(event_url)s, %(name)s, %(short_name)s, %(season_year)s, %(event_date_raw)s,
    %(venue_name)s, %(city)s, %(state)s, %(country)s, %(status)s, NOW()
)
ON CONFLICT (event_id) DO UPDATE SET
    event_url = EXCLUDED.event_url,
    name = EXCLUDED.name,
    short_name = EXCLUDED.short_name,
    season_year = EXCLUDED.season_year,
    event_date_raw = EXCLUDED.event_date_raw,
    venue_name = EXCLUDED.venue_name,
    city = EXCLUDED.city,
    state = EXCLUDED.state,
    country = EXCLUDED.country,
    status = EXCLUDED.status,
    scraped_at = NOW();
"""

_UPSERT_FIGHTER_SQL = """
INSERT INTO raw.espn_fighters (
    fighter_id, fighter_url, full_name, first_name, last_name, nickname,
    gender, is_active, height_inches, height_raw, weight_lbs, weight_raw,
    reach_inches, reach_raw, stance_raw, dob_raw, citizenship, country_code,
    association_name, weight_class_raw, record_raw, scraped_at
)
VALUES (
    %(fighter_id)s, %(fighter_url)s, %(full_name)s, %(first_name)s, %(last_name)s, %(nickname)s,
    %(gender)s, %(is_active)s, %(height_inches)s, %(height_raw)s, %(weight_lbs)s, %(weight_raw)s,
    %(reach_inches)s, %(reach_raw)s, %(stance_raw)s, %(dob_raw)s, %(citizenship)s,
    %(country_code)s, %(association_name)s, %(weight_class_raw)s, %(record_raw)s, NOW()
)
ON CONFLICT (fighter_id) DO UPDATE SET
    fighter_url = EXCLUDED.fighter_url,
    full_name = EXCLUDED.full_name,
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    nickname = EXCLUDED.nickname,
    gender = EXCLUDED.gender,
    is_active = EXCLUDED.is_active,
    height_inches = EXCLUDED.height_inches,
    height_raw = EXCLUDED.height_raw,
    weight_lbs = EXCLUDED.weight_lbs,
    weight_raw = EXCLUDED.weight_raw,
    reach_inches = EXCLUDED.reach_inches,
    reach_raw = EXCLUDED.reach_raw,
    stance_raw = EXCLUDED.stance_raw,
    dob_raw = EXCLUDED.dob_raw,
    citizenship = EXCLUDED.citizenship,
    country_code = EXCLUDED.country_code,
    association_name = EXCLUDED.association_name,
    weight_class_raw = EXCLUDED.weight_class_raw,
    record_raw = EXCLUDED.record_raw,
    scraped_at = NOW();
"""

_UPSERT_FIGHT_SQL = """
INSERT INTO raw.espn_fights (
    fight_id, fight_url, event_id, bout_order, card_segment, fighter_a_id, fighter_b_id,
    winner_id, status_name_raw, weight_class_raw, scheduled_rounds, format_desc_raw,
    is_title_bout, method_name_raw, method_display_raw, finish_round, finish_clock_raw,
    referee_name, status, scraped_at
)
VALUES (
    %(fight_id)s, %(fight_url)s, %(event_id)s, %(bout_order)s, %(card_segment)s,
    %(fighter_a_id)s, %(fighter_b_id)s, %(winner_id)s, %(status_name_raw)s, %(weight_class_raw)s,
    %(scheduled_rounds)s, %(format_desc_raw)s, %(is_title_bout)s, %(method_name_raw)s,
    %(method_display_raw)s, %(finish_round)s, %(finish_clock_raw)s, %(referee_name)s,
    %(status)s, NOW()
)
ON CONFLICT (fight_id) DO UPDATE SET
    fight_url = EXCLUDED.fight_url,
    event_id = EXCLUDED.event_id,
    bout_order = EXCLUDED.bout_order,
    card_segment = EXCLUDED.card_segment,
    fighter_a_id = EXCLUDED.fighter_a_id,
    fighter_b_id = EXCLUDED.fighter_b_id,
    winner_id = EXCLUDED.winner_id,
    status_name_raw = EXCLUDED.status_name_raw,
    weight_class_raw = EXCLUDED.weight_class_raw,
    scheduled_rounds = EXCLUDED.scheduled_rounds,
    format_desc_raw = EXCLUDED.format_desc_raw,
    is_title_bout = EXCLUDED.is_title_bout,
    method_name_raw = EXCLUDED.method_name_raw,
    method_display_raw = EXCLUDED.method_display_raw,
    finish_round = EXCLUDED.finish_round,
    finish_clock_raw = EXCLUDED.finish_clock_raw,
    referee_name = EXCLUDED.referee_name,
    status = EXCLUDED.status,
    scraped_at = NOW();
"""

_UPSERT_FIGHT_STAT_SQL = """
INSERT INTO raw.espn_fight_stats (
    fight_id, fighter_id, knockdowns, total_str_landed, total_str_attempted,
    sig_str_landed, sig_str_attempted, dist_head_landed, dist_head_attempted,
    dist_body_landed, dist_body_attempted, dist_leg_landed, dist_leg_attempted,
    clinch_head_landed, clinch_head_attempted, clinch_body_landed, clinch_body_attempted,
    clinch_leg_landed, clinch_leg_attempted, ground_head_landed, ground_head_attempted,
    ground_body_landed, ground_body_attempted, ground_leg_landed, ground_leg_attempted,
    td_landed, td_attempted, td_slams, sub_attempts, reversals, advances,
    advance_half_guard, advance_side, advance_mount, advance_back, ctrl_time_sec, scraped_at
)
VALUES (
    %(fight_id)s, %(fighter_id)s, %(knockdowns)s, %(total_str_landed)s, %(total_str_attempted)s,
    %(sig_str_landed)s, %(sig_str_attempted)s, %(dist_head_landed)s, %(dist_head_attempted)s,
    %(dist_body_landed)s, %(dist_body_attempted)s, %(dist_leg_landed)s, %(dist_leg_attempted)s,
    %(clinch_head_landed)s, %(clinch_head_attempted)s, %(clinch_body_landed)s,
    %(clinch_body_attempted)s, %(clinch_leg_landed)s, %(clinch_leg_attempted)s,
    %(ground_head_landed)s, %(ground_head_attempted)s, %(ground_body_landed)s,
    %(ground_body_attempted)s, %(ground_leg_landed)s, %(ground_leg_attempted)s,
    %(td_landed)s, %(td_attempted)s, %(td_slams)s, %(sub_attempts)s, %(reversals)s, %(advances)s,
    %(advance_half_guard)s, %(advance_side)s, %(advance_mount)s, %(advance_back)s,
    %(ctrl_time_sec)s, NOW()
)
ON CONFLICT (fight_id, fighter_id) DO UPDATE SET
    knockdowns = EXCLUDED.knockdowns,
    total_str_landed = EXCLUDED.total_str_landed,
    total_str_attempted = EXCLUDED.total_str_attempted,
    sig_str_landed = EXCLUDED.sig_str_landed,
    sig_str_attempted = EXCLUDED.sig_str_attempted,
    dist_head_landed = EXCLUDED.dist_head_landed,
    dist_head_attempted = EXCLUDED.dist_head_attempted,
    dist_body_landed = EXCLUDED.dist_body_landed,
    dist_body_attempted = EXCLUDED.dist_body_attempted,
    dist_leg_landed = EXCLUDED.dist_leg_landed,
    dist_leg_attempted = EXCLUDED.dist_leg_attempted,
    clinch_head_landed = EXCLUDED.clinch_head_landed,
    clinch_head_attempted = EXCLUDED.clinch_head_attempted,
    clinch_body_landed = EXCLUDED.clinch_body_landed,
    clinch_body_attempted = EXCLUDED.clinch_body_attempted,
    clinch_leg_landed = EXCLUDED.clinch_leg_landed,
    clinch_leg_attempted = EXCLUDED.clinch_leg_attempted,
    ground_head_landed = EXCLUDED.ground_head_landed,
    ground_head_attempted = EXCLUDED.ground_head_attempted,
    ground_body_landed = EXCLUDED.ground_body_landed,
    ground_body_attempted = EXCLUDED.ground_body_attempted,
    ground_leg_landed = EXCLUDED.ground_leg_landed,
    ground_leg_attempted = EXCLUDED.ground_leg_attempted,
    td_landed = EXCLUDED.td_landed,
    td_attempted = EXCLUDED.td_attempted,
    td_slams = EXCLUDED.td_slams,
    sub_attempts = EXCLUDED.sub_attempts,
    reversals = EXCLUDED.reversals,
    advances = EXCLUDED.advances,
    advance_half_guard = EXCLUDED.advance_half_guard,
    advance_side = EXCLUDED.advance_side,
    advance_mount = EXCLUDED.advance_mount,
    advance_back = EXCLUDED.advance_back,
    ctrl_time_sec = EXCLUDED.ctrl_time_sec,
    scraped_at = NOW();
"""

_UPSERT_SCORECARD_SQL = """
INSERT INTO raw.espn_judge_scorecards (
    fight_id, fighter_id, official_id, judge_name, score_order, score_value, scraped_at
)
VALUES (
    %(fight_id)s, %(fighter_id)s, %(official_id)s, %(judge_name)s,
    %(score_order)s, %(score_value)s, NOW()
)
ON CONFLICT (fight_id, fighter_id, official_id) DO UPDATE SET
    judge_name = EXCLUDED.judge_name,
    score_order = EXCLUDED.score_order,
    score_value = EXCLUDED.score_value,
    scraped_at = NOW();
"""


def get_existing_completed_event_ids(conn: psycopg.Connection[Any]) -> set[str]:
    """Retorna os `event_id` já persistidos com `status = 'completed'` em `raw.espn_events`."""
    with conn.cursor() as cur:
        cur.execute("SELECT event_id FROM raw.espn_events WHERE status = 'completed'")
        rows = cur.fetchall()
    return {str(row["event_id"]) for row in rows}


def get_existing_fighter_ids(conn: psycopg.Connection[Any]) -> set[str]:
    """Retorna todos os `fighter_id` já persistidos em `raw.espn_fighters`."""
    with conn.cursor() as cur:
        cur.execute("SELECT fighter_id FROM raw.espn_fighters")
        rows = cur.fetchall()
    return {str(row["fighter_id"]) for row in rows}


def upsert_espn_events(conn: psycopg.Connection[Any], events: Sequence[RawEspnEvent]) -> int:
    """Persiste eventos em `raw.espn_events` via UPSERT idempotente."""
    if not events:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_UPSERT_EVENT_SQL, [event.model_dump() for event in events])
    return len(events)


def upsert_espn_fighters(conn: psycopg.Connection[Any], fighters: Sequence[RawEspnFighter]) -> int:
    """Persiste lutadores em `raw.espn_fighters` via UPSERT idempotente."""
    if not fighters:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_UPSERT_FIGHTER_SQL, [fighter.model_dump() for fighter in fighters])
    return len(fighters)


def upsert_espn_fights(conn: psycopg.Connection[Any], fights: Sequence[RawEspnFight]) -> int:
    """Persiste lutas em `raw.espn_fights` via UPSERT idempotente."""
    if not fights:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_UPSERT_FIGHT_SQL, [fight.model_dump() for fight in fights])
    return len(fights)


def sync_upcoming_event_fights(
    conn: psycopg.Connection[Any],
    event_id: str,
    active_fight_ids: Sequence[str],
) -> int:
    """Remove lutas `upcoming` obsoletas/canceladas de um evento futuro sem tocar em `completed`."""
    with conn.cursor() as cur:
        if active_fight_ids:
            cur.execute(
                """
                DELETE FROM raw.espn_fights
                WHERE event_id = %s
                  AND status = 'upcoming'
                  AND NOT (fight_id = ANY(%s))
                """,
                (event_id, list(active_fight_ids)),
            )
        else:
            cur.execute(
                """
                DELETE FROM raw.espn_fights
                WHERE event_id = %s
                  AND status = 'upcoming'
                """,
                (event_id,),
            )
        return cur.rowcount


def upsert_espn_fight_stats(
    conn: psycopg.Connection[Any],
    stats: Sequence[RawEspnFightStat],
) -> int:
    """Persiste estatísticas de luta em `raw.espn_fight_stats` via UPSERT idempotente."""
    if not stats:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_UPSERT_FIGHT_STAT_SQL, [stat.model_dump() for stat in stats])
    return len(stats)


def upsert_espn_judge_scorecards(
    conn: psycopg.Connection[Any],
    scorecards: Sequence[RawEspnJudgeScorecard],
) -> int:
    """Persiste pontuações de juízes em `raw.espn_judge_scorecards` via UPSERT idempotente."""
    if not scorecards:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_UPSERT_SCORECARD_SQL, [card.model_dump() for card in scorecards])
    return len(scorecards)


def persist_espn_event_bundle(
    conn: psycopg.Connection[Any],
    bundle: EspnEventBundle,
) -> dict[str, int]:
    """Persiste um `EspnEventBundle` completo em `raw.espn_*` de forma idempotente."""
    counts = {
        "events": upsert_espn_events(conn, [bundle.event]),
        "fighters": upsert_espn_fighters(conn, bundle.fighters),
        "fights": upsert_espn_fights(conn, bundle.fights),
        "fight_stats": upsert_espn_fight_stats(conn, bundle.fight_stats),
        "judge_scorecards": upsert_espn_judge_scorecards(conn, bundle.judge_scorecards),
        "removed_upcoming_fights": 0,
    }
    if bundle.event.status == "upcoming":
        counts["removed_upcoming_fights"] = sync_upcoming_event_fights(
            conn,
            bundle.event.event_id,
            [fight.fight_id for fight in bundle.fights],
        )

    logger.info("espn_event_bundle_persisted", event_id=bundle.event.event_id, **counts)
    return counts
