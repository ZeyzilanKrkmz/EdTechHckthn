"""Backend orchestration services. Routers call these; these call ports.

Rules enforced here (AGENTS.md §11):
- Model output is untrusted: evidence is re-validated and grounded before use.
- Only validated evidence can change a StudentTwin, and only via the atomic
  `record_with_twin` port.
- `assisted` performance never raises `independent_score`.
"""

from __future__ import annotations

import secrets
import threading
import zlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import ValidationError

from app import recommender
from app.errors import DomainError, NotFoundError
from app.models import (
    CONTRACT_VERSION,
    KNOWN_MISCONCEPTIONS,
    ChatMessage,
    ChatRole,
    ComponentHealth,
    DemoResetResponse,
    ErrorCode,
    HealthResponse,
    KikoMood,
    LearningEvidence,
    MasteryStatus,
    PerformanceType,
    RecommendRequest,
    RecommendResponse,
    ScenarioSummary,
    SimulationChatRequest,
    SimulationChatResponse,
    SimulationEvaluateRequest,
    SimulationEvaluateResponse,
    SimulationState,
    StudentTwin,
    TeacherDashboardResponse,
    TeacherFlag,
    TeacherStudentCard,
    Topic,
)
from app.orchestration.ai_health import StaticHealth

if TYPE_CHECKING:
    from app.orchestration.oyss_service import OyssService

from app.orchestration.ports import (
    ContentTwinRepository,
    DemoResetService,
    EvidenceEvaluator,
    HealthProbe,
    KikoChatService,
    LearningEvidenceRepository,
    SimulationSession,
    SimulationSessionRepository,
    StaleTwinError,
    StudentTwinRepository,
    transcript_hash,
)

MASTERY_THRESHOLD = 70
ENERGY_REWARD_RESOLVED = 18  # Ece demo: 62 -> 80
ENERGY_REWARD_ATTEMPT = 5
MIN_QUOTE_CHARS = 8  # a quote must carry meaning, not just be a substring like "a"
REPEAT_NOTE = (
    " Aynı görev bu öğrenci için daha önce kaydedildi; tekrar skoru değiştirmez,"
    " öğretmen incelemesi önerilir."
)
STALE_TWIN_RETRIES = 3  # optimistic-concurrency retries before returning 409
SESSION_LOCK_STRIPES = 64  # bounded memory: sessions share a fixed pool of locks


def evidence_id_for(session_id: str) -> str:
    """One evidence per session: stable, backend-assigned id."""
    return "ev_" + session_id.removeprefix("ses_")


@dataclass(frozen=True)
class Scenario:
    topic: Topic
    # Server-authoritative: the client may not upgrade a task to "independent"
    # (independent evidence is the only kind that raises independent_score).
    performance_type: PerformanceType


# Scenario registry. Extend when new scenarios ship.
SCENARIOS: dict[str, Scenario] = {
    "derin_deniz_baraj_01": Scenario(Topic.sivi_basinci, PerformanceType.independent),
    "derin_deniz_destekli_01": Scenario(Topic.sivi_basinci, PerformanceType.assisted),
    # K-031 / K-032 (Semra): scenario specs live in app/simulation/scenarios.py.
    "dalgic_gol_01": Scenario(Topic.sivi_basinci, PerformanceType.independent),
    "bataklik_kar_ayakkabisi_01": Scenario(Topic.kati_basinci, PerformanceType.independent),
    "zirve_balon_01": Scenario(Topic.gaz_basinci, PerformanceType.independent),
}


@dataclass
class Ports:
    twins: StudentTwinRepository
    contents: ContentTwinRepository
    evidence: LearningEvidenceRepository
    sessions: SimulationSessionRepository
    demo_reset: DemoResetService
    db_health: HealthProbe
    chat: KikoChatService
    evaluator: EvidenceEvaluator
    ai_health: HealthProbe = field(default_factory=lambda: StaticHealth(ComponentHealth.mock))
    oyss: OyssService | None = None  # contract 2.1; None in backends built without OYSS ports


