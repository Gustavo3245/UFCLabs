"""Parsers puros para transformar payloads JSON da ESPN MMA API em modelos Pydantic v2."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlparse

from ufclabs.exceptions import ScraperParseError
from ufclabs.models import (
    EventStatus,
    RawEspnEvent,
    RawEspnFight,
    RawEspnFighter,
    RawEspnFightStat,
    RawEspnJudgeScorecard,
)

ESPN_STAT_FIELD_MAP: dict[str, str] = {
    "knockDowns": "knockdowns",
    "totalStrikesLanded": "total_str_landed",
    "totalStrikesAttempted": "total_str_attempted",
    "sigStrikesLanded": "sig_str_landed",
    "sigStrikesAttempted": "sig_str_attempted",
    "sigDistanceHeadStrikesLanded": "dist_head_landed",
    "sigDistanceHeadStrikesAttempted": "dist_head_attempted",
    "sigDistanceBodyStrikesLanded": "dist_body_landed",
    "sigDistanceBodyStrikesAttempted": "dist_body_attempted",
    "sigDistanceLegStrikesLanded": "dist_leg_landed",
    "sigDistanceLegStrikesAttempted": "dist_leg_attempted",
    "sigClinchHeadStrikesLanded": "clinch_head_landed",
    "sigClinchHeadStrikesAttempted": "clinch_head_attempted",
    "sigClinchBodyStrikesLanded": "clinch_body_landed",
    "sigClinchBodyStrikesAttempted": "clinch_body_attempted",
    "sigClinchLegStrikesLanded": "clinch_leg_landed",
    "sigClinchLegStrikesAttempted": "clinch_leg_attempted",
    "sigGroundHeadStrikesLanded": "ground_head_landed",
    "sigGroundHeadStrikesAttempted": "ground_head_attempted",
    "sigGroundBodyStrikesLanded": "ground_body_landed",
    "sigGroundBodyStrikesAttempted": "ground_body_attempted",
    "sigGroundLegStrikesLanded": "ground_leg_landed",
    "sigGroundLegStrikesAttempted": "ground_leg_attempted",
    "takedownsLanded": "td_landed",
    "takedownsAttempted": "td_attempted",
    "takedownsSlams": "td_slams",
    "submissions": "sub_attempts",
    "reversals": "reversals",
    "advances": "advances",
    "advanceToHalfGuard": "advance_half_guard",
    "advanceToSide": "advance_side",
    "advanceToMount": "advance_mount",
    "advanceToBack": "advance_back",
    "timeInControl": "ctrl_time_sec",
}


def extract_espn_id_from_ref(ref_url: str) -> str:
    """Extrai o ID final de uma URL `$ref` da ESPN (ignorando query string)."""
    path = urlparse(ref_url).path.rstrip("/")
    segment = path.rsplit("/", maxsplit=1)[-1] if path else ""
    if not segment:
        raise ScraperParseError(url=ref_url, selector="url.path[-1]")
    return segment


def _to_positive_decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    try:
        dec = Decimal(str(value))
    except InvalidOperation:
        return None
    return dec if dec > 0 else None


def _to_non_negative_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        parsed = round(float(str(value)))
    except ValueError:
        return None
    return parsed if parsed >= 0 else None


def _build_officials_index(officials_payload: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not officials_payload:
        return {}
    index: dict[str, dict[str, Any]] = {}
    for item in officials_payload.get("items", []):
        official_id = str(item.get("id") or "")
        if not official_id and item.get("$ref"):
            official_id = extract_espn_id_from_ref(str(item["$ref"]))
        if official_id:
            index[official_id] = item
    return index


def _official_full_name(item: dict[str, Any]) -> str | None:
    parts = [str(item.get("firstName") or "").strip(), str(item.get("lastName") or "").strip()]
    joined = " ".join(p for p in parts if p)
    if joined:
        return joined
    full_name = str(item.get("fullName") or item.get("displayName") or "").strip()
    return full_name or None


def parse_espn_event(
    payload: dict[str, Any],
    *,
    status: EventStatus,
    venue: dict[str, Any] | None = None,
    season_year: int | None = None,
) -> RawEspnEvent:
    """Converte o JSON de evento da ESPN em `RawEspnEvent`."""
    event_url = str(payload.get("$ref") or "")
    event_id = str(payload.get("id") or "")
    if not event_id and event_url:
        event_id = extract_espn_id_from_ref(event_url)
    name = str(payload.get("name") or "")
    if not event_id or not name:
        raise ScraperParseError(
            url=event_url or "<espn-event>",
            selector="id/name",
            message="Payload de evento ESPN sem `id` ou `name`.",
        )

    date_raw = payload.get("date")
    inferred_season = season_year
    if inferred_season is None and isinstance(date_raw, str) and len(date_raw) >= 4:
        try:
            inferred_season = int(date_raw[:4])
        except ValueError:
            inferred_season = None

    address = (venue or {}).get("address") or {}
    return RawEspnEvent(
        event_id=event_id,
        event_url=event_url
        or f"https://sports.core.api.espn.com/v2/sports/mma/leagues/ufc/events/{event_id}",
        name=name,
        short_name=payload.get("shortName"),
        season_year=inferred_season,
        event_date_raw=date_raw,
        venue_name=(venue or {}).get("fullName"),
        city=address.get("city"),
        state=address.get("state"),
        country=address.get("country"),
        status=status,
    )


def parse_espn_fighter(
    payload: dict[str, Any],
    *,
    records_payload: dict[str, Any] | None = None,
) -> RawEspnFighter:
    """Converte o JSON de atleta da ESPN (+ records opcional) em `RawEspnFighter`."""
    fighter_url = str(payload.get("$ref") or "")
    fighter_id = str(payload.get("id") or "")
    if not fighter_id and fighter_url:
        fighter_id = extract_espn_id_from_ref(fighter_url)
    full_name = str(payload.get("fullName") or payload.get("displayName") or "")
    if not fighter_id or not full_name:
        raise ScraperParseError(
            url=fighter_url or "<espn-athlete>",
            selector="id/fullName",
            message="Payload de atleta ESPN sem `id` ou `fullName`.",
        )

    stance = payload.get("stance") or {}
    citizenship_country = payload.get("citizenshipCountry") or {}
    association = payload.get("association") or {}
    weight_class = payload.get("weightClass") or {}

    record_raw: str | None = None
    if records_payload:
        for item in records_payload.get("items", []):
            if item.get("name") == "overall" or item.get("type") == "total":
                summary = item.get("summary")
                if summary:
                    record_raw = str(summary)
                    break

    return RawEspnFighter(
        fighter_id=fighter_id,
        fighter_url=fighter_url
        or f"https://sports.core.api.espn.com/v2/sports/mma/athletes/{fighter_id}",
        full_name=full_name,
        first_name=payload.get("firstName"),
        last_name=payload.get("lastName"),
        nickname=payload.get("nickname"),
        gender=payload.get("gender"),
        is_active=payload.get("active"),
        height_inches=_to_positive_decimal(payload.get("height")),
        height_raw=payload.get("displayHeight"),
        weight_lbs=_to_positive_decimal(payload.get("weight")),
        weight_raw=payload.get("displayWeight"),
        reach_inches=_to_positive_decimal(payload.get("reach")),
        reach_raw=payload.get("displayReach"),
        stance_raw=stance.get("text") if isinstance(stance, dict) else None,
        dob_raw=payload.get("dateOfBirth"),
        citizenship=payload.get("citizenship"),
        country_code=(
            citizenship_country.get("abbreviation")
            if isinstance(citizenship_country, dict)
            else None
        ),
        association_name=association.get("name") if isinstance(association, dict) else None,
        weight_class_raw=weight_class.get("text") if isinstance(weight_class, dict) else None,
        record_raw=record_raw,
    )


def parse_espn_fight(
    competition: dict[str, Any],
    *,
    event_id: str,
    status_payload: dict[str, Any],
    officials_payload: dict[str, Any] | None = None,
) -> RawEspnFight:
    """Converte uma `competition` da ESPN (+ status e officials) em `RawEspnFight`."""
    fight_url = str(competition.get("$ref") or "")
    fight_id = str(competition.get("id") or "")
    if not fight_id and fight_url:
        fight_id = extract_espn_id_from_ref(fight_url)

    competitors = sorted(
        competition.get("competitors", []),
        key=lambda item: int(item.get("order", 99)),
    )
    if not fight_id or len(competitors) < 2:
        raise ScraperParseError(
            url=fight_url or f"<espn-fight:{event_id}>",
            selector="id/competitors",
            message=f"Luta ESPN inválida em event_id={event_id} (menos de 2 competidores).",
        )

    fighter_a_id = str(competitors[0].get("id") or "")
    fighter_b_id = str(competitors[1].get("id") or "")
    if not fighter_a_id or not fighter_b_id:
        raise ScraperParseError(
            url=fight_url or f"<espn-fight:{fight_id}>",
            selector="competitors[].id",
            message=f"Competidor sem ID na luta {fight_id}.",
        )

    winner_id: str | None = None
    for comp in competitors[:2]:
        if comp.get("winner") is True:
            winner_id = str(comp["id"])
            break

    status_type = status_payload.get("type") or {}
    status_name_raw = status_type.get("name")
    is_completed = bool(status_type.get("completed")) or status_type.get("state") == "post"
    normalized_status: EventStatus = "completed" if is_completed else "upcoming"

    result = status_payload.get("result") or {}
    period_raw = status_payload.get("period")
    finish_round = (
        int(period_raw)
        if is_completed and isinstance(period_raw, int) and period_raw >= 1
        else None
    )
    finish_clock_raw = status_payload.get("displayClock") if is_completed else None

    comp_format = competition.get("format") or {}
    regulation = comp_format.get("regulation") or {}
    periods_val = regulation.get("periods")
    scheduled_rounds = (
        int(periods_val) if isinstance(periods_val, int) and periods_val >= 1 else None
    )

    comp_type = competition.get("type") or {}
    weight_class_raw = comp_type.get("text") if isinstance(comp_type, dict) else None
    format_desc_raw = competition.get("description")
    card_segment = (competition.get("cardSegment") or {}).get("name")

    title_haystack = " ".join(
        str(part)
        for part in (
            format_desc_raw,
            weight_class_raw,
            *[
                note.get("headline", "")
                for note in competition.get("notes", [])
                if isinstance(note, dict)
            ],
        )
        if part
    ).lower()
    is_title_bout = "title" in title_haystack or "championship" in title_haystack

    referee_name: str | None = None
    for official in _build_officials_index(officials_payload).values():
        pos_name = str((official.get("position") or {}).get("name") or "").lower()
        if pos_name == "referee":
            referee_name = _official_full_name(official)
            break

    match_number = competition.get("matchNumber")
    bout_order = int(match_number) if isinstance(match_number, int) and match_number >= 1 else None

    return RawEspnFight(
        fight_id=fight_id,
        fight_url=fight_url
        or f"https://sports.core.api.espn.com/v2/sports/mma/leagues/ufc/events/{event_id}/competitions/{fight_id}",
        event_id=event_id,
        bout_order=bout_order,
        card_segment=card_segment,
        fighter_a_id=fighter_a_id,
        fighter_b_id=fighter_b_id,
        winner_id=winner_id if is_completed else None,
        status_name_raw=status_name_raw,
        weight_class_raw=weight_class_raw,
        scheduled_rounds=scheduled_rounds,
        format_desc_raw=format_desc_raw,
        is_title_bout=is_title_bout,
        method_name_raw=result.get("name") if is_completed else None,
        method_display_raw=result.get("displayName") if is_completed else None,
        finish_round=finish_round,
        finish_clock_raw=finish_clock_raw,
        referee_name=referee_name,
        status=normalized_status,
    )


def parse_espn_fight_stats(
    stats_payload: dict[str, Any],
    *,
    fight_id: str,
    fighter_id: str,
) -> RawEspnFightStat:
    """Extrai as métricas técnicas de striking/grappling do JSON de `statistics`."""
    categories = (stats_payload.get("splits") or {}).get("categories") or []
    mapped: dict[str, int | None] = {}

    for category in categories:
        for stat in category.get("stats", []):
            stat_name = stat.get("name")
            target_field = ESPN_STAT_FIELD_MAP.get(str(stat_name))
            if target_field is not None:
                mapped[target_field] = _to_non_negative_int(stat.get("value"))

    return RawEspnFightStat(
        fight_id=fight_id,
        fighter_id=fighter_id,
        **mapped,
    )


def parse_espn_judge_scorecards(
    linescores_payload: dict[str, Any],
    *,
    fight_id: str,
    fighter_id: str,
    officials_payload: dict[str, Any] | None = None,
) -> list[RawEspnJudgeScorecard]:
    """Extrai as pontuações finais dos juízes para um lutador em uma luta."""
    officials = _build_officials_index(officials_payload)
    cards: list[RawEspnJudgeScorecard] = []

    for item in linescores_payload.get("items", []):
        for entry in item.get("linescores", []):
            official_ref = (entry.get("official") or {}).get("$ref")
            if not official_ref:
                continue
            official_id = extract_espn_id_from_ref(str(official_ref))
            judge_name = (
                _official_full_name(officials[official_id]) if official_id in officials else None
            )
            order_val = entry.get("order")
            score_order = int(order_val) if isinstance(order_val, int) and order_val >= 1 else None
            val_raw = entry.get("value")
            score_value: Decimal | None = None
            if val_raw is not None:
                try:
                    score_value = Decimal(str(val_raw))
                except InvalidOperation:
                    score_value = None

            cards.append(
                RawEspnJudgeScorecard(
                    fight_id=fight_id,
                    fighter_id=fighter_id,
                    official_id=official_id,
                    judge_name=judge_name,
                    score_order=score_order,
                    score_value=score_value,
                )
            )

    return cards
