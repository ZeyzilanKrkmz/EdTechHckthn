"""Dependency wiring. The only place where storage and AI adapters are chosen.

Storage:
    DATABASE_URL set   -> PostgreSQL repositories (Gizem, app/repositories/postgres.py)
    DATABASE_URL unset -> in-memory repositories seeded from data/seeds (same rules)
AI:
    Fake Kiko chat / evaluator until SEMRA-AI-* lands (app/orchestration/fakes.py).
"""

from __future__ import annotations

import logging
import os

from fastapi import Request

from app.db import seed
from app.orchestration.fakes import FakeEvidenceEvaluator, FakeKikoChat
from app.orchestration.services import KikoBackend, Ports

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


def build_backend() -> KikoBackend:
    repos = build_repositories()
    return KikoBackend(
        Ports(
            twins=repos.twins,
            contents=repos.contents,
            evidence=repos.evidence,
            sessions=repos.sessions,
            demo_reset=repos.demo_reset,
            db_health=repos.db_health,
            # TODO(ZEYNEP-BE-04, AI half): replace with Semra's services.
            chat=FakeKikoChat(),
            evaluator=FakeEvidenceEvaluator(),
        )
    )


def get_backend(request: Request) -> KikoBackend:
    return request.app.state.backend
