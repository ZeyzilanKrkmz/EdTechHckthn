"""K-006 / denetim bulgusu 3: ayarlardan provider zinciri ve sohbet servisi kurulumu."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field

import pytest
from app.ai.config import AISettings
from app.ai.errors import AIConfigError
from app.ai.factory import CLOUD, PRIMARY, build_providers
from app.ai.kiko_composer import KikoReplyComposer
from app.ai.kiko_prompt import ReplyIntent
from app.ai.transport import HttpResponse
from app.models import PerformanceType, SimulationState, Topic
from app.orchestration.ports import SimulationSession
from app.simulation.chat import SimulationChatService, build_chat_service

OLLAMA = {"LLM_BASE_URL": "http://localhost:11434/v1", "LLM_MODEL": "qwen3:8b"}
CLOUD_ENV = {
    "LLM_FALLBACK_ENABLED": "true",
    "LLM_FALLBACK_BASE_URL": "https://cloud.example.com/v1",
    "LLM_FALLBACK_MODEL": "cloud-model",
    "LLM_FALLBACK_API_KEY": "k-123",
}
GOOD = "Hmm, ama geniş tankta çok daha fazla su var! Bu kadar su dibi itmez mi sence?"


@dataclass
class RoutingTransport:
    """URL'ye göre farklı yanıt veren sahte taşıma: Ollama'yı çöktür, bulut cevap versin."""

    by_host: dict[str, HttpResponse | Exception]
    calls: list[str] = field(default_factory=list)

    def post(
        self, url: str, headers: Mapping[str, str], body: bytes, timeout_s: float
    ) -> HttpResponse:
        self.calls.append(url)
        for host, result in self.by_host.items():
            if host in url:
                if isinstance(result, Exception):
                    raise result
                return result
        raise AssertionError(f"beklenmeyen URL: {url}")


def ok(text: str) -> HttpResponse:
    body = {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}
    return HttpResponse(200, json.dumps(body).encode())


def test_primary_only_by_default() -> None:
    providers = build_providers(AISettings.from_env(OLLAMA))
    assert [p.name for p in providers] == [PRIMARY]


def test_cloud_is_second_when_enabled() -> None:
    providers = build_providers(AISettings.from_env({**OLLAMA, **CLOUD_ENV}))
    assert [p.name for p in providers] == [PRIMARY, CLOUD]


def test_mock_mode_builds_no_providers() -> None:
    assert build_providers(AISettings.from_env({"MOCK_MODE": "true", **CLOUD_ENV})) == []


def test_cloud_answers_when_ollama_is_down_end_to_end() -> None:
    transport = RoutingTransport(
        {"localhost:11434": ConnectionError("ollama kapalı"), "cloud.example.com": ok(GOOD)}
    )
    settings = AISettings.from_env({**OLLAMA, **CLOUD_ENV})
    reply = KikoReplyComposer(settings, build_providers(settings, transport=transport)).compose(
        ReplyIntent.defend_misconception, transcript=[], student_message="x", variant_key="k"
    )
    assert (reply.text, reply.source, reply.fallback_used) == (GOOD, CLOUD, True)
    assert transport.calls == [
        "http://localhost:11434/v1/chat/completions",
        "https://cloud.example.com/v1/chat/completions",
    ]


def test_build_chat_service_from_env_reaches_port_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOCK_MODE", "true")
    service = build_chat_service()
    assert isinstance(service, SimulationChatService)
    session = SimulationSession(
        session_id="ses_t",
        student_id="stu_ece_8a",
        scenario_id="derin_deniz_baraj_01",
        topic=Topic.sivi_basinci,
        performance_type=PerformanceType.independent,
    )
    turn = service.reply(session, "Başlayalım!")
    assert turn.next_state is SimulationState.depth_probe
    assert "geniş tankın dibine daha çok basınç" in turn.text


def test_build_chat_service_fails_loudly_without_config(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("MOCK_MODE", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(AIConfigError):
        build_chat_service()
