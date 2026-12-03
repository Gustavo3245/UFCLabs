"""Testes unitários para o módulo de logging estruturado."""

from __future__ import annotations

import json
import logging

import pytest
import structlog

from ufclabs.utils.logging import configure_logging, get_logger


@pytest.fixture(autouse=True)
def _reset_logging() -> None:
    yield
    structlog.reset_defaults()
    logging.getLogger().handlers.clear()


def test_configure_logging_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    structlog.reset_defaults()
    configure_logging(level="INFO", json_logs=True)

    logger = get_logger("ufclabs.test", source="ufcstats")
    logger.info("event_scraped", event_id="abc123")

    captured = capsys.readouterr()
    payload = json.loads(captured.err.strip())
    assert payload["event"] == "event_scraped"
    assert payload["source"] == "ufcstats"
    assert payload["event_id"] == "abc123"
    assert payload["level"] == "info"
    assert "timestamp" in payload


def test_configure_logging_respects_level(capsys: pytest.CaptureFixture[str]) -> None:
    structlog.reset_defaults()
    configure_logging(level="WARNING", json_logs=True)

    logger = get_logger("ufclabs.test.level")
    logger.info("should_not_appear")
    logger.warning("should_appear")

    lines = [line for line in capsys.readouterr().err.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["event"] == "should_appear"
