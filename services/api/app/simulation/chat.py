"""Backend'in KikoChatService portu için durum makinesi adaptörü."""

from __future__ import annotations

import logging

from app.ai.config import AISettings
from app.ai.factory import build_providers
from app.ai.kiko_composer import KikoReplyComposer
from app.models import ChatRole
from app.orchestration.ports import KikoTurn, SimulationSession
from app.simulation.scenarios import DERIN_DENIZ, SCENARIOS, ScenarioSpec
from app.simulation.state_machine import next_turn, turn_counters

log = logging.getLogger(__name__)


def scenario_for(scenario_id: str) -> ScenarioSpec:
    """Kayıtlı senaryo; bilinmeyen kimlikte Derin Deniz (uyarı loglanır, görünür olur)."""
    spec = SCENARIOS.get(scenario_id)
    if spec is None:
        log.warning("unknown_scenario_default scenario_id=%s", scenario_id)
        return DERIN_DENIZ
    return spec


class SimulationChatService:
    def __init__(self, composer: KikoReplyComposer) -> None:
        self._composer = composer

    def reply(self, session: SimulationSession, student_message: str) -> KikoTurn:
        scenario = scenario_for(session.scenario_id)
        students = (m.text for m in session.transcript if m.role is ChatRole.student)
        stuck, full_requests = turn_counters(students, session.state, scenario)
        transition = next_turn(session.state, student_message, stuck, full_requests, scenario)
        reply = self._composer.compose(
            transition.intent,
            transcript=session.transcript,
            student_message=student_message,
            variant_key=f"{session.session_id}:{len(session.transcript)}",
            scenario=scenario,
        )
        return KikoTurn(reply.text, transition.state, reply.mood, reply.fallback_used)


def build_chat_service(settings: AISettings | None = None) -> SimulationChatService:
    """Backend (BE-04) için tek satırlık kurulum: `chat=build_chat_service()`.

    Ayarlar env'den okunur (`AISettings.from_env`). Eksik/geçersiz ayar `AIConfigError`
    fırlatır; uygulama açılışında görünür olur, sessiz varsayılana düşmez.
    """
    s = settings if settings is not None else AISettings.from_env()
    return SimulationChatService(KikoReplyComposer(s, build_providers(s)))
