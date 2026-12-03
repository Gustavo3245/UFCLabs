"""Testes unitários para os modelos Pydantic v2 da camada raw do UFCStats."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from ufclabs.models import (
    RawUfcStatsEvent,
    RawUfcStatsFight,
    RawUfcStatsFighter,
    RawUfcStatsRoundStat,
    normalize_raw_text,
)


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        (None, None),
        ("", None),
        ("   \n\t  ", None),
        ("--", None),
        ("---", None),
        ("  5' 11\"  ", "5' 11\""),
        ("  24   of\n 48 ", "24 of 48"),
    ],
)
def test_normalize_raw_text(raw_value: object, expected: str | None) -> None:
    assert normalize_raw_text(raw_value) == expected


def test_raw_event_validates_and_normalizes() -> None:
    event = RawUfcStatsEvent(
        event_id="  abc123def456  ",
        event_url="http://www.ufcstats.com/event-details/abc123def456",
        name="  UFC   310:   Main Event  ",
        date_raw="December 07, 2024",
        location_raw="  --  ",
        status="completed",
    )

    assert event.event_id == "abc123def456"
    assert event.name == "UFC 310: Main Event"
    assert event.location_raw is None


def test_raw_event_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        RawUfcStatsEvent(
            event_id="abc123",
            event_url="http://www.ufcstats.com/event-details/abc123",
            name="UFC Test",
            status="cancelled",  # type: ignore[arg-type]
        )


def test_raw_fighter_normalizes_missing_markers() -> None:
    fighter = RawUfcStatsFighter(
        fighter_id="f1",
        fighter_url="http://www.ufcstats.com/fighter-details/f1",
        first_name="Alex",
        last_name="Pereira",
        nickname="  Poatan  ",
        height_raw="6' 4\"",
        weight_raw="205 lbs.",
        reach_raw="--",
        stance_raw="Orthodox",
        dob_raw="Jul 07, 1987",
        record_raw="Record: 12-2-0",
    )

    assert fighter.nickname == "Poatan"
    assert fighter.reach_raw is None


def test_raw_fight_and_round_stat_constraints() -> None:
    fight = RawUfcStatsFight(
        fight_id="fight1",
        fight_url="http://www.ufcstats.com/fight-details/fight1",
        event_id="event1",
        bout_order=1,
        fighter_a_id="fa",
        fighter_b_id="fb",
        winner_id="fa",
        is_title_bout=True,
        status="completed",
    )
    stat = RawUfcStatsRoundStat(
        fight_id=fight.fight_id,
        fighter_id=fight.fighter_a_id,
        round_number=1,
        kd_raw="1",
        sig_str_raw="24 of 48",
        ctrl_raw="--",
    )

    assert stat.ctrl_raw is None
    assert stat.round_number == 1

    with pytest.raises(ValidationError):
        RawUfcStatsRoundStat(
            fight_id="fight1",
            fighter_id="fa",
            round_number=0,
        )
