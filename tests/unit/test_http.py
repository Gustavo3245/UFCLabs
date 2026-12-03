"""Testes unitários para o cliente HTTP educado (throttling e retries)."""

from __future__ import annotations

import httpx
import pytest
import respx

from ufclabs.config import Settings
from ufclabs.exceptions import SourceUnavailableError
from ufclabs.utils.http import PoliteHttpClient


def _make_settings(*, delay: float = 0.5, retries: int = 2) -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        scrape_delay_sec=delay,
        scrape_max_retries=retries,
        user_agent="UfcLabsTest/0.1",
    )


@respx.mock
def test_http_client_get_text_sets_user_agent_and_throttles() -> None:
    url = "http://www.ufcstats.com/statistics/events/upcoming"
    route = respx.get(url).mock(return_value=httpx.Response(200, text="<html>ok</html>"))

    sleeps: list[float] = []
    # Req 1: started=10.0, finished=10.1
    # Req 2: throttle checks 10.2 -> sleeps 0.4 -> started=10.6, finished=10.7
    clock = iter([10.0, 10.1, 10.2, 10.6, 10.7])

    with PoliteHttpClient(
        _make_settings(delay=0.5),
        sleep_fn=sleeps.append,
        monotonic_fn=lambda: next(clock),
    ) as client:
        assert client.get_text(url) == "<html>ok</html>"
        assert client.get_text(url) == "<html>ok</html>"

    assert route.call_count == 2
    assert route.calls[0].request.headers["user-agent"] == "UfcLabsTest/0.1"
    assert len(sleeps) == 1
    assert sleeps[0] == pytest.approx(0.4)


@respx.mock
def test_http_client_retries_on_503_then_succeeds() -> None:
    url = "http://www.ufcstats.com/event-details/abc123"
    route = respx.get(url).mock(
        side_effect=[
            httpx.Response(503, text="busy"),
            httpx.Response(200, text="<html>recovered</html>"),
        ]
    )
    sleeps: list[float] = []

    with PoliteHttpClient(
        _make_settings(delay=0.0, retries=2),
        sleep_fn=sleeps.append,
        jitter_fn=lambda _a, _b: 0.1,
    ) as client:
        body = client.get_text(url)

    assert body == "<html>recovered</html>"
    assert route.call_count == 2
    assert sleeps == [pytest.approx(0.6)]


@respx.mock
def test_http_client_honors_retry_after_on_429() -> None:
    url = "http://www.ufcstats.com/fighter-details/xyz999"
    respx.get(url).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "2.5"}),
            httpx.Response(200, json={"ok": True}),
        ]
    )
    sleeps: list[float] = []

    with PoliteHttpClient(
        _make_settings(delay=0.0, retries=1),
        sleep_fn=sleeps.append,
    ) as client:
        data = client.get_json(url)

    assert data == {"ok": True}
    assert sleeps == [pytest.approx(2.5)]


@respx.mock
def test_http_client_does_not_retry_on_404() -> None:
    url = "http://www.ufcstats.com/event-details/missing"
    route = respx.get(url).mock(return_value=httpx.Response(404))

    with (
        PoliteHttpClient(_make_settings(delay=0.0, retries=3), sleep_fn=lambda _: None) as client,
        pytest.raises(SourceUnavailableError) as exc_info,
    ):
        client.get_text(url)

    assert route.call_count == 1
    assert exc_info.value.status_code == 404


@respx.mock
def test_http_client_raises_after_transport_retries_exhausted() -> None:
    url = "http://www.ufcstats.com/statistics/events/completed"
    route = respx.get(url).mock(side_effect=httpx.ConnectTimeout("timeout"))

    with (
        PoliteHttpClient(_make_settings(delay=0.0, retries=2), sleep_fn=lambda _: None) as client,
        pytest.raises(SourceUnavailableError, match="3 tentativas"),
    ):
        client.get_text(url)

    assert route.call_count == 3
