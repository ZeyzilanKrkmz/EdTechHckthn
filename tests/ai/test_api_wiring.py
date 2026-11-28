"""Entegrasyon provası: gerçek FastAPI + Semra'nın gerçek servisleri, HTTP üzerinden.

Zeynep `dependencies.py` içinde fake'leri `build_chat_service()` / `build_evidence_evaluator()`
ile değiştirdiğinde ne olacağını önceden kanıtlar. Zeynep'in dosyasına dokunmaz:
`create_app(backend)` ile backend dışarıdan verilir. Depolama: bellek (DATABASE_URL yok).

İki kip:
- model kapalı (`MOCK_MODE=true`): deterministik yol
- model erişilemez (Ollama kapalı simülasyonu): kapalı porta bağlanır, `DEMO_FALLBACK` ile
  yedek cevap gelir ve akış yine tamamlanır.
"""

from __future__ import annotations

import socket
from dataclasses import replace

import pytest
from app.ai.config import AISettings
from app.ai.evaluator import build_evidence_evaluator
from app.dependencies import build_backend
from app.main import create_app
from app.orchestration.services import KikoBackend
from app.simulation.chat import build_chat_service
from fastapi.testclient import TestClient

ECE = "stu_ece_8a"
SCENARIO = "derin_deniz_baraj_01"
DEMO = [
    "Başlayalım!",
    "Derinlik aynı olduğu için basınç aynı.",
    "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
]


def _closed_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = int(s.getsockname()[1])
    s.close()
    return port


