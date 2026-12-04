"""Testes unitários para os modelos Pydantic v2 da camada raw da ESPN MMA API."""

from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from ufclabs.models import (
    RawEspnEvent,
    RawEspnFight,
    RawEspnFighter,
    RawEspnFightStat,
    RawEspnJudgeScorecard,
)


def test_raw_espn_event_validates_fields() -> None:
    event = RawEspnEvent(
        event_id="600051441",
        event_url="https://sports.core.api.espn.com/v2/sports/mma/leagues/ufc/events/600051441",
        name="  UFC Fight Night: Dern vs Ribas 2 ",
        season_year=2025,
        event_date_raw="2025-01-11T21:00Z",
        venue_name="Meta APEX",
        city="Las Vegas",
        state="NV",
        country="USA",
        status="completed",
    )

    assert event.event_id == "600051441"
    assert event.name == "UFC Fight Night: Dern vs Ribas 2"
    assert event.season_year == 2025


def test_raw_espn_fighter_accepts_numeric_and_normalizes_empty() -> None:
    fighter = RawEspnFighter(
        fighter_id="4423876",
        fighter_url="https://sports.core.api.espn.com/v2/sports/mma/athletes/4423876",
        full_name="Joe Solecki",
        nickname="--",
        height_inches=Decimal("69.0"),
        weight_lbs=Decimal("155.0"),
        reach_inches=Decimal("70.5"),
        citizenship="USA",
        country_code="USA",
        record_raw="13-6-0",
    )

    assert fighter.nickname is None
    assert fighter.reach_inches == Decimal("70.5")


def test_raw_espn_fight_and_stats_reject_negative_values() -> None:
    fight = RawEspnFight(
        fight_id="401744281",
        fight_url="https://sports.core.api.espn.com/v2/sports/mma/leagues/ufc/events/600051441/competitions/401744281",
        event_id="600051441",
        bout_order=14,
        card_segment="prelims1",
        fighter_a_id="4423876",
        fighter_b_id="5144099",
        winner_id="5144099",
        scheduled_rounds=3,
        status="completed",
    )
    stat = RawEspnFightStat(
        fight_id=fight.fight_id,
        fighter_id=fight.fighter_a_id,
        sig_str_landed=28,
        sig_str_attempted=68,
        ctrl_time_sec=36,
    )
    score = RawEspnJudgeScorecard(
        fight_id=fight.fight_id,
        fighter_id=fight.fighter_a_id,
        official_id="2593952",
        judge_name="Sal D'amato",
        score_order=3,
        score_value=Decimal("28.0"),
    )

    assert stat.ctrl_time_sec == 36
    assert score.score_value == Decimal("28.0")

    with pytest.raises(ValidationError):
        RawEspnFightStat(fight_id="401744281", fighter_id="4423876", sig_str_landed=-1)
