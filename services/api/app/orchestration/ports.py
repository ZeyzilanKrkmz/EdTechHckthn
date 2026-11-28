"""Ports the backend orchestration depends on.

The API never talks to the DB or the LLM directly; it talks to these Protocols.
- Data ports are implemented by Gizem (`app/repositories/`).
- AI ports are implemented by Semra (`app/ai/`, `app/simulation/`).
Until those land, `app/orchestration/fakes.py` provides in-memory implementations.

Signatures here are the integration surface. Changes go through the worklog.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Protocol

from app.models import (
    ChatMessage,
    ComponentHealth,
    ContentTwin,
    KikoMood,
    LearningEvidence,
    PerformanceType,
    SimulationState,
    StudentTwin,
    Topic,
)

# --------------------------------------------------------------------------- #
# Data ports (Gizem)
# --------------------------------------------------------------------------- #


@dataclass
class SimulationSession:
    session_id: str
    student_id: str
    scenario_id: str
    topic: Topic
    performance_type: PerformanceType
    state: SimulationState = SimulationState.misconception_present
    transcript: list[ChatMessage] = field(default_factory=list)


def transcript_hash(transcript: list[ChatMessage]) -> str:
    """Stable sha256 of a transcript; the only hash format used for idempotency."""
    canonical = json.dumps(
        [m.model_dump(mode="json") for m in transcript],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class StaleTwinError(Exception):
    """Raised by `record_with_twin` when the stored twin changed since it was read.

    Optimistic concurrency: the repository must write nothing (no evidence, no twin)
    before raising. The backend re-reads the twin and retries.
    """


class StudentTwinRepository(Protocol):
    def get(self, student_id: str) -> StudentTwin | None: ...
    def list_all(self) -> list[StudentTwin]: ...


class ContentTwinRepository(Protocol):
    def list_by_topic(self, topic: Topic) -> list[ContentTwin]: ...


class LearningEvidenceRepository(Protocol):
    def list_for_student(self, student_id: str) -> list[LearningEvidence]: ...
    def get_for_session(self, session_id: str) -> LearningEvidence | None: ...

    def record_with_twin(
        self,
        session_id: str,
        transcript_hash: str,
        evidence: LearningEvidence,
        updated_twin: StudentTwin,
    ) -> bool:
        """Atomically persist evidence AND the updated twin (GIZEM-DB-04).

        `transcript_hash` = `transcript_hash(session.transcript)` (sha256 hex).
        Same (session_id, transcript_hash) again -> no-op, return False.
        Returns True when a new evidence row was written.
        Raises StaleTwinError (writing nothing) if the stored twin no longer
        matches the one `updated_twin` was computed from.
        """
        ...


class SimulationSessionRepository(Protocol):
    def create(self, session: SimulationSession) -> None: ...
    def get(self, session_id: str) -> SimulationSession | None: ...
    def save(self, session: SimulationSession) -> None: ...


class DemoResetService(Protocol):
    def reset(self, student_id: str) -> None:
        """Transactionally restore seed state and clear evidence (GIZEM-DB-05)."""
        ...


class HealthProbe(Protocol):
    def health(self) -> ComponentHealth: ...


# --------------------------------------------------------------------------- #
# AI ports (Semra)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class KikoTurn:
    text: str
    next_state: SimulationState
    mood: KikoMood
    fallback_used: bool


@dataclass(frozen=True)
class EvaluationResult:
    evidence: LearningEvidence
    fallback_used: bool


class KikoChatService(Protocol):
    def reply(self, session: SimulationSession, student_message: str) -> KikoTurn: ...


class EvidenceEvaluator(Protocol):
    def evaluate(self, session: SimulationSession) -> EvaluationResult:
        """Return a validated LearningEvidence. Must never touch the twin or DB."""
        ...
