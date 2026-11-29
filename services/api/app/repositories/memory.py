"""Veritabanısız repository'ler (GIZEM-DB-02). postgres.py ile aynı davranır."""

from __future__ import annotations

import copy
import threading
from collections.abc import Iterable
from dataclasses import dataclass

from app.models import ComponentHealth, ContentTwin, LearningEvidence, StudentTwin, Topic
from app.orchestration.ports import SimulationSession
from app.repositories import errors
from app.repositories.rules import checked_mastery, checked_performance_type


class _Store:
    def __init__(self, twins: Iterable[StudentTwin], contents: Iterable[ContentTwin]) -> None:
        self.lock = threading.Lock()
        self.initial_twins = {t.student_id: t.model_copy(deep=True) for t in twins}
        self.initial_contents = {c.content_id: c.model_copy(deep=True) for c in contents}
        self.twins = copy.deepcopy(self.initial_twins)
        self.contents = copy.deepcopy(self.initial_contents)
        self.sessions: dict[str, SimulationSession] = {}
        # Ekleme sırası korunur: (session_id, transcript_hash) -> evidence
        self.evidence: dict[tuple[str, str], LearningEvidence] = {}


class MemoryStudentTwinRepository:
    def __init__(self, store: _Store) -> None:
        self._s = store

    def get(self, student_id: str) -> StudentTwin | None:
        twin = self._s.twins.get(student_id)
        return twin.model_copy(deep=True) if twin else None

    def list_all(self) -> list[StudentTwin]:
        return [self._s.twins[k].model_copy(deep=True) for k in sorted(self._s.twins)]


class MemoryContentTwinRepository:
    def __init__(self, store: _Store) -> None:
        self._s = store

    def list_by_topic(self, topic: Topic) -> list[ContentTwin]:
        return [
            c.model_copy(deep=True)
            for _, c in sorted(self._s.contents.items())
            if c.topic == topic
        ]


class MemoryLearningEvidenceRepository:
    def __init__(self, store: _Store) -> None:
        self._s = store

    def list_for_student(self, student_id: str) -> list[LearningEvidence]:
        return [
            e.model_copy(deep=True)
            for e in self._s.evidence.values()
            if e.student_id == student_id
        ]

    def get_for_session(self, session_id: str) -> LearningEvidence | None:
        found = [e for (sid, _), e in self._s.evidence.items() if sid == session_id]
        return found[-1].model_copy(deep=True) if found else None

    def record_with_twin(
        self,
        session_id: str,
        transcript_hash: str,
        evidence: LearningEvidence,
        updated_twin: StudentTwin,
    ) -> bool:
        if evidence.student_id != updated_twin.student_id:
            raise errors.conflict("Evidence ve twin farklı öğrencilere ait.")
        with self._s.lock:
            key = (session_id, transcript_hash)
            if key in self._s.evidence:
                return False
            session = self._s.sessions.get(session_id)
            if session is None or session.student_id != evidence.student_id:
                raise errors.conflict()
            if any(e.evidence_id == evidence.evidence_id for e in self._s.evidence.values()):
                raise errors.conflict()
            current = self._s.twins.get(updated_twin.student_id)
            if current is None:
                raise errors.twin_missing()
            mastery = checked_mastery(
                current.topic_mastery.get(evidence.topic), updated_twin, evidence
            )
            merged = current.model_copy(deep=True)
            merged.kiko_state = updated_twin.kiko_state.model_copy(deep=True)
            merged.topic_mastery = {**merged.topic_mastery, evidence.topic: mastery.model_copy(deep=True)}
            self._s.evidence[key] = evidence.model_copy(deep=True)
            self._s.twins[merged.student_id] = merged
            return True


class MemorySimulationSessionRepository:
    def __init__(self, store: _Store) -> None:
        self._s = store

    def create(self, session: SimulationSession) -> None:
        with self._s.lock:
            if session.session_id in self._s.sessions or session.student_id not in self._s.twins:
                raise errors.conflict()
            self._s.sessions[session.session_id] = copy.deepcopy(session)

    def get(self, session_id: str) -> SimulationSession | None:
        return copy.deepcopy(self._s.sessions.get(session_id))

    def save(self, session: SimulationSession) -> None:
        with self._s.lock:
            stored = self._s.sessions.get(session.session_id)
            if stored is None:
                raise errors.session_missing()
            if session.transcript[: len(stored.transcript)] != stored.transcript:
                raise errors.conflict("Oturum başka bir istekle güncellendi.")
            stored.performance_type = checked_performance_type(
                stored.performance_type, session.performance_type
            )
            stored.state = session.state
            stored.transcript = copy.deepcopy(session.transcript)


class MemoryDemoResetService:
    def __init__(self, store: _Store) -> None:
        self._s = store

    def reset(self, student_id: str) -> None:
        with self._s.lock:
            initial = self._s.initial_twins.get(student_id)
            if initial is None:
                raise errors.twin_missing()
            self._s.twins[student_id] = initial.model_copy(deep=True)
            self._s.contents.update(copy.deepcopy(self._s.initial_contents))
            self._s.evidence = {
                k: e for k, e in self._s.evidence.items() if e.student_id != student_id
            }
            self._s.sessions = {
                k: v for k, v in self._s.sessions.items() if v.student_id != student_id
            }


class MemoryHealthProbe:
    def health(self) -> ComponentHealth:
        return ComponentHealth.mock


@dataclass(frozen=True)
class MemoryRepositories:
    twins: MemoryStudentTwinRepository
    contents: MemoryContentTwinRepository
    evidence: MemoryLearningEvidenceRepository
    sessions: MemorySimulationSessionRepository
    db_health: MemoryHealthProbe
    demo_reset: MemoryDemoResetService


def memory_repositories(
    twins: Iterable[StudentTwin] = (), contents: Iterable[ContentTwin] = ()
) -> MemoryRepositories:
    store = _Store(twins, contents)
    return MemoryRepositories(
        twins=MemoryStudentTwinRepository(store),
        contents=MemoryContentTwinRepository(store),
        evidence=MemoryLearningEvidenceRepository(store),
        sessions=MemorySimulationSessionRepository(store),
        db_health=MemoryHealthProbe(),
        demo_reset=MemoryDemoResetService(store),
    )
