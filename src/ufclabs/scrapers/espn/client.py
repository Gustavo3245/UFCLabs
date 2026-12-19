"""Cliente incremental para a ESPN MMA JSON API com cache em memória de atletas."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from ufclabs.exceptions import ScraperParseError, SourceUnavailableError
from ufclabs.models import (
    EventStatus,
    RawEspnEvent,
    RawEspnFight,
    RawEspnFighter,
    RawEspnFightStat,
    RawEspnJudgeScorecard,
)
from ufclabs.scrapers.espn.parsers import (
    extract_espn_id_from_ref,
    parse_espn_event,
    parse_espn_fight,
    parse_espn_fight_stats,
    parse_espn_fighter,
    parse_espn_judge_scorecards,
)
from ufclabs.utils.http import PoliteHttpClient
from ufclabs.utils.logging import get_logger

logger = get_logger(__name__)

ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/mma/ufc/scoreboard"
ESPN_CORE_BASE = "https://sports.core.api.espn.com/v2/sports/mma/leagues/ufc"
_SKIPPED_STATUS_NAMES: frozenset[str] = frozenset({"STATUS_CANCELED", "STATUS_POSTPONED"})


def _normalize_ref(url: str) -> str:
    """Converte refs `http://` retornados pela ESPN para `https://`."""
    if url.startswith("http://"):
        return "https://" + url.removeprefix("http://")
    return url


@dataclass(frozen=True)
class EspnEventBundle:
    """Conjunto validado de entidades coletadas para um evento da ESPN."""

    event: RawEspnEvent
    fighters: list[RawEspnFighter]
    fights: list[RawEspnFight]
    fight_stats: list[RawEspnFightStat]
    judge_scorecards: list[RawEspnJudgeScorecard]


class EspnClient:
    """Orquestra chamadas à ESPN MMA JSON API retornando modelos Pydantic validados."""

    def __init__(
        self,
        http_client: PoliteHttpClient,
        *,
        known_fighter_ids: set[str] | frozenset[str] | None = None,
    ) -> None:
        self._http = http_client
        self._fighter_cache: dict[str, RawEspnFighter] = {}
        self._known_fighter_ids: frozenset[str] = frozenset(known_fighter_ids or ())

    def _get_json_optional(self, ref_url: str | None) -> dict[str, Any] | None:
        if not ref_url:
            return None
        url = _normalize_ref(ref_url)
        try:
            payload = self._http.get_json(url)
        except SourceUnavailableError as exc:
            if exc.status_code in {400, 404}:
                logger.debug("espn_optional_ref_missing", url=url, status_code=exc.status_code)
                return None
            raise
        return payload if isinstance(payload, dict) else None

    def fetch_season_event_ids(self, season_year: int) -> list[str]:
        """Retorna todos os `event_id` listados pela ESPN para uma temporada (ano)."""
        event_ids: list[str] = []
        page = 1
        while True:
            url = f"{ESPN_CORE_BASE}/seasons/{season_year}/types/2/events?limit=100&page={page}"
            payload = self._http.get_json(url)
            if not isinstance(payload, dict):
                raise ScraperParseError(url=url, selector="root", message="Resposta JSON inválida.")

            for item in payload.get("items", []):
                ref = item.get("$ref")
                if ref:
                    event_ids.append(extract_espn_id_from_ref(str(ref)))

            page_count = int(payload.get("pageCount") or 1)
            if page >= page_count:
                break
            page += 1

        return event_ids

    def fetch_upcoming_event_ids(self, *, reference_now: datetime | None = None) -> list[str]:
        """Descobre eventos futuros via scoreboard e calendário da liga na ESPN."""
        now = reference_now or datetime.now(tz=UTC)
        payload = self._http.get_json(ESPN_SCOREBOARD_URL)
        if not isinstance(payload, dict):
            raise ScraperParseError(
                url=ESPN_SCOREBOARD_URL,
                selector="root",
                message="Scoreboard ESPN não retornou objeto JSON.",
            )

        ordered_ids: list[str] = []
        seen: set[str] = set()

        def _add(event_id: str) -> None:
            if event_id and event_id not in seen:
                seen.add(event_id)
                ordered_ids.append(event_id)

        for event in payload.get("events", []):
            status_state = ((event.get("status") or {}).get("type") or {}).get("state")
            if status_state == "pre" and event.get("id"):
                _add(str(event["id"]))

        for league in payload.get("leagues", []):
            for cal in league.get("calendar", []):
                event_ref = (cal.get("event") or {}).get("$ref")
                start_raw = cal.get("startDate")
                if not event_ref or not isinstance(start_raw, str):
                    continue
                try:
                    start_dt = datetime.fromisoformat(start_raw.replace("Z", "+00:00"))
                except ValueError:
                    continue
                if start_dt >= now:
                    _add(extract_espn_id_from_ref(str(event_ref)))

        return ordered_ids

    def fetch_fighter(self, athlete_ref: str) -> RawEspnFighter:
        """Busca e valida um atleta da ESPN usando cache em memória por `fighter_id`."""
        url = _normalize_ref(athlete_ref)
        fighter_id = extract_espn_id_from_ref(url)
        if fighter_id in self._fighter_cache:
            return self._fighter_cache[fighter_id]

        athlete_payload = self._http.get_json(url)
        if not isinstance(athlete_payload, dict):
            raise ScraperParseError(url=url, selector="root", message="Atleta ESPN inválido.")

        records_ref = (athlete_payload.get("records") or {}).get("$ref")
        records_payload = self._get_json_optional(str(records_ref) if records_ref else None)
        fighter = parse_espn_fighter(athlete_payload, records_payload=records_payload)
        self._fighter_cache[fighter.fighter_id] = fighter
        return fighter

    def fetch_event_bundle(
        self,
        event_id: str,
        *,
        expected_status: EventStatus | None = None,
        include_fighters: bool = True,
    ) -> EspnEventBundle | None:
        """Coleta evento, lutas, lutadores, stats e papeletas de juízes de um evento."""
        event_url = f"{ESPN_CORE_BASE}/events/{event_id}"
        event_payload = self._http.get_json(event_url)
        if not isinstance(event_payload, dict):
            raise ScraperParseError(url=event_url, selector="root", message="Evento ESPN inválido.")

        competitions: list[dict[str, Any]] = list(event_payload.get("competitions") or [])
        if not competitions:
            logger.warning("espn_event_without_competitions", event_id=event_id)
            return None

        # Pré-verifica status da primeira competição ativa para filtrar cedo por `expected_status`
        probe_status_ref = (competitions[-1].get("status") or {}).get("$ref")
        probe_status = self._get_json_optional(str(probe_status_ref) if probe_status_ref else None)
        probe_type = (probe_status or {}).get("type") or {}
        inferred_event_status: EventStatus = (
            "completed"
            if bool(probe_type.get("completed")) or probe_type.get("state") == "post"
            else "upcoming"
        )
        if expected_status is not None and inferred_event_status != expected_status:
            logger.debug(
                "espn_event_status_skipped",
                event_id=event_id,
                inferred=inferred_event_status,
                expected=expected_status,
            )
            return None

        venue_payload: dict[str, Any] | None = None
        venues = event_payload.get("venues") or []
        if venues and isinstance(venues[0], dict):
            venue_ref = venues[0].get("$ref")
            venue_payload = self._get_json_optional(str(venue_ref)) if venue_ref else venues[0]

        fights: list[RawEspnFight] = []
        fight_stats: list[RawEspnFightStat] = []
        judge_scorecards: list[RawEspnJudgeScorecard] = []
        event_fighters: dict[str, RawEspnFighter] = {}

        for comp in competitions:
            status_ref = (comp.get("status") or {}).get("$ref")
            status_payload = (
                probe_status
                if comp is competitions[-1] and probe_status is not None
                else self._get_json_optional(str(status_ref) if status_ref else None)
            )
            if not status_payload:
                continue

            status_name = str(((status_payload.get("type") or {}).get("name")) or "")
            if status_name in _SKIPPED_STATUS_NAMES:
                logger.info(
                    "espn_fight_skipped_status",
                    event_id=event_id,
                    fight_id=comp.get("id"),
                    status_name=status_name,
                )
                continue

            is_comp_completed = (
                bool((status_payload.get("type") or {}).get("completed"))
                or (status_payload.get("type") or {}).get("state") == "post"
            )

            officials_payload: dict[str, Any] | None = None
            if is_comp_completed:
                officials_ref = (comp.get("officials") or {}).get("$ref")
                officials_payload = self._get_json_optional(
                    str(officials_ref) if officials_ref else None
                )

            try:
                fight = parse_espn_fight(
                    comp,
                    event_id=event_id,
                    status_payload=status_payload,
                    officials_payload=officials_payload,
                )
            except ScraperParseError as exc:
                logger.warning("espn_fight_parse_skipped", event_id=event_id, error=str(exc))
                continue

            fights.append(fight)

            for competitor in comp.get("competitors", [])[:2]:
                comp_fighter_id = str(competitor.get("id") or "")
                athlete_ref = (competitor.get("athlete") or {}).get("$ref")
                if include_fighters and athlete_ref:
                    if comp_fighter_id and comp_fighter_id in self._known_fighter_ids:
                        logger.debug("espn_fighter_skipped_known", fighter_id=comp_fighter_id)
                    else:
                        fighter = self.fetch_fighter(str(athlete_ref))
                        event_fighters[fighter.fighter_id] = fighter

                if is_comp_completed and comp_fighter_id:
                    stats_ref = (competitor.get("statistics") or {}).get("$ref")
                    stats_payload = self._get_json_optional(str(stats_ref) if stats_ref else None)
                    if stats_payload:
                        fight_stats.append(
                            parse_espn_fight_stats(
                                stats_payload,
                                fight_id=fight.fight_id,
                                fighter_id=comp_fighter_id,
                            )
                        )

                    linescores_ref = (competitor.get("linescores") or {}).get("$ref")
                    linescores_payload = self._get_json_optional(
                        str(linescores_ref) if linescores_ref else None
                    )
                    if linescores_payload:
                        judge_scorecards.extend(
                            parse_espn_judge_scorecards(
                                linescores_payload,
                                fight_id=fight.fight_id,
                                fighter_id=comp_fighter_id,
                                officials_payload=officials_payload,
                            )
                        )

        final_status: EventStatus = (
            "completed"
            if fights and all(fight.status == "completed" for fight in fights)
            else inferred_event_status
        )
        event = parse_espn_event(event_payload, status=final_status, venue=venue_payload)

        logger.info(
            "espn_event_bundle_collected",
            event_id=event.event_id,
            status=event.status,
            fights=len(fights),
            fighters=len(event_fighters),
            stats=len(fight_stats),
            scorecards=len(judge_scorecards),
        )
        return EspnEventBundle(
            event=event,
            fighters=list(event_fighters.values()),
            fights=fights,
            fight_stats=fight_stats,
            judge_scorecards=judge_scorecards,
        )
