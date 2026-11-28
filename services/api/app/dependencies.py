"""Dependency wiring. The only place where fakes are swapped for real adapters."""

from __future__ import annotations

from fastapi import Request

from app.orchestration.fakes import (
    FakeEvidenceEvaluator,
    FakeKikoChat,
    InMemoryStore,
    SessionRepoView,
)
from app.orchestration.services import KikoBackend, Ports


def build_backend() -> KikoBackend:
    # TODO(ZEYNEP-BE-04): replace with Gizem repositories + Semra services.
    store = InMemoryStore()
    return KikoBackend(
        Ports(
            twins=store,
            contents=store,
            evidence=store,
            sessions=SessionRepoView(store),
            demo_reset=store,
            db_health=store,
            chat=FakeKikoChat(),
            evaluator=FakeEvidenceEvaluator(),
        )
    )


def get_backend(request: Request) -> KikoBackend:
    return request.app.state.backend
