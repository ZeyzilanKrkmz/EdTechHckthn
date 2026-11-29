"""Öğretmen paneli AI uçlarının backend tarafı (K-030; servisler Semra, app/ai/teacher).

Sınıf bağlamı (demo): sınıf arkadaşları `build_sample_class()` sentetik verisinden gelir
(kanıt ve oturumlarıyla; ekranda "örnek veri" etiketi). Ece'nin twin'i, kanıtları ve oturumları
depodan okunur ve örnekteki Ece'nin yerine konur; böylece Ece'nin canlı oturumu sınıf analizine
anında yansır. OYSS sonuçları varsa asistan için ayrı olgu olarak eklenir; Kiko skorunu
değiştirmez.

AI kodu depoya, HTTP'ye ya da twin güncellemesine dokunmaz (AGENTS §11); veriyi bu katman getirir.
"""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import TYPE_CHECKING

from pydantic import Field

from app.ai.teacher.analytics import class_overview
from app.ai.teacher.assistant import AssistantAnswer, TeacherAssistant
from app.ai.teacher.context import ClassContext, ClassOverview, SessionSummary
from app.ai.teacher.sample import build_sample_class
from app.ai.teacher.summary import summarize_session
from app.errors import DomainError, NotFoundError
from app.models import ClassOutcomesResponse, ErrorCode, StrictModel, StudentOutcomesResponse
from app.orchestration.ports import SimulationSession
from app.oyss.analysis import DEFAULT_THRESHOLD

if TYPE_CHECKING:
    from app.orchestration.services import KikoBackend

log = logging.getLogger("kiko.teacher_ai")

LIVE_STUDENT_ID = "stu_ece_8a"  # demo öğrencisi; diğerleri sentetik örnek
MAX_QUESTION_CHARS = 500


class AssistantAskRequest(StrictModel):
    class_id: str = Field(pattern=r"^cls_[a-z0-9_]+$", max_length=64)
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    student_id: str | None = Field(default=None, pattern=r"^stu_[a-z0-9_]+$", max_length=64)


class AssistantAskResponse(AssistantAnswer):
    """Asistan cevabı + yedek bayrağı (arayüz kiti `AssistantAnswer` tipiyle birebir)."""

    fallback_used: bool


class TeacherAIService:
    def __init__(self, backend: KikoBackend, assistant: TeacherAssistant) -> None:
        self._ports = backend.p
        self._assistant = assistant

    # ------------------------------------------------------------------ bağlam
    def _live_sessions(self, evidence_ids: list[str]) -> list[SimulationSession]:
        out: list[SimulationSession] = []
        for ev_id in evidence_ids:
            session = self._ports.sessions.get("ses_" + ev_id.removeprefix("ev_"))
            if session is not None:
                out.append(session)
        return out

    def _outcomes(
        self, class_id: str, student_ids: list[str]
    ) -> tuple[ClassOutcomesResponse | None, dict[str, StudentOutcomesResponse]]:
        oyss = self._ports.oyss
        if oyss is None:
            return None, {}
        try:
            class_out: ClassOutcomesResponse | None = oyss.class_outcomes(
                class_id, None, DEFAULT_THRESHOLD
            )
        except NotFoundError:
            class_out = None  # bu sınıf için sınav sonucu yok
        students: dict[str, StudentOutcomesResponse] = {}
        for sid in student_ids:
            try:
                students[sid] = oyss.student_outcomes(sid)
            except NotFoundError:
                continue
        return class_out, students

    def context(self, class_id: str) -> ClassContext:
        sample = build_sample_class()
        if class_id != sample.class_id:
            raise NotFoundError("Sınıf bulunamadı.")
        live = self._ports.twins.get(LIVE_STUDENT_ID)
        twins = list(sample.twins)
        evidences = [e for e in sample.evidences if e.student_id != LIVE_STUDENT_ID]
        sessions = [s for s in sample.sessions if s.student_id != LIVE_STUDENT_ID]
        if live is not None:
            twins = [live if t.student_id == LIVE_STUDENT_ID else t for t in twins]
            live_evidences = self._ports.evidence.list_for_student(LIVE_STUDENT_ID)
            evidences += live_evidences
            sessions += self._live_sessions([e.evidence_id for e in live_evidences])
        class_out, student_out = self._outcomes(class_id, [t.student_id for t in twins])
        return replace(
            sample,
            twins=twins,
            evidences=evidences,
            sessions=sessions,
            class_outcomes=class_out,
            student_outcomes=student_out,
        )

    # -------------------------------------------------------------------- uçlar
    def overview(self, class_id: str) -> ClassOverview:
        return class_overview(self.context(class_id))

    def ask(self, req: AssistantAskRequest) -> AssistantAskResponse:
        ctx = self.context(req.class_id)
        try:
            result = self._assistant.answer(req.question, ctx, req.student_id)
        except KeyError as exc:
            raise NotFoundError("Öğrenci bu sınıfta değil.") from exc
        except ValueError as exc:
            raise DomainError(ErrorCode.validation_error, str(exc)) from exc
        log.info(
            "teacher_assistant type=%s fallback=%s len=%d",
            result.answer.question_type,
            result.fallback_used,
            len(req.question),
        )
        return AssistantAskResponse(
            **result.answer.model_dump(), fallback_used=result.fallback_used
        )

    def summary(self, session_id: str) -> SessionSummary:
        session = self._ports.sessions.get(session_id)
        if session is None:
            for s in build_sample_class().sessions:
                if s.session_id == session_id and s.student_id != LIVE_STUDENT_ID:
                    session = s
                    break
        if session is None:
            raise NotFoundError("Oturum bulunamadı.")
        return summarize_session(session)