class KikoBackend:
    def __init__(self, ports: Ports) -> None:
        self.p = ports
        # chat and evaluate of the same session are serialised: otherwise evaluate
        # could record evidence for transcript T1 while chat appends T2, and the
        # session would never become `completed` (evidence written, 409 returned).
        # In-process only (the API runs one uvicorn worker); across processes the
        # evidence check in `_ensure_open` and the repository's transcript-prefix
        # check still refuse a chat after evidence exists.
        self._session_locks = [threading.Lock() for _ in range(SESSION_LOCK_STRIPES)]

    def _lock_for(self, session_id: str) -> threading.Lock:
        return self._session_locks[zlib.crc32(session_id.encode()) % SESSION_LOCK_STRIPES]

    # ------------------------------------------------------------------ health
    def health(self) -> HealthResponse:
        try:
            db = self.p.db_health.health()
        except Exception:  # health must never raise
            db = ComponentHealth.unavailable
        try:
            ai = self.p.ai_health.health()
        except Exception:
            ai = ComponentHealth.unavailable
        components = {"api": ComponentHealth.ok, "database": db, "ai": ai}
        degraded = any(c is ComponentHealth.unavailable for c in components.values())
        return HealthResponse(
            status="degraded" if degraded else "ok",
            contract_version=CONTRACT_VERSION,
            components=components,
        )

    # -------------------------------------------------------------------- twin
    def get_twin(self, student_id: str) -> StudentTwin:
        twin = self.p.twins.get(student_id)
        if twin is None:
            raise NotFoundError("Öğrenci bulunamadı.")
        return twin

    # -------------------------------------------------------------- recommend
    def recommend(self, req: RecommendRequest) -> RecommendResponse:
        twin = self.get_twin(req.student_id)
        recs = recommender.recommend(
            twin, req.topic, self.p.contents.list_by_topic(req.topic), req.limit
        )
        return RecommendResponse(student_id=req.student_id, topic=req.topic, recommendations=recs)

    # -------------------------------------------------------------- simulation
    def _session_for(self, session_id: str, student_id: str) -> SimulationSession:
        session = self.p.sessions.get(session_id)
        if session is None or session.student_id != student_id:
            raise NotFoundError("Simülasyon oturumu bulunamadı.")
        return session

    def chat(self, req: SimulationChatRequest) -> SimulationChatResponse:
        self.get_twin(req.student_id)
        if req.session_id is None:
            return self._chat(req)
        with self._lock_for(req.session_id):
            return self._chat(req)

    def _chat(self, req: SimulationChatRequest) -> SimulationChatResponse:
        claimed = req.performance_type if "performance_type" in req.model_fields_set else None
        if req.session_id is None:
            scenario = SCENARIOS.get(req.scenario_id)
            if scenario is None:
                raise NotFoundError("Senaryo bulunamadı.")
            session = SimulationSession(
                session_id=f"ses_{secrets.token_hex(6)}",
                student_id=req.student_id,
                scenario_id=req.scenario_id,
                topic=scenario.topic,
                performance_type=scenario.performance_type,
            )
        else:
            session = self._session_for(req.session_id, req.student_id)
            if session.scenario_id != req.scenario_id:
                raise DomainError(ErrorCode.conflict, "Oturum farklı bir senaryoya ait.")
        if claimed is not None and claimed != session.performance_type:
            if claimed is not PerformanceType.assisted:
                # Never upgrade: assisted work must not raise the independent score.
                raise DomainError(
                    ErrorCode.conflict, "performance_type bu görevin türüyle uyuşmuyor."
                )
            # K-026 b: the student used help (e.g. a sentence starter), so the task becomes
            # assisted. One way only; persisted by SimulationSessionRepository.save.
            session.performance_type = PerformanceType.assisted
        if req.session_id is None:
            self.p.sessions.create(session)
        else:
            self._ensure_open(session)

        turn = self.p.chat.reply(session, req.message)
        session.transcript.append(ChatMessage(role=ChatRole.student, text=req.message))
        reply = ChatMessage(role=ChatRole.kiko, text=turn.text)
        session.transcript.append(reply)
        session.state = turn.next_state
        self.p.sessions.save(session)

        return SimulationChatResponse(
            session_id=session.session_id,
            reply=reply,
            state=session.state,
            kiko_mood=turn.mood,
            performance_type=session.performance_type,
            turn_index=sum(1 for m in session.transcript if m.role is ChatRole.student),
            fallback_used=turn.fallback_used,
        )

    def _ensure_open(self, session: SimulationSession) -> None:
        """Transcript is frozen once evidence exists (transcript_hash idempotency)."""
        if session.state is not SimulationState.completed:
            if self.p.evidence.get_for_session(session.session_id) is None:
                return
            self._mark_completed(session)  # heal: evidence written, state save lost
        raise DomainError(ErrorCode.conflict, "Oturum tamamlandı; yeni görev başlatın.")

    def _mark_completed(self, session: SimulationSession) -> None:
        session.state = SimulationState.completed
        self.p.sessions.save(session)

    def evaluate(self, req: SimulationEvaluateRequest) -> SimulationEvaluateResponse:
        with self._lock_for(req.session_id):
            return self._evaluate(req)

    def _evaluate(self, req: SimulationEvaluateRequest) -> SimulationEvaluateResponse:
        session = self._session_for(req.session_id, req.student_id)

        if self.p.evidence.get_for_session(session.session_id) is not None:
            if session.state is not SimulationState.completed:
                self._mark_completed(session)
            return self._duplicate(session)

        if not any(m.role is ChatRole.student for m in session.transcript):
            raise DomainError(ErrorCode.evidence_rejected, "Değerlendirilecek öğrenci mesajı yok.")

        result = self.p.evaluator.evaluate(session)
        evidence = self._ground_evidence(result.evidence, session)

        digest = transcript_hash(session.transcript)
        first = evidence
        for _ in range(STALE_TWIN_RETRIES):
            twin = self.get_twin(req.student_id)  # re-read on every attempt
            # K-027 b: re-checked on every attempt so a concurrent first evidence is seen.
            repeat = self._is_repeat(session)
            evidence = as_repeat(first) if repeat else first
            updated = apply_evidence(twin, evidence, repeat=repeat)
            try:
                written = self.p.evidence.record_with_twin(
                    session.session_id, digest, evidence, updated
                )
                break
            except StaleTwinError:
                continue
        else:
            # Nothing was written and the session is not completed: safe to retry.
            raise DomainError(
                ErrorCode.conflict, "Öğrenci verisi aynı anda güncellendi; tekrar deneyin."
            )
        self._mark_completed(session)
        if not written:  # lost a race with a concurrent evaluate of the same session
            return self._duplicate(session)

        return SimulationEvaluateResponse(
            evidence=evidence,
            twin=self.get_twin(req.student_id),
            duplicate=False,
            fallback_used=result.fallback_used,
        )

    def _is_repeat(self, session: SimulationSession) -> bool:
        """K-027 b: the student already has evidence for this scenario (assisted or independent)."""
        own = evidence_id_for(session.session_id)
        return any(
            e.scenario_id == session.scenario_id and e.evidence_id != own
            for e in self.p.evidence.list_for_student(session.student_id)
        )

    def _duplicate(self, session: SimulationSession) -> SimulationEvaluateResponse:
        existing = self.p.evidence.get_for_session(session.session_id)
        assert existing is not None
        return SimulationEvaluateResponse(
            evidence=existing,
            twin=self.get_twin(session.student_id),
            duplicate=True,
            fallback_used=False,
        )

    @staticmethod
    def _ground_evidence(raw: LearningEvidence, session: SimulationSession) -> LearningEvidence:
        """Treat evaluator output as untrusted: re-validate and check grounding."""
        try:
            ev = LearningEvidence.model_validate(raw.model_dump(mode="json"))
        except ValidationError as exc:
            raise DomainError(
                ErrorCode.ai_invalid_output, "Değerlendirme çıktısı geçersiz."
            ) from exc

        # Identifiers are assigned by the backend, never by the model.
        ev = ev.model_copy(update={"evidence_id": evidence_id_for(session.session_id)})

        student_texts = [m.text for m in session.transcript if m.role is ChatRole.student]
        problems = []
        if len(ev.student_quote) < MIN_QUOTE_CHARS:
            problems.append("student_quote_too_short")
        if ev.student_id != session.student_id:
            problems.append("student_id")
        if ev.topic != session.topic or ev.scenario_id != session.scenario_id:
            problems.append("topic/scenario")
        # K-013: the evaluator may only DOWNGRADE (hinted independent task -> assisted).
        # Never upgrade: assisted work must not raise the independent score.
        downgrade = (
            session.performance_type is PerformanceType.independent
            and ev.performance_type is PerformanceType.assisted
        )
        if ev.performance_type != session.performance_type and not downgrade:
            problems.append("performance_type")
        if not any(ev.student_quote in t for t in student_texts):
            problems.append("student_quote")
        if ev.resolved_tag is not None and ev.resolved_tag not in KNOWN_MISCONCEPTIONS:
            problems.append("resolved_tag")
        if problems:
            raise DomainError(
                ErrorCode.evidence_rejected,
                "Kanıt doğrulanamadı: " + ", ".join(problems),
            )
        return ev

    # -------------------------------------------------------------- scenarios
    def scenarios(self) -> list[ScenarioSummary]:
        from app.orchestration.scenario_catalog import list_scenarios

        return list_scenarios({sid: sc.performance_type for sid, sc in SCENARIOS.items()})

    # ---------------------------------------------------------------- teacher
    def dashboard(self, student_id: str | None) -> TeacherDashboardResponse:
        twins = [self.get_twin(student_id)] if student_id else self.p.twins.list_all()
        cards = [
            TeacherStudentCard(
                student_id=t.student_id,
                name=t.name,
                grade=t.grade,
                topic_mastery=t.topic_mastery,
                evidences=self.p.evidence.list_for_student(t.student_id),
            )
            for t in twins
        ]
        return TeacherDashboardResponse(generated_at=datetime.now(UTC), students=cards)

    # ------------------------------------------------------------------ demo
    def reset(self, student_id: str) -> DemoResetResponse:
        self.get_twin(student_id)
        if self.p.oyss is not None:  # OYSS data of the student's class + students added there
            class_id = self.p.oyss.directory.class_of(student_id)
            if class_id is not None:
                self.p.oyss.reset_class(class_id)
        self.p.demo_reset.reset(student_id)
        twin = self.get_twin(student_id)
        mastery = twin.topic_mastery.get(Topic.sivi_basinci)
        return DemoResetResponse(
            status="reset",
            student_id=student_id,
            independent_score=mastery.independent_score if mastery else 0,
            evidence_count=len(self.p.evidence.list_for_student(student_id)),
        )


