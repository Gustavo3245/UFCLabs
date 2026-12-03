"""Cliente HTTP educado com timeout explícito, rate-limiting e retry com backoff."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from types import TracebackType
from typing import Any

import httpx

from ufclabs.config import Settings, get_settings
from ufclabs.exceptions import SourceUnavailableError
from ufclabs.utils.logging import get_logger

logger = get_logger(__name__)

RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})


class PoliteHttpClient:
    """Wrapper síncrono sobre `httpx.Client` para scraping responsável e resiliente."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
        jitter_fn: Callable[[float, float], float] = random.uniform,
    ) -> None:
        cfg = settings or get_settings()
        self._delay_sec = cfg.scrape_delay_sec
        self._max_retries = cfg.scrape_max_retries
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn
        self._jitter = jitter_fn
        self._last_request_at: float | None = None

        timeout = httpx.Timeout(
            connect=cfg.http_timeout_connect_sec,
            read=cfg.http_timeout_read_sec,
            write=10.0,
            pool=10.0,
        )
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": cfg.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )

    def __enter__(self) -> PoliteHttpClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Fecha o pool de conexões subjacente."""
        self._client.close()

    def _throttle(self) -> None:
        """Garante intervalo mínimo entre requisições consecutivas."""
        if self._delay_sec <= 0 or self._last_request_at is None:
            return
        elapsed = self._monotonic() - self._last_request_at
        remaining = self._delay_sec - elapsed
        if remaining > 0:
            self._sleep(remaining)

    def _compute_backoff(self, attempt: int, retry_after_header: str | None = None) -> float:
        """Calcula tempo de espera para retry (respeita `Retry-After` numérico se presente)."""
        if retry_after_header is not None:
            try:
                parsed = float(retry_after_header)
                if parsed >= 0:
                    return parsed
            except ValueError:
                pass
        base = float(2**attempt) * 0.5
        return base + self._jitter(0.0, 0.25)

    def get(self, url: str) -> httpx.Response:
        """Executa GET com throttling e retries automáticos para erros transitórios."""
        last_status: int | None = None
        last_error: str | None = None

        for attempt in range(self._max_retries + 1):
            self._throttle()
            started = self._monotonic()
            try:
                response = self._client.get(url)
                finished = self._monotonic()
                self._last_request_at = finished
            except httpx.TransportError as exc:
                self._last_request_at = self._monotonic()
                last_error = str(exc)
                if attempt < self._max_retries:
                    wait_sec = self._compute_backoff(attempt)
                    logger.warning(
                        "http_transport_retry",
                        url=url,
                        attempt=attempt + 1,
                        wait_sec=round(wait_sec, 2),
                        error=last_error,
                    )
                    self._sleep(wait_sec)
                    continue
                raise SourceUnavailableError(
                    url=url,
                    message=f"Erro de transporte após {self._max_retries + 1} tentativas: {exc}",
                ) from exc

            duration_ms = round((finished - started) * 1000, 1)

            if response.status_code < 400:
                logger.debug(
                    "http_get_ok",
                    url=url,
                    status_code=response.status_code,
                    duration_ms=duration_ms,
                )
                return response

            last_status = response.status_code
            if response.status_code in RETRYABLE_STATUS_CODES and attempt < self._max_retries:
                wait_sec = self._compute_backoff(attempt, response.headers.get("Retry-After"))
                logger.warning(
                    "http_status_retry",
                    url=url,
                    status_code=response.status_code,
                    attempt=attempt + 1,
                    wait_sec=round(wait_sec, 2),
                )
                self._sleep(wait_sec)
                continue

            raise SourceUnavailableError(
                url=url,
                status_code=response.status_code,
                message=f"HTTP {response.status_code} ao acessar {url}",
            )

        raise SourceUnavailableError(url=url, status_code=last_status, message=last_error)

    def get_text(self, url: str) -> str:
        """Executa GET e retorna o corpo textual (HTML/XML)."""
        return self.get(url).text

    def get_json(self, url: str) -> Any:
        """Executa GET e desserializa o corpo JSON."""
        return self.get(url).json()
