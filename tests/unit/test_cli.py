"""Testes unitários para a CLI do UfcLabs."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from ufclabs import __version__, cli
from ufclabs.exceptions import DatabaseError

runner = CliRunner()


def test_version_command() -> None:
    result = runner.invoke(cli.app, ["version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == f"ufclabs {__version__}"


def test_db_check_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "check_connection", lambda: True)

    result = runner.invoke(cli.app, ["db", "check"])

    assert result.exit_code == 0
    assert "validada com sucesso" in result.stdout


def test_db_check_handles_database_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail() -> bool:
        raise DatabaseError("postgres offline")

    monkeypatch.setattr(cli, "check_connection", _fail)

    result = runner.invoke(cli.app, ["db", "check"])

    assert result.exit_code == 1
    assert "postgres offline" in result.stderr


def test_db_init_applies_migrations(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_conn = MagicMock()

    @contextmanager
    def _fake_get_connection(*args: Any, **kwargs: Any) -> Any:
        yield fake_conn

    monkeypatch.setattr(cli, "get_connection", _fake_get_connection)
    monkeypatch.setattr(
        cli,
        "apply_sql_migrations",
        lambda conn, path: ["001_initial_schema.sql"],
    )

    result = runner.invoke(cli.app, ["db", "init", "--sql-dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "001_initial_schema.sql" in result.stdout


def test_ingest_espn_upcoming_dry_run(monkeypatch: pytest.MonkeyPatch) -> None:
    from ufclabs.models import RawEspnEvent, RawEspnFight, RawEspnFighter
    from ufclabs.scrapers.espn import EspnEventBundle

    fake_bundle = EspnEventBundle(
        event=RawEspnEvent(
            event_id="600062700",
            event_url="https://example.test/events/600062700",
            name="UFC Fight Night",
            status="upcoming",
        ),
        fighters=[
            RawEspnFighter(
                fighter_id="1",
                fighter_url="https://example.test/athletes/1",
                full_name="Fighter A",
            )
        ],
        fights=[
            RawEspnFight(
                fight_id="100",
                fight_url="https://example.test/fights/100",
                event_id="600062700",
                fighter_a_id="1",
                fighter_b_id="2",
                status="upcoming",
            )
        ],
        fight_stats=[],
        judge_scorecards=[],
    )

    class _FakeClient:
        def __init__(self, _http: Any, **_kwargs: Any) -> None:
            pass

        def fetch_upcoming_event_ids(self) -> list[str]:
            return ["600062700"]

        def fetch_event_bundle(self, event_id: str, **_kwargs: Any) -> EspnEventBundle:
            assert event_id == "600062700"
            return fake_bundle

    monkeypatch.setattr(cli, "EspnClient", _FakeClient)

    result = runner.invoke(cli.app, ["ingest", "espn", "--mode", "upcoming", "--dry-run"])

    assert result.exit_code == 0
    assert "[DRY-RUN]" in result.stdout
    assert "1 evento(s), 1 luta(s), 1 lutador(es)" in result.stdout


def test_ingest_espn_passes_existing_fighter_ids_when_flag_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_known: dict[str, set[str]] = {}
    fake_conn = MagicMock()

    @contextmanager
    def _fake_get_connection(*args: Any, **kwargs: Any) -> Any:
        yield fake_conn

    class _FakeClient:
        def __init__(self, _http: Any, *, known_fighter_ids: set[str] | None = None) -> None:
            captured_known["ids"] = set(known_fighter_ids or ())

        def fetch_season_event_ids(self, _year: int) -> list[str]:
            return []

    monkeypatch.setattr(cli, "get_connection", _fake_get_connection)
    monkeypatch.setattr(cli, "get_existing_completed_event_ids", lambda _c: set())
    monkeypatch.setattr(cli, "get_existing_fighter_ids", lambda _c: {"4423876", "5138111"})
    monkeypatch.setattr(cli, "EspnClient", _FakeClient)

    result = runner.invoke(
        cli.app,
        ["ingest", "espn", "--mode", "completed", "--season", "2025", "--skip-existing-fighters"],
    )

    assert result.exit_code == 0
    assert captured_known["ids"] == {"4423876", "5138111"}
