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


# --------------------------------------------------------------------------- #
# OYSS data ports (Gizem, GIZEM-DB-06). Until then: app/orchestration/oyss_memory.py
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class RosterEntry:
    student_id: str
    full_name: str  # DB-only field (student_twins.full_name); not in the StudentTwin contract


@dataclass(frozen=True)
class StoredQuestion:
    number: int
    outcome: str
    max_points: float
    points: float


@dataclass(frozen=True)
class ExamRecord:
    exam_id: str
    class_id: str
    academic_year: str
    course: str
    exam_name: str
    grade: int


@dataclass(frozen=True)
class ExamImportItem:
    """One student's result from one file, saved inside a single confirm transaction."""

    sha256: str
    file_name: str
    student_id: str
    sitting: str
    questions: tuple[StoredQuestion, ...]


class ClassDirectory(Protocol):
    def class_exists(self, class_id: str) -> bool: ...
    def roster(self, class_id: str) -> list[RosterEntry]: ...
    def class_of(self, student_id: str) -> str | None: ...

    def add_student(self, twin: StudentTwin, class_id: str, full_name: str) -> None:
        """Create the twin and its class membership atomically. Same full name in class -> raise
        `DuplicateStudentError`."""
        ...


class DuplicateStudentError(Exception):
    pass


class ExamResultRepository(Protocol):
    def find_exam(
        self, class_id: str, academic_year: str, course: str, exam_name: str
    ) -> ExamRecord | None: ...
    def has_import(self, sha256: str) -> bool: ...
    def has_result(self, student_id: str, exam_id: str) -> bool: ...

    def save_imports(self, exam: ExamRecord, items: list[ExamImportItem]) -> None:
        """Atomically create the exam (if new) and every item.

        Unique: sha256, (student, exam, question).
        """
        ...

    def latest_exam(self, class_id: str) -> ExamRecord | None: ...
    def get_exam(self, exam_id: str) -> ExamRecord | None: ...
    def exams_for_student(self, student_id: str) -> list[ExamRecord]: ...
    def questions(self, student_id: str, exam_id: str) -> list[StoredQuestion]: ...
    def students_with_results(self, exam_id: str) -> list[str]: ...
    def reset_class(self, class_id: str) -> None: ...


class OutcomeTopicMap(Protocol):
    def topic_of(self, outcome: str) -> Topic | None: ...
