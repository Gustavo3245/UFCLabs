"""Testes unitários offline para os parsers JSON da ESPN usando fixtures reais."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from ufclabs.exceptions import ScraperParseError
from ufclabs.scrapers.espn.parsers import (
    extract_espn_id_from_ref,
    parse_espn_event,
    parse_espn_fight,
    parse_espn_fight_stats,
    parse_espn_fighter,
    parse_espn_judge_scorecards,
)

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "espn"


def _load_fixture(name: str) -> dict[str, Any]:
    return dict(json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8")))


def test_extract_espn_id_from_ref() -> None:
    url = "http://sports.core.api.espn.com/v2/sports/mma/athletes/4423876?lang=en&region=us"
    assert extract_espn_id_from_ref(url) == "4423876"

    with pytest.raises(ScraperParseError):
        extract_espn_id_from_ref("https://sports.core.api.espn.com/")


def test_parse_espn_event_completed_with_venue() -> None:
    payload = _load_fixture("event_completed.json")
    venue = _load_fixture("venue.json")

    event = parse_espn_event(payload, status="completed", venue=venue)

    assert event.event_id == "600051441"
    assert event.name == "UFC Fight Night: Dern vs Ribas 2"
    assert event.season_year == 2025
    assert event.venue_name == "Meta APEX"
    assert event.city == "Las Vegas"
    assert event.state == "NV"
    assert event.country == "USA"
    assert event.status == "completed"


def test_parse_espn_event_upcoming() -> None:
    payload = _load_fixture("event_upcoming.json")

    event = parse_espn_event(payload, status="upcoming")

    assert event.event_id == "600062700"
    assert event.season_year == 2026
    assert event.status == "upcoming"


def test_parse_espn_fighter_with_records() -> None:
    athlete = _load_fixture("athlete.json")
    records = _load_fixture("athlete_records.json")

    fighter = parse_espn_fighter(athlete, records_payload=records)

    assert fighter.fighter_id == "4423876"
    assert fighter.full_name == "Joe Solecki"
    assert fighter.height_inches == Decimal("69.0")
    assert fighter.weight_lbs == Decimal("155.0")
    assert fighter.reach_inches == Decimal("70.5")
    assert fighter.stance_raw == "Orthodox"
    assert fighter.citizenship == "USA"
    assert fighter.country_code == "USA"
    assert fighter.association_name == "Salty Dog Jiu Jitsu"
    assert fighter.record_raw == "13-6-0"


def test_parse_espn_fight_completed_decision_with_referee() -> None:
    event_payload = _load_fixture("event_completed.json")
    status_payload = _load_fixture("competition_status_decision.json")
    officials_payload = _load_fixture("competition_officials.json")

    fight = parse_espn_fight(
        event_payload["competitions"][0],
        event_id="600051441",
        status_payload=status_payload,
        officials_payload=officials_payload,
    )

    assert fight.fight_id == "401744281"
    assert fight.bout_order == 14
    assert fight.card_segment == "prelims1"
    assert fight.weight_class_raw == "Lightweight"
    assert fight.scheduled_rounds == 3
    assert fight.status == "completed"
    assert fight.method_name_raw == "decision---unanimous"
    assert fight.method_display_raw == "Decision - Unanimous"
    assert fight.finish_round == 3
    assert fight.finish_clock_raw == "5:00"
    assert fight.referee_name == "Kerry Hatley"
    assert fight.winner_id is not None
    assert fight.winner_id in {fight.fighter_a_id, fight.fighter_b_id}


def test_parse_espn_fight_upcoming_clears_finish_fields() -> None:
    event_payload = _load_fixture("event_upcoming.json")
    upcoming_status = {
        "period": 0,
        "displayClock": "0:00",
        "type": {"name": "STATUS_SCHEDULED", "state": "pre", "completed": False},
    }

    fight = parse_espn_fight(
        event_payload["competitions"][0],
        event_id="600062700",
        status_payload=upcoming_status,
    )

    assert fight.status == "upcoming"
    assert fight.winner_id is None
    assert fight.method_name_raw is None
    assert fight.finish_round is None
    assert fight.finish_clock_raw is None


def test_parse_espn_fight_stats_maps_all_core_metrics() -> None:
    stats_payload = _load_fixture("competitor_statistics.json")

    stat = parse_espn_fight_stats(stats_payload, fight_id="401744281", fighter_id="4423876")

    assert stat.knockdowns == 0
    assert stat.total_str_landed == 52
    assert stat.total_str_attempted == 98
    assert stat.sig_str_landed == 28
    assert stat.sig_str_attempted == 68
    assert stat.dist_head_landed == 22
    assert stat.dist_head_attempted == 57
    assert stat.dist_body_landed == 1
    assert stat.dist_leg_landed == 3
    assert stat.ground_head_landed == 2
    assert stat.td_landed == 1
    assert stat.td_attempted == 1
    assert stat.sub_attempts == 1
    assert stat.ctrl_time_sec == 36


def test_parse_espn_judge_scorecards_joins_official_names() -> None:
    linescores = _load_fixture("competitor_linescores.json")
    officials = _load_fixture("competition_officials.json")

    cards = parse_espn_judge_scorecards(
        linescores,
        fight_id="401744281",
        fighter_id="4423876",
        officials_payload=officials,
    )

    assert len(cards) == 3
    by_id = {card.official_id: card for card in cards}
    assert by_id["2593952"].judge_name == "Sal D'amato"
    assert by_id["2593952"].score_value == Decimal("28.0")
    assert sorted(card.score_value for card in cards) == [
        Decimal("27.0"),
        Decimal("28.0"),
        Decimal("28.0"),
    ]
