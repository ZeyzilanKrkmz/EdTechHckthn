"""Semra'nın gerçek adaptörlerini bellek deposu ve denetimli kesintilerle sınar."""

import logging
import socket
from collections.abc import Mapping
from dataclasses import replace

import pytest
from app.ai.config import AISettings
from app.ai.errors import AIInvalidOutputError
from app.ai.evaluator import StructuredEvidenceEvaluator
from app.ai.factory import build_providers
from app.ai.kiko_composer import KikoReplyComposer
from app.ai.transport import HttpResponse, HttpTransport
from app.dependencies import build_backend
from app.models import PerformanceType, SimulationChatRequest, SimulationEvaluateRequest, Topic
from app.orchestration.services import KikoBackend
from app.simulation.chat import SimulationChatService

ECE = "stu_ece_8a"
DEPTH = "Derinlik aynı olduğu için basınç aynı."
DENSITY = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."


def backend_with(settings: AISettings, transport: HttpTransport | None = None) -> KikoBackend:
    providers = build_providers(settings, transport=transport)
    return KikoBackend(
        replace(
            build_backend().p,
            chat=SimulationChatService(KikoReplyComposer(settings, providers)),
            evaluator=StructuredEvidenceEvaluator(settings, providers),
        )
    )


def chat_to_review(backend: KikoBackend) -> str:
    sid = None
    for text in ["Başlayalım!", DEPTH, DENSITY]:
        turn = backend.chat(
            SimulationChatRequest(
                student_id=ECE,
                scenario_id="derin_deniz_baraj_01",
                session_id=sid,
                performance_type=PerformanceType.independent,
                message=text,
            )
        )
        if text == DEPTH:
            assert turn.fallback_used
        sid = turn.session_id
    assert sid is not None
    return sid


def test_unreachable_ollama_recovers_through_teacher_dashboard() -> None:
    # Bağlı ama dinlemeyen port; kullanıcının çalışmakta olan Ollama'sına dokunmaz.
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        settings = AISettings.from_env(
            {
                "LLM_BASE_URL": f"http://127.0.0.1:{reserved.getsockname()[1]}/v1",
                "LLM_MODEL": "test",
                "DEMO_FALLBACK": "true",
                "EVALUATOR_LLM": "true",
            }
        )
        backend = backend_with(settings)
        sid = chat_to_review(backend)
        result = backend.evaluate(SimulationEvaluateRequest(student_id=ECE, session_id=sid))
    assert result.fallback_used
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 70
    assert backend.dashboard(ECE).students[0].evidences == [result.evidence]


class Faults:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def post(
        self, url: str, headers: Mapping[str, str], body: bytes, timeout_s: float
    ) -> HttpResponse:
        self.calls.append(url)
        if url.startswith("http://primary.test"):
            raise TimeoutError
        return HttpResponse(200, b"{broken")


def test_timeout_then_invalid_json_are_distinct_and_private_on_both_services(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="kiko.ai")
    settings = AISettings.from_env(
        {
            "LLM_BASE_URL": "http://primary.test/v1",
            "LLM_MODEL": "test",
            "EVALUATOR_LLM": "true",
            "LLM_FALLBACK_ENABLED": "true",
            "LLM_FALLBACK_BASE_URL": "https://backup.test/v1",
            "LLM_FALLBACK_MODEL": "test",
        }
    )
    faults = Faults()
    backend = backend_with(settings, faults)
    sid = chat_to_review(backend)
    result = backend.evaluate(SimulationEvaluateRequest(student_id=ECE, session_id=sid))
    assert result.fallback_used
    assert result.evidence.student_quote == DEPTH  # AI-06 Ş6: yanılgıyı düzelten cümle
    assert (
        faults.calls
        == ["http://primary.test/v1/chat/completions", "https://backup.test/v1/chat/completions"]
        * 2
    )
    for op in ["chat:concede_and_transfer", "evaluate"]:
        failures = [
            r.getMessage()
            for r in caplog.records
            if f"ai_attempt_failed op={op} " in r.getMessage()
        ]
        assert len(failures) == 2
        assert "code=ai_timeout" in failures[0]
        assert "code=ai_invalid_output" in failures[1]
    for private in [DEPTH, DENSITY, "{broken"]:
        assert private not in caplog.text


def test_strict_evaluate_failure_allows_retry_and_mock_never_calls_transport() -> None:
    faults = Faults()
    settings = AISettings.from_env({"MOCK_MODE": "true"})
    backend = backend_with(settings, faults)
    sid = chat_to_review(backend)
    req = SimulationEvaluateRequest(student_id=ECE, session_id=sid)
    assert faults.calls == []
    strict = AISettings.from_env(
        {
            "STRICT_AI": "true",
            "LLM_BASE_URL": "https://backup.test/v1",
            "LLM_MODEL": "test",
            "EVALUATOR_LLM": "true",
        }
    )
    strict_backend = KikoBackend(
        replace(
            backend.p,
            evaluator=StructuredEvidenceEvaluator(
                strict, build_providers(strict, transport=faults)
            ),
        )
    )
    with pytest.raises(AIInvalidOutputError):
        strict_backend.evaluate(req)
    assert strict_backend.get_twin(ECE).topic_mastery[Topic.sivi_basinci].independent_score == 35
    assert strict_backend.dashboard(ECE).students[0].evidences == []
    result = backend.evaluate(req)
    assert result.fallback_used
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 70
    assert backend.evaluate(req).duplicate
    assert len(faults.calls) == 1
