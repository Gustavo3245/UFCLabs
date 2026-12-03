"""Contratos Pydantic v2 para validação dos registros da camada raw."""

from __future__ import annotations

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
    "RawUfcStatsEvent",
    "RawUfcStatsFight",
    "RawUfcStatsFighter",
    "RawUfcStatsRoundStat",
    "normalize_raw_text",
]
