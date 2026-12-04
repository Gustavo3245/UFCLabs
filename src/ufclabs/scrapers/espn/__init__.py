"""Coletor e parsers para a ESPN MMA JSON API."""

from __future__ import annotations

from ufclabs.scrapers.espn.client import EspnClient, EspnEventBundle
from ufclabs.scrapers.espn.parsers import (
    extract_espn_id_from_ref,
    parse_espn_event,
    parse_espn_fight,
    parse_espn_fight_stats,
    parse_espn_fighter,
    parse_espn_judge_scorecards,
)

__all__ = [
    "EspnClient",
    "EspnEventBundle",
    "extract_espn_id_from_ref",
    "parse_espn_event",
    "parse_espn_fight",
    "parse_espn_fight_stats",
    "parse_espn_fighter",
    "parse_espn_judge_scorecards",
]
