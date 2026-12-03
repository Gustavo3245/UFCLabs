"""Interface de linha de comando (CLI) do pipeline UfcLabs."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ufclabs import __version__
from ufclabs.config import get_settings
from ufclabs.db import apply_sql_migrations, check_connection, get_connection
from ufclabs.exceptions import DatabaseError
from ufclabs.utils.logging import configure_logging

app = typer.Typer(
    name="ufclabs",
    help="CLI do pipeline de dados e análises do UfcLabs.",
    no_args_is_help=True,
)
db_app = typer.Typer(help="Operações de verificação e inicialização do PostgreSQL.")
app.add_typer(db_app, name="db")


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