def _client(settings: AISettings, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    base = build_backend()
    backend = KikoBackend(
        replace(
            base.p,
            chat=build_chat_service(settings),
            evaluator=build_evidence_evaluator(settings),
        )
    )
    # raise_server_exceptions=False: istemcinin gerçekte göreceği HTTP yanıtını sına.
    return TestClient(create_app(backend), raise_server_exceptions=False)


MODES = {
    "model_kapali": {"MOCK_MODE": "true"},
    "ollama_erisilemez": {
        "LLM_MODEL": "qwen3:8b",
        "LLM_TIMEOUT_S": "2",
        "DEMO_FALLBACK": "true",
    },
}


@pytest.fixture(params=list(MODES), ids=list(MODES))
def client(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    env = dict(MODES[request.param])
    if request.param == "ollama_erisilemez":
        env["LLM_BASE_URL"] = f"http://127.0.0.1:{_closed_port()}/v1"
    return _client(AISettings.from_env(env), monkeypatch)


def _independent(client: TestClient) -> int:
    twin = client.get(f"/api/twin/{ECE}").json()
    return int(twin["topic_mastery"]["sivi_basinci"]["independent_score"])


def test_full_demo_through_http_with_real_ai_services(client: TestClient) -> None:
    client.post("/api/demo/reset", json={"student_id": ECE})
    assert _independent(client) == 35

    session_id = None
    states = []
    for message in DEMO:
        body = {"student_id": ECE, "scenario_id": SCENARIO, "message": message}
        if session_id:
            body["session_id"] = session_id
        r = client.post("/api/simulation/chat", json=body)
        assert r.status_code == 200, r.text
        data = r.json()
        session_id = data["session_id"]
        states.append(data["state"])
        assert data["reply"]["role"] == "kiko"
        assert data["reply"]["text"]
    assert states == ["depth_probe", "density_transfer", "ready_to_evaluate"]

    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": session_id})
    assert r.status_code == 200, r.text
    evidence = r.json()["evidence"]
    assert evidence["misconception_resolved"] is True
    assert evidence["performance_type"] == "independent"
    assert evidence["student_quote"] in DEMO  # öğretmen birebir öğrenci cümlesini görür
    assert _independent(client) == 70

    dash = client.get("/api/teacher/dashboard", params={"student_id": ECE}).json()
    quotes = [e["student_quote"] for s in dash["students"] for e in s["evidences"]]
    assert evidence["student_quote"] in quotes

    r = client.post("/api/demo/reset", json={"student_id": ECE})
    assert r.status_code == 200, r.text
    assert _independent(client) == 35
    dash = client.get("/api/teacher/dashboard", params={"student_id": ECE}).json()
    assert all(not s["evidences"] for s in dash["students"] if s["student_id"] == ECE)


def test_unreachable_model_is_visible_as_fallback_not_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = {
        "LLM_BASE_URL": f"http://127.0.0.1:{_closed_port()}/v1",
        "LLM_MODEL": "qwen3:8b",
        "LLM_TIMEOUT_S": "2",
    }
    client = _client(AISettings.from_env(env), monkeypatch)
    client.post("/api/demo/reset", json={"student_id": ECE})
    first = client.post(
        "/api/simulation/chat",
        json={"student_id": ECE, "scenario_id": SCENARIO, "message": DEMO[0]},
    ).json()
    # Açılış sabit metin (model çağrılmaz) → yedek sayılmaz.
    assert first["fallback_used"] is False
    second = client.post(
        "/api/simulation/chat",
        json={
            "student_id": ECE,
            "scenario_id": SCENARIO,
            "session_id": first["session_id"],
            "message": "Bence geniş tankta daha çok su var.",
        },
    )
    assert second.status_code == 200, second.text
    assert second.json()["fallback_used"] is True  # arayüz "yedek" rozeti gösterebilir


@pytest.mark.xfail(
    strict=True,
    reason="CROSS_TEAM_REQUEST Zeynep: AIError → DomainError(exc.code) çevirisi yok; bugün 500.",
)
def test_strict_ai_surfaces_model_outage_as_domain_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = {
        "LLM_BASE_URL": f"http://127.0.0.1:{_closed_port()}/v1",
        "LLM_MODEL": "qwen3:8b",
        "LLM_TIMEOUT_S": "2",
        "STRICT_AI": "true",
    }
    client = _client(AISettings.from_env(env), monkeypatch)
    client.post("/api/demo/reset", json={"student_id": ECE})
    first = client.post(
        "/api/simulation/chat",
        json={"student_id": ECE, "scenario_id": SCENARIO, "message": DEMO[0]},
    ).json()
    r = client.post(
        "/api/simulation/chat",
        json={
            "student_id": ECE,
            "scenario_id": SCENARIO,
            "session_id": first["session_id"],
            "message": "Bence geniş tankta daha çok su var.",
        },
    )
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "ai_unavailable"


# ---- Üç referans konuşma (yol haritası S2): aynı başlangıç, farklı öğretim kararı -----------

MOCK = {"MOCK_MODE": "true"}


def _run(client: TestClient, messages: list[str]) -> tuple[dict[str, object], int, str]:
    """Reset → konuşma → değerlendirme. (kanıt, bağımsız skor, öğretmen panelindeki gerekçe)"""
    client.post("/api/demo/reset", json={"student_id": ECE})
    session_id = None
    for message in messages:
        body = {"student_id": ECE, "scenario_id": SCENARIO, "message": message}
        if session_id:
            body["session_id"] = session_id
        r = client.post("/api/simulation/chat", json=body)
        assert r.status_code == 200, r.text
        session_id = r.json()["session_id"]
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": session_id})
    assert r.status_code == 200, r.text
    evidence = r.json()["evidence"]
    dash = client.get("/api/teacher/dashboard", params={"student_id": ECE}).json()
    shown = [e for s in dash["students"] for e in s["evidences"]]
    assert [e["student_quote"] for e in shown] == [evidence["student_quote"]]
    return evidence, _independent(client), shown[0]["ai_reasoning"]


def test_reference_a_independent_success(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(AISettings.from_env(MOCK), monkeypatch)
    evidence, score, card = _run(client, DEMO)
    assert evidence["misconception_resolved"] is True
    assert evidence["performance_type"] == "independent"
    assert score == 70
    assert "ipucusuz kısa bir doğrulama" in card


def test_reference_c_insufficient_or_retracted_never_scores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client(AISettings.from_env(MOCK), monkeypatch)
    for messages in (
        ["Başlayalım!", "Geniş tankta daha çok su var.", "Bilmiyorum."],
        [*DEMO, "Yok aslında geniş olanda daha fazla."],
    ):
        evidence, score, card = _run(client, messages)
        assert evidence["misconception_resolved"] is False
        assert evidence["confidence_delta"] == 0
        assert score == 35
        assert "Kanıt yetersiz" in card
        assert "Sonraki adım:" in card


HINTED = ["Başlayalım!", DEMO[1], "Aynıdır herhalde.", DEMO[2]]


def test_reference_b_hint_today_is_flagged_but_still_raises_independent_score(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bugünkü gerçek davranış (K-020, Zeynep'in izni bekleniyor): görünür kılmak için."""
    client = _client(AISettings.from_env(MOCK), monkeypatch)
    evidence, score, card = _run(client, HINTED)
    assert evidence["teacher_flag"] == "needs_teacher_review"
    assert "ipucu" in card
    assert score == 70  # ← analizin Yol B'si bugün sağlanmıyor; aşağıdaki xfail hedefi


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,  # bugün: /evaluate 422 evidence_rejected (performance_type uyuşmazlığı)
    reason="K-020: backend independent→assisted düşürmeye izin vermiyor (Zeynep). "
    "İzin gelince EVIDENCE_HINT_DOWNGRADE=true ile geçer; bu xfail'i kaldırın.",
)
def test_reference_b_hinted_success_is_assisted_and_keeps_independent_score(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client(AISettings.from_env({**MOCK, "EVIDENCE_HINT_DOWNGRADE": "true"}), monkeypatch)
    evidence, score, card = _run(client, HINTED)
    assert evidence["performance_type"] == "assisted"
    assert evidence["misconception_resolved"] is True
    assert score == 35
    assert "destekli" in card
