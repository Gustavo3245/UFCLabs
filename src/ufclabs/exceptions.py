"""Exceções de domínio do pipeline UfcLabs."""

from __future__ import annotations


class UfcLabsError(Exception):
    """Exceção base para todos os erros de domínio do UfcLabs."""


class ScraperError(UfcLabsError):
    """Erro genérico durante coleta ou parsing de fontes externas."""


class SourceUnavailableError(ScraperError):
    """Fonte externa indisponível após esgotar tentativas de retry."""

    def __init__(
        self, url: str, status_code: int | None = None, message: str | None = None
    ) -> None:
        self.url = url
        self.status_code = status_code
        detail = message or f"Fonte indisponível ({status_code or 'sem status'}): {url}"
        super().__init__(detail)


class ScraperParseError(ScraperError):
    """Quebra de layout HTML ou ausência de seletor crítico durante o parsing."""

    def __init__(self, url: str, selector: str, message: str | None = None) -> None:
        self.url = url
        self.selector = selector
        detail = message or f"Falha ao parsear seletor '{selector}' em {url}"
        super().__init__(detail)


class DatabaseError(UfcLabsError):
    """Erro durante conexão, bootstrap de schema ou persistência no PostgreSQL."""


class ReconciliationError(UfcLabsError):
    """Erro durante conciliação de entidades entre fontes externas e UFCStats."""
