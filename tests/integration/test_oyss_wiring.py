"""OYSS storage wiring (app.dependencies.build_oyss): Postgres repositories when present.

The Postgres behaviour itself is covered by tests/database/test_oyss_postgres.py (Gizem), which
runs tests/integration/test_oyss.py against Postgres.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

from app.db import seed
from app.dependencies import build_oyss
from app.orchestration.oyss_memory import MemoryClassDirectory, TwinsWithAdded
from app.repositories.memory import memory_repositories


def _memory():
    return memory_repositories(seed.load_students(), [c for c, _ in seed.load_contents()])


def test_uses_postgres_oyss_repositories_when_storage_provides_them() -> None:
    base = _memory()
    directory, exams, topics = object(), object(), object()
    repos = SimpleNamespace(
        twins=base.twins, directory=directory, exams=exams, outcome_topics=topics
    )
    twins, oyss = build_oyss(repos)
    assert twins is base.twins  # no in-memory overlay: students live in Postgres
    assert (oyss.directory, oyss.exams, oyss.topics) == (directory, exams, topics)


def test_falls_back_to_memory_without_postgres_repositories() -> None:
    twins, oyss = build_oyss(_memory())
    assert isinstance(twins, TwinsWithAdded)
    assert isinstance(oyss.directory, MemoryClassDirectory)


def test_database_url_without_oyss_repositories_warns_and_still_starts(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Before GIZEM-DB-06 is merged the Postgres bundle has no OYSS repositories."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://unused")
    with caplog.at_level(logging.WARNING, logger="kiko.api"):
        _, oyss = build_oyss(_memory())
    assert isinstance(oyss.directory, MemoryClassDirectory)
    assert "oyss storage=memory" in caplog.text