def as_repeat(ev: LearningEvidence) -> LearningEvidence:
    """K-027 b: a repeated scenario is recorded for the teacher but adds nothing to the score."""
    reasoning = ev.ai_reasoning
    if len(reasoning) + len(REPEAT_NOTE) <= 1000:  # LearningEvidence.ai_reasoning max_length
        reasoning += REPEAT_NOTE
    return ev.model_copy(
        update={
            "confidence_delta": 0,
            "teacher_flag": TeacherFlag.needs_teacher_review,
            "ai_reasoning": reasoning,
        }
    )


def apply_evidence(twin: StudentTwin, ev: LearningEvidence, *, repeat: bool = False) -> StudentTwin:
    """Pure function: compute the new twin from validated evidence.

    `repeat` (K-027 b): the scenario was already recorded for this student, so mastery
    (scores, status, misconception tags) stays as it is; only the effort reward is given.
    """
    updated = twin.model_copy(deep=True)
    mastery = updated.topic_mastery.get(ev.topic)
    if mastery is None:
        raise DomainError(ErrorCode.evidence_rejected, "Öğrencide bu konu için kayıt yok.")
    if repeat:
        energy = updated.kiko_state.energy_level + ENERGY_REWARD_ATTEMPT
        updated.kiko_state.energy_level = min(100, energy)
        return updated

    if ev.performance_type is PerformanceType.independent:
        mastery.independent_score = min(100, mastery.independent_score + ev.confidence_delta)
        if ev.misconception_resolved and ev.resolved_tag in mastery.active_misconceptions:
            mastery.active_misconceptions = [
                t for t in mastery.active_misconceptions if t != ev.resolved_tag
            ]
    else:
        mastery.assisted_score = min(100, mastery.assisted_score + ev.confidence_delta)

    if not mastery.active_misconceptions:
        mastery.status = (
            MasteryStatus.mastered
            if mastery.independent_score >= MASTERY_THRESHOLD
            else MasteryStatus.in_progress
        )

    # Kiko energy is a motivation/reward signal, not mastery: effort is rewarded too.
    reward = ENERGY_REWARD_RESOLVED if ev.misconception_resolved else ENERGY_REWARD_ATTEMPT
    updated.kiko_state.energy_level = min(100, updated.kiko_state.energy_level + reward)
    updated.kiko_state.mood = KikoMood.happy if ev.misconception_resolved else KikoMood.concerned
    return updated
