"""Modelos Pydantic v2 que espelham as tabelas `raw.espn_*` do PostgreSQL."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from ufclabs.models.ufcstats import EventStatus, RawText, RequiredText


class _EspnRawBase(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class RawEspnEvent(_EspnRawBase):
    """Espelho de `raw.espn_events`."""

    event_id: RequiredText
    event_url: RequiredText
    name: RequiredText
    short_name: RawText = None
    season_year: int | None = Field(default=None, ge=1993)
    event_date_raw: RawText = None
    venue_name: RawText = None
    city: RawText = None
    state: RawText = None
    country: RawText = None
    status: EventStatus


class RawEspnFighter(_EspnRawBase):
    """Espelho de `raw.espn_fighters`."""

    fighter_id: RequiredText
    fighter_url: RequiredText
    full_name: RequiredText
    first_name: RawText = None
    last_name: RawText = None
    nickname: RawText = None
    gender: RawText = None
    is_active: bool | None = None
    height_inches: Decimal | None = Field(default=None, gt=0)
    height_raw: RawText = None
    weight_lbs: Decimal | None = Field(default=None, gt=0)
    weight_raw: RawText = None
    reach_inches: Decimal | None = Field(default=None, gt=0)
    reach_raw: RawText = None
    stance_raw: RawText = None
    dob_raw: RawText = None
    citizenship: RawText = None
    country_code: RawText = None
    association_name: RawText = None
    weight_class_raw: RawText = None
    record_raw: RawText = None


class RawEspnFight(_EspnRawBase):
    """Espelho de `raw.espn_fights`."""

    fight_id: RequiredText
    fight_url: RequiredText
    event_id: RequiredText
    bout_order: int | None = Field(default=None, ge=1)
    card_segment: RawText = None
    fighter_a_id: RequiredText
    fighter_b_id: RequiredText
    winner_id: RawText = None
    status_name_raw: RawText = None
    weight_class_raw: RawText = None
    scheduled_rounds: int | None = Field(default=None, ge=1)
    format_desc_raw: RawText = None
    is_title_bout: bool = False
    method_name_raw: RawText = None
    method_display_raw: RawText = None
    finish_round: int | None = Field(default=None, ge=1)
    finish_clock_raw: RawText = None
    referee_name: RawText = None
    status: EventStatus


class RawEspnFightStat(_EspnRawBase):
    """Espelho de `raw.espn_fight_stats`."""

    fight_id: RequiredText
    fighter_id: RequiredText
    knockdowns: int | None = Field(default=None, ge=0)
    total_str_landed: int | None = Field(default=None, ge=0)
    total_str_attempted: int | None = Field(default=None, ge=0)
    sig_str_landed: int | None = Field(default=None, ge=0)
    sig_str_attempted: int | None = Field(default=None, ge=0)
    dist_head_landed: int | None = Field(default=None, ge=0)
    dist_head_attempted: int | None = Field(default=None, ge=0)
    dist_body_landed: int | None = Field(default=None, ge=0)
    dist_body_attempted: int | None = Field(default=None, ge=0)
    dist_leg_landed: int | None = Field(default=None, ge=0)
    dist_leg_attempted: int | None = Field(default=None, ge=0)
    clinch_head_landed: int | None = Field(default=None, ge=0)
    clinch_head_attempted: int | None = Field(default=None, ge=0)
    clinch_body_landed: int | None = Field(default=None, ge=0)
    clinch_body_attempted: int | None = Field(default=None, ge=0)
    clinch_leg_landed: int | None = Field(default=None, ge=0)
    clinch_leg_attempted: int | None = Field(default=None, ge=0)
    ground_head_landed: int | None = Field(default=None, ge=0)
    ground_head_attempted: int | None = Field(default=None, ge=0)
    ground_body_landed: int | None = Field(default=None, ge=0)
    ground_body_attempted: int | None = Field(default=None, ge=0)
    ground_leg_landed: int | None = Field(default=None, ge=0)
    ground_leg_attempted: int | None = Field(default=None, ge=0)
    td_landed: int | None = Field(default=None, ge=0)
    td_attempted: int | None = Field(default=None, ge=0)
    td_slams: int | None = Field(default=None, ge=0)
    sub_attempts: int | None = Field(default=None, ge=0)
    reversals: int | None = Field(default=None, ge=0)
    advances: int | None = Field(default=None, ge=0)
    advance_half_guard: int | None = Field(default=None, ge=0)
    advance_side: int | None = Field(default=None, ge=0)
    advance_mount: int | None = Field(default=None, ge=0)
    advance_back: int | None = Field(default=None, ge=0)
    ctrl_time_sec: int | None = Field(default=None, ge=0)


class RawEspnJudgeScorecard(_EspnRawBase):
    """Espelho de `raw.espn_judge_scorecards`."""

    fight_id: RequiredText
    fighter_id: RequiredText
    official_id: RequiredText
    judge_name: RawText = None
    score_order: int | None = Field(default=None, ge=1)
    score_value: Decimal | None = Field(default=None, ge=0)
