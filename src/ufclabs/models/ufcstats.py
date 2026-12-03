"""Modelos Pydantic v2 que espelham as tabelas `raw.ufcstats_*` do PostgreSQL."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

EventStatus = Literal["completed", "upcoming"]

_EMPTY_MARKERS: frozenset[str] = frozenset({"", "-", "--", "---", "n/a", "N/A"})


def normalize_raw_text(value: object) -> str | None:
    """Colapsa espaços em branco e converte marcadores vazios do UFCStats para `None`."""
    if value is None:
        return None
    cleaned = " ".join(str(value).split())
    if cleaned in _EMPTY_MARKERS:
        return None
    return cleaned


def _strip_required(value: object) -> str:
    cleaned = " ".join(str(value).split())
    if not cleaned:
        raise ValueError("Campo obrigatório não pode ser vazio")
    return cleaned


RawText = Annotated[str | None, BeforeValidator(normalize_raw_text)]
RequiredText = Annotated[str, BeforeValidator(_strip_required)]


class _RawBaseModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class RawUfcStatsEvent(_RawBaseModel):
    """Espelho de `raw.ufcstats_events`."""

    event_id: RequiredText
    event_url: RequiredText
    name: RequiredText
    date_raw: RawText = None
    location_raw: RawText = None
    status: EventStatus


class RawUfcStatsFighter(_RawBaseModel):
    """Espelho de `raw.ufcstats_fighters`."""

    fighter_id: RequiredText
    fighter_url: RequiredText
    first_name: RawText = None
    last_name: RawText = None
    nickname: RawText = None
    height_raw: RawText = None
    weight_raw: RawText = None
    reach_raw: RawText = None
    stance_raw: RawText = None
    dob_raw: RawText = None
    record_raw: RawText = None


class RawUfcStatsFight(_RawBaseModel):
    """Espelho de `raw.ufcstats_fights`."""

    fight_id: RequiredText
    fight_url: RequiredText
    event_id: RequiredText
    bout_order: int | None = Field(default=None, ge=1)
    fighter_a_id: RequiredText
    fighter_b_id: RequiredText
    winner_id: RawText = None
    outcome_raw: RawText = None
    weight_class_raw: RawText = None
    method_raw: RawText = None
    round_raw: RawText = None
    time_raw: RawText = None
    time_format_raw: RawText = None
    referee_raw: RawText = None
    details_raw: RawText = None
    is_title_bout: bool = False
    bonus_raw: RawText = None
    status: EventStatus


class RawUfcStatsRoundStat(_RawBaseModel):
    """Espelho de `raw.ufcstats_round_stats`."""

    fight_id: RequiredText
    fighter_id: RequiredText
    round_number: int = Field(ge=1)
    kd_raw: RawText = None
    sig_str_raw: RawText = None
    sig_str_pct_raw: RawText = None
    total_str_raw: RawText = None
    td_raw: RawText = None
    td_pct_raw: RawText = None
    sub_att_raw: RawText = None
    rev_raw: RawText = None
    ctrl_raw: RawText = None
    head_str_raw: RawText = None
    body_str_raw: RawText = None
    leg_str_raw: RawText = None
    distance_str_raw: RawText = None
    clinch_str_raw: RawText = None
    ground_str_raw: RawText = None
