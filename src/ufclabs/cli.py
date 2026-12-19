"""Interface de linha de comando (CLI) do pipeline UfcLabs."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

import typer

from ufclabs import __version__
from ufclabs.config import get_settings
from ufclabs.db import (
    apply_sql_migrations,
    check_connection,
    get_connection,
    get_existing_completed_event_ids,
    get_existing_fighter_ids,
    persist_espn_event_bundle,
)
from ufclabs.exceptions import DatabaseError, UfcLabsError
from ufclabs.scrapers.espn import EspnClient
from ufclabs.utils.http import PoliteHttpClient
from ufclabs.utils.logging import configure_logging

app = typer.Typer(
    name="ufclabs",
    help="CLI do pipeline de dados e análises do UfcLabs.",
    no_args_is_help=True,
)
db_app = typer.Typer(help="Operações de verificação e inicialização do PostgreSQL.")
ingest_app = typer.Typer(help="Rotinas de ingestão incremental para a camada raw.")
app.add_typer(db_app, name="db")
app.add_typer(ingest_app, name="ingest")


@app.callback()
def main_callback() -> None:
    """Inicializa o logging estruturado com base nas configurações da aplicação."""
    settings = get_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)


@app.command("version")
def version_command() -> None:
    """Exibe a versão atual do pacote UfcLabs."""
    typer.echo(f"ufclabs {__version__}")


@db_app.command("check")
def db_check() -> None:
    """Verifica a conectividade com o banco PostgreSQL configurado."""
    try:
        is_ok = check_connection()
    except DatabaseError as exc:
        typer.secho(f"Erro de conexão com o banco: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if not is_ok:
        typer.secho("Falha na verificação do PostgreSQL.", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    typer.secho("Conexão com PostgreSQL validada com sucesso.", fg=typer.colors.GREEN)


@db_app.command("init")
def db_init(
    sql_dir: Annotated[
        Path | None,
        typer.Option(
            "--sql-dir",
            help="Diretório contendo os arquivos .sql de bootstrap (padrão: ./sql).",
        ),
    ] = None,
) -> None:
    """Aplica de forma idempotente as migrations SQL iniciais no PostgreSQL."""
    settings = get_settings()
    target_dir = sql_dir or settings.sql_dir

    try:
        with get_connection(settings) as conn:
            applied = apply_sql_migrations(conn, target_dir)
    except DatabaseError as exc:
        typer.secho(f"Erro ao inicializar o banco: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.secho(
        f"Bootstrap concluído ({len(applied)} arquivo(s)): {', '.join(applied)}",
        fg=typer.colors.GREEN,
    )


@ingest_app.command("espn")
def ingest_espn(
    mode: Annotated[
        Literal["upcoming", "completed"],
        typer.Option("--mode", help="Modo de ingestão: `upcoming` ou `completed`."),
    ] = "upcoming",
    season: Annotated[
        list[int] | None,
        typer.Option(
            "--season",
            help="Ano(s) da temporada para `--mode completed` (pode repetir a flag).",
        ),
    ] = None,
    limit: Annotated[
        int | None,
        typer.Option("--limit", min=1, help="Limita a quantidade máxima de eventos coletados."),
    ] = None,
    full_refresh: Annotated[
        bool,
        typer.Option("--full-refresh", help="Reingere eventos `completed` já salvos no banco."),
    ] = False,
    skip_existing_fighters: Annotated[
        bool,
        typer.Option(
            "--skip-existing-fighters",
            help="Não reconsulta atletas já salvos em raw.espn_fighters (acelera backfills).",
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Coleta e valida sem gravar no PostgreSQL."),
    ] = False,
) -> None:
    """Ingere eventos, lutas, lutadores, stats e papeletas da ESPN MMA API na camada `raw`."""
    settings = get_settings()
    existing_completed: set[str] = set()
    known_fighter_ids: set[str] = set()
    need_completed_lookup = mode == "completed" and not full_refresh and not dry_run
    need_fighter_lookup = skip_existing_fighters and not dry_run

    if need_completed_lookup or need_fighter_lookup:
        try:
            with get_connection(settings) as conn:
                if need_completed_lookup:
                    existing_completed = get_existing_completed_event_ids(conn)
                if need_fighter_lookup:
                    known_fighter_ids = get_existing_fighter_ids(conn)
        except DatabaseError as exc:
            typer.secho(
                f"Erro ao consultar registros existentes: {exc}", fg=typer.colors.RED, err=True
            )
            raise typer.Exit(code=1) from exc

    totals = {"events": 0, "fighters": 0, "fights": 0, "fight_stats": 0, "judge_scorecards": 0}
    try:
        with PoliteHttpClient(settings) as http:
            client = EspnClient(http, known_fighter_ids=known_fighter_ids)
            if mode == "upcoming":
                candidate_ids = client.fetch_upcoming_event_ids()
            else:
                target_seasons = season or [datetime.now(tz=UTC).year]
                candidate_ids = []
                for year in target_seasons:
                    candidate_ids.extend(client.fetch_season_event_ids(year))
                if not full_refresh:
                    candidate_ids = [eid for eid in candidate_ids if eid not in existing_completed]

            processed = 0
            for event_id in candidate_ids:
                if limit is not None and processed >= limit:
                    break
                bundle = client.fetch_event_bundle(event_id, expected_status=mode)
                if bundle is None:
                    continue

                if dry_run:
                    totals["events"] += 1
                    totals["fighters"] += len(bundle.fighters)
                    totals["fights"] += len(bundle.fights)
                    totals["fight_stats"] += len(bundle.fight_stats)
                    totals["judge_scorecards"] += len(bundle.judge_scorecards)
                else:
                    with get_connection(settings) as conn:
                        counts = persist_espn_event_bundle(conn, bundle)
                    for key in totals:
                        totals[key] += counts[key]
                processed += 1
    except UfcLabsError as exc:
        typer.secho(f"Falha na ingestão ESPN: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    prefix = "[DRY-RUN] " if dry_run else ""
    typer.secho(
        f"{prefix}Ingestão ESPN ({mode}) concluída: "
        f"{totals['events']} evento(s), {totals['fights']} luta(s), "
        f"{totals['fighters']} lutador(es), {totals['fight_stats']} stat(s), "
        f"{totals['judge_scorecards']} papeleta(s).",
        fg=typer.colors.GREEN,
    )
