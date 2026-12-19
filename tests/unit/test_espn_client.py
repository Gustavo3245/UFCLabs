"""Testes unitários offline para `EspnClient` com `respx` e fixtures reais."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import respx

from ufclabs.config import Settings
from ufclabs.scrapers.espn.client import ESPN_CORE_BASE, ESPN_SCOREBOARD_URL, EspnClient
from ufclabs.utils.http import PoliteHttpClient

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "espn"


def _load(name: str) -> dict[str, Any]:
    return dict(json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8")))


def _make_http() -> PoliteHttpClient:
    settings = Settings(_env_file=None, scrape_delay_sec=0.0, scrape_max_retries=0)  # type: ignore[call-arg]
    return PoliteHttpClient(settings, sleep_fn=lambda _: None)


@respx.mock
def test_fetch_season_event_ids_paginates() -> None:
    respx.get(f"{ESPN_CORE_BASE}/seasons/2025/types/2/events?limit=100&page=1").mock(
        return_value=httpx.Response(
            200,
            json={
                "pageCount": 2,
                "items": [{"$ref": f"{ESPN_CORE_BASE}/events/600051441?lang=en"}],
            },
        )
    )
    respx.get(f"{ESPN_CORE_BASE}/seasons/2025/types/2/events?limit=100&page=2").mock(
        return_value=httpx.Response(
            200,
            json={
                "pageCount": 2,
                "items": [{"$ref": f"{ESPN_CORE_BASE}/events/600051442?lang=en"}],
            },
        )
    )

    with _make_http() as http:
        client = EspnClient(http)
        ids = client.fetch_season_event_ids(2025)

    assert ids == ["600051441", "600051442"]


@respx.mock
def test_fetch_upcoming_event_ids_combines_scoreboard_and_calendar() -> None:
    respx.get(ESPN_SCOREBOARD_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "events": [{"id": "600062700", "status": {"type": {"state": "pre"}}}],
                "leagues": [
                    {
                        "calendar": [
                            {
                                "startDate": "2026-12-01T20:00Z",
                                "event": {"$ref": f"{ESPN_CORE_BASE}/events/600060000"},
                            },
                            {
                                "startDate": "2026-12-05T15:00Z",
                                "event": {"$ref": f"{ESPN_CORE_BASE}/events/600062700"},
                            },
                            {
                                "startDate": "2026-12-12T20:00Z",
                                "event": {"$ref": f"{ESPN_CORE_BASE}/events/600062701"},
                            },
                        ]
                    }
                ],
            },
        )
    )

    with _make_http() as http:
        client = EspnClient(http)
        ids = client.fetch_upcoming_event_ids(
            reference_now=datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
        )

    assert ids == ["600062700", "600062701"]


@respx.mock
def test_fetch_event_bundle_completed_collects_all_entities_and_caches_fighters() -> None:
    event_full = _load("event_completed.json")
    # Mantém apenas 1 competição para testar o fluxo completo rapidamente
    single_comp = event_full["competitions"][0]
    event_small = {**event_full, "competitions": [single_comp]}

    venue = _load("venue.json")
    status = _load("competition_status_decision.json")
    officials = _load("competition_officials.json")
    stats = _load("competitor_statistics.json")
    linescores = _load("competitor_linescores.json")
    athlete = _load("athlete.json")
    records = _load("athlete_records.json")

    respx.get(f"{ESPN_CORE_BASE}/events/600051441").mock(
        return_value=httpx.Response(200, json=event_small)
    )
    respx.get(url__regex=r".*/venues/.*").mock(return_value=httpx.Response(200, json=venue))
    respx.get(url__regex=r".*/status.*").mock(return_value=httpx.Response(200, json=status))
    respx.get(url__regex=r".*/officials.*").mock(return_value=httpx.Response(200, json=officials))
    respx.get(url__regex=r".*/statistics.*").mock(return_value=httpx.Response(200, json=stats))
    respx.get(url__regex=r".*/linescores.*").mock(return_value=httpx.Response(200, json=linescores))
    athlete_route = respx.get(url__regex=r".*/athletes/\d+\?.*").mock(
        return_value=httpx.Response(200, json=athlete)
    )
    respx.get(url__regex=r".*/records.*").mock(return_value=httpx.Response(200, json=records))

    with _make_http() as http:
        client = EspnClient(http)
        bundle = client.fetch_event_bundle("600051441", expected_status="completed")
        # Chama novamente para validar cache de atleta
        _ = client.fetch_fighter("http://sports.core.api.espn.com/v2/sports/mma/athletes/4423876")

    assert bundle is not None
    assert bundle.event.event_id == "600051441"
    assert bundle.event.city == "Las Vegas"
    assert len(bundle.fights) == 1
    assert len(bundle.fight_stats) == 2
    assert len(bundle.judge_scorecards) == 6
    # Como ambos os competidores usam IDs diferentes, 2 chamadas iniciais; a 3a usa cache
    assert athlete_route.call_count == 2


@respx.mock
def test_fetch_event_bundle_filters_by_expected_status() -> None:
    event_up = _load("event_upcoming.json")
    event_small = {**event_up, "competitions": [event_up["competitions"][0]]}

    respx.get(f"{ESPN_CORE_BASE}/events/600062700").mock(
        return_value=httpx.Response(200, json=event_small)
    )
    respx.get(url__regex=r".*/status.*").mock(
        return_value=httpx.Response(
            200,
            json={"type": {"name": "STATUS_SCHEDULED", "state": "pre", "completed": False}},
        )
    )

    with _make_http() as http:
        client = EspnClient(http)
        result = client.fetch_event_bundle("600062700", expected_status="completed")

    assert result is None


@respx.mock
def test_fetch_event_bundle_skips_known_fighters_from_database() -> None:
    event_full = _load("event_completed.json")
    single_comp = event_full["competitions"][0]
    event_small = {**event_full, "competitions": [single_comp]}
    known_id = str(single_comp["competitors"][0]["id"])

    venue = _load("venue.json")
    status = _load("competition_status_decision.json")
    officials = _load("competition_officials.json")
    stats = _load("competitor_statistics.json")
    linescores = _load("competitor_linescores.json")
    athlete = _load("athlete.json")
    records = _load("athlete_records.json")

    respx.get(f"{ESPN_CORE_BASE}/events/600051441").mock(
        return_value=httpx.Response(200, json=event_small)
    )
    respx.get(url__regex=r".*/venues/.*").mock(return_value=httpx.Response(200, json=venue))
    respx.get(url__regex=r".*/status.*").mock(return_value=httpx.Response(200, json=status))
    respx.get(url__regex=r".*/officials.*").mock(return_value=httpx.Response(200, json=officials))
    respx.get(url__regex=r".*/statistics.*").mock(return_value=httpx.Response(200, json=stats))
    respx.get(url__regex=r".*/linescores.*").mock(return_value=httpx.Response(200, json=linescores))
    athlete_route = respx.get(url__regex=r".*/athletes/\d+\?.*").mock(
        return_value=httpx.Response(200, json=athlete)
    )
    respx.get(url__regex=r".*/records.*").mock(return_value=httpx.Response(200, json=records))

    with _make_http() as http:
        client = EspnClient(http, known_fighter_ids={known_id})
        bundle = client.fetch_event_bundle("600051441", expected_status="completed")

    assert bundle is not None
    # Apenas 1 dos 2 lutadores deve ser buscado via HTTP (o outro já estava no banco)
    assert athlete_route.call_count == 1
    assert len(bundle.fighters) == 1
