"""Dependency wiring. The only place where storage and AI adapters are chosen.

Storage:
    DATABASE_URL set   -> PostgreSQL repositories (Gizem, app/repositories/postgres.py)
    DATABASE_URL unset -> in-memory repositories seeded from data/seeds (same rules)
AI (Semra, app/ai + app/simulation), configured from env (see .env.example):
    MOCK_MODE=true      -> no model call, deterministic Kiko
    DEMO_FALLBACK=true  -> model error/timeout falls back to deterministic Kiko
    STRICT_AI=true      -> model errors are returned to the client (502/503/504)
Missing AI settings fail at startup (AIConfigError), never silently.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import Request

from app.ai.config import AISettings
from app.ai.evaluator import build_evidence_evaluator
from app.db import seed
from app.orchestration.ai_health import AIHealthProbe
from app.orchestration.oyss_memory import (
    MemoryClassDirectory,
    MemoryExamRepository,
    MemoryOutcomeTopicMap,
    TwinsWithAdded,
)
from app.orchestration.oyss_service import OyssService
from app.orchestration.services import KikoBackend, Ports
from app.orchestration.teacher_ai import TeacherAIService
from app.simulation.chat import build_chat_service

log = logging.getLogger("kiko.api")


def build_repositories():
    if os.environ.get("DATABASE_URL"):
        from app.repositories.postgres import postgres_repositories

        log.info("storage=postgres")
        return postgres_repositories()

    from app.repositories.memory import memory_repositories

    log.info("storage=memory")
    return memory_repositories(
        seed.load_students(), [content for content, _meta in seed.load_contents()]
    )


def build_oyss(repos: Any) -> tuple[Any, OyssService]:
    """OYSS ports (contract 2.1): Postgres repositories (GIZEM-DB-06) when the storage provides
    them, otherwise the in-memory adapters. Same ports, same tests (tests/integration/test_oyss.py,
    tests/database/test_oyss_postgres.py).

    Duck-typed on purpose: before GIZEM-DB-06 is merged the Postgres bundle has no OYSS
    repositories, and the API must still start (it falls back to memory and says so).
    """
    pg = [getattr(repos, name, None) for name in ("directory", "exams", "outcome_topics")]
    if all(pg):
        log.info("oyss storage=postgres")
        directory, exams, topics = pg
        return repos.twins, OyssService(repos.twins, directory, exams, topics)
    if os.environ.get("DATABASE_URL"):
        log.warning("oyss storage=memory: Postgres OYSS repositories not available (GIZEM-DB-06)")
    else:
        log.info("oyss storage=memory")
    memory_directory = MemoryClassDirectory(repos.twins)
    twins = TwinsWithAdded(repos.twins, memory_directory)
    return twins, OyssService(
        twins, memory_directory, MemoryExamRepository(), MemoryOutcomeTopicMap()
    )


def build_backend() -> KikoBackend:
    repos = build_repositories()
    ai = AISettings.from_env()
    log.info(
        "ai mock=%s fallback=%s strict=%s hint_downgrade=%s",
        ai.mock_mode,
        ai.deterministic_fallback_allowed,
        ai.strict_ai,
        ai.evidence_hint_downgrade,
    )
    twins, oyss = build_oyss(repos)
    return KikoBackend(
        Ports(
            twins=twins,
            contents=repos.contents,
            evidence=repos.evidence,
            sessions=repos.sessions,
            demo_reset=repos.demo_reset,
            db_health=repos.db_health,
            chat=build_chat_service(ai),
            evaluator=build_evidence_evaluator(ai),
            ai_health=AIHealthProbe(ai),
            oyss=oyss,
        )
    )


def get_backend(request: Request) -> KikoBackend:
    return request.app.state.backend


def get_teacher_ai(request: Request) -> TeacherAIService:
    """Öğretmen AI servisi (K-030): ilk istekte bir kez kurulur, sonra paylaşılır."""
    svc = getattr(request.app.state, "teacher_ai", None)
    if svc is None:
        from app.ai.teacher.assistant import build_teacher_assistant

        svc = TeacherAIService(request.app.state.backend, build_teacher_assistant())
        request.app.state.teacher_ai = svc
    return svc
