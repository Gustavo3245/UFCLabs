"""Contratos Pydantic v2 para validação dos registros da camada raw."""

from __future__ import annotations

from ufclabs.models.espn import (
    RawEspnEvent,
    RawEspnFight,
    RawEspnFighter,
    RawEspnFightStat,
    RawEspnJudgeScorecard,
)
from ufclabs.models.ufcstats import (
    EventStatus,
    RawUfcStatsEvent,
    RawUfcStatsFight,
    RawUfcStatsFighter,
    RawUfcStatsRoundStat,
    normalize_raw_text,
)

__all__ = [
    "EventStatus",
    "RawEspnEvent",
    "RawEspnFight",
    "RawEspnFightStat",
    "RawEspnFighter",
    "RawEspnJudgeScorecard",
    "RawUfcStatsEvent",
    "RawUfcStatsFight",
    "RawUfcStatsFighter",
    "RawUfcStatsRoundStat",
    "normalize_raw_text",
]
