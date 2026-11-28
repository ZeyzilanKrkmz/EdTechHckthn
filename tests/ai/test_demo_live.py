"""Sentetik Ece provası. KIKO_LIVE=1 ile yalnız yerel Ollama'ya gider."""

import json
import os
from collections.abc import Mapping, Sequence
from time import monotonic

import pytest
from app.ai.config import AISettings
from app.ai.errors import AIError
from app.ai.evaluator import StructuredEvidenceEvaluator
from app.ai.factory import build_providers
from app.ai.kiko_composer import KikoReplyComposer
from app.ai.kiko_guard import check_reply
from app.ai.provider import LLMMessage, LLMProvider
from app.models import ChatMessage, ChatRole, PerformanceType, SimulationState, TeacherFlag, Topic
from app.orchestration.ports import SimulationSession
from app.simulation.state_machine import next_turn


class RecordingProvider:
    """Yalnız bu sentetik testin model yanıtını inceleme kaydına alır."""

    name = "primary"

    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider
        self.raw: str | None = None

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> str:
        try:
            self.raw = self.provider.chat(
                messages, json_schema=json_schema, temperature=temperature, max_tokens=max_tokens
            )
        except AIError as exc:
            self.raw = exc.code.value
            raise
        return self.raw


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("KIKO_LIVE") != "1", reason="Yerel Ollama provası ayrıca çalıştırılır."
)
def test_live_ece(request: pytest.FixtureRequest) -> None:
    settings = AISettings.from_env(
        {
            "LLM_BASE_URL": "http://127.0.0.1:11434/v1",
            "LLM_MODEL": "qwen3:8b",
            "LLM_EXTRA_BODY": '{"reasoning_effort":"none"}',
            "LLM_TIMEOUT_S": "20",
            "EVALUATOR_LLM": "true",
        }
    )
    provider = RecordingProvider(build_providers(settings)[0])
    composer = KikoReplyComposer(settings, [provider])
    session = SimulationSession(
        "ses_ai05",
        "stu_ece_8a",
        "derin_deniz_baraj_01",
        Topic.sivi_basinci,
        PerformanceType.independent,
    )
    turns = []
    for text in [
        "Başlayalım!",
        "Geniş kapta daha çok su var.",
        "Belki derinlik önemlidir.",
        "Derinlik aynı olduğu için basınç aynı.",
        "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    ]:
        transition = next_turn(session.state, text)
        provider.raw = None
        started = monotonic()
        reply = composer.compose(
            transition.intent,
            transcript=session.transcript,
            student_message=text,
            variant_key=f"{session.session_id}:{len(session.transcript)}",
        )
        previous = [m.text for m in session.transcript if m.role is ChatRole.kiko]
        turns.append(
            dict(
                student=text,
                raw=provider.raw,
                delivered=reply.text,
                source=reply.source,
                seconds=round(monotonic() - started, 2),
                intent=transition.intent.value,
                delivered_violations=[
                    v.value for v in check_reply(reply.text, transition.intent, previous)
                ],
                violations=(
                    [v.value for v in check_reply(provider.raw, transition.intent, previous)]
                    if provider.raw and not provider.raw.startswith("ai_")
                    else []
                ),
            )
        )
        session.transcript.extend(
            [
                ChatMessage(role=ChatRole.student, text=text),
                ChatMessage(role=ChatRole.kiko, text=reply.text),
            ]
        )
        session.state = transition.state
    provider.raw = None
    started = monotonic()
    result = StructuredEvidenceEvaluator(settings, [provider]).evaluate(session)
    record = dict(
        turns=turns,
        evaluator_raw=provider.raw,
        evidence=result.evidence.model_dump(mode="json"),
        evaluator_fallback=result.fallback_used,
        evaluator_seconds=round(monotonic() - started, 2),
    )
    request.node.user_properties.append(("synthetic_run", json.dumps(record, ensure_ascii=False)))
    assert session.state is SimulationState.ready_to_evaluate
    assert any(t["source"] == "primary" for t in turns), "Sohbetin tamamı yedekten geldi"
    assert all(not t["delivered_violations"] for t in turns)
    assert result.evidence.misconception_resolved
    assert result.evidence.confidence_delta == 35
    assert result.evidence.resolved_tag == "sivi_basinci_kap_sekline_baglidir"
    assert result.evidence.teacher_flag in (
        TeacherFlag.ready_for_gaz_basinci,
        TeacherFlag.needs_teacher_review,
    )
    assert any(result.evidence.student_quote in t["student"] for t in turns)
