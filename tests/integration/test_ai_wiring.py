"""BE-04 (AI half): real Kiko services wired into the API.

Covers Semra's integration requests: real chat/evaluator, AI health, AI error
translation (STRICT_AI) and K-013 (hinted independent task -> assisted evidence).
"""

from __future__ import annotations

import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app.ai.config import AISettings
from app.ai.errors import AIConfigError
from app.main import create_app

ECE = "stu_ece_8a"
SCENARIO = "derin_deniz_baraj_01"
AI_ENV = [
    "MOCK_MODE",
    "DEMO_FALLBACK",
    "STRICT_AI",
    "LLM_BASE_URL",
    "LLM_MODEL",
    "LLM_TIMEOUT_S",
    "EVIDENCE_HINT_DOWNGRADE",
    "EVALUATOR_LLM",
]


@pytest.fixture
def ai_env(monkeypatch: pytest.MonkeyPatch):
    for k in AI_ENV:
        monkeypatch.delenv(k, raising=False)

    def set_env(**kw: str) -> TestClient:
        for k in AI_ENV:  # every call starts from a clean AI env
            monkeypatch.delenv(k, raising=False)
        for k, v in kw.items():
            monkeypatch.setenv(k, v)
        return TestClient(create_app(), raise_server_exceptions=False)

    return set_env


def _serve(handler: type[BaseHTTPRequestHandler]) -> str:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/v1"


def _closed_port() -> str:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return f"http://127.0.0.1:{port}/v1"


class _Garbage(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"this is not json")

    def do_GET(self) -> None:  # noqa: N802  (/models probe)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data": []}')

    def log_message(self, *a: object) -> None:
        pass


class _Hangup(_Garbage):
    """Accepts the connection and closes it without answering: 'model unavailable' on every OS."""

    def do_POST(self) -> None:  # noqa: N802
        self.close_connection = True


class _Slow(_Garbage):
    def do_POST(self) -> None:  # noqa: N802
        time.sleep(2)
        super().do_POST()


def chat(c: TestClient, msg: str, sid: str | None = None):
    body = {"student_id": ECE, "scenario_id": SCENARIO, "message": msg}
    if sid:
        body["session_id"] = sid
    return c.post("/api/simulation/chat", json=body)


# ------------------------------------------------------------------ wiring


def test_real_kiko_is_wired_and_never_states_the_answer(ai_env) -> None:
    c = ai_env(MOCK_MODE="true")
    r = chat(c, "Başlayalım.")
    assert r.status_code == 200
    first = r.json()["reply"]["text"]
    assert first.startswith("Merhaba, ben Kiko!")  # Semra's opening (the old fake never greeted)
    assert r.json()["state"] == "depth_probe"
    sid = r.json()["session_id"]
    for msg in [
        "Derinlik aynı olduğu için basınç aynı.",
        "Kap şekli değil, derinlik ve yoğunluk önemlidir.",
    ]:
        r = chat(c, msg, sid)
    assert r.json()["state"] == "ready_to_evaluate"
    ev = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid}).json()
    assert ev["twin"]["topic_mastery"]["sivi_basinci"]["independent_score"] == 70


def test_missing_ai_settings_fail_at_startup(ai_env) -> None:
    with pytest.raises(AIConfigError):
        ai_env()  # no MOCK_MODE, no LLM_BASE_URL: refuse to start instead of silently faking


# ------------------------------------------------------------------ health


def test_health_ai_component_reflects_real_state(ai_env) -> None:
    assert ai_env(MOCK_MODE="true").get("/api/health").json()["components"]["ai"] == "mock"
    up = ai_env(LLM_BASE_URL=_serve(_Garbage), LLM_MODEL="qwen3:8b")
    assert up.get("/api/health").json()["components"]["ai"] == "ok"
    down = ai_env(LLM_BASE_URL=_closed_port(), LLM_MODEL="qwen3:8b", DEMO_FALLBACK="true")
    h = down.get("/api/health").json()
    assert h["components"]["ai"] == "degraded" and h["status"] == "ok"  # fallback keeps the demo up


def test_health_strict_ai_with_model_down_is_unavailable(ai_env) -> None:
    c = ai_env(LLM_BASE_URL=_closed_port(), LLM_MODEL="qwen3:8b", STRICT_AI="true")
    h = c.get("/api/health").json()
    assert h["components"]["ai"] == "unavailable" and h["status"] == "degraded"


# ------------------------------------------------------------------ errors


@pytest.mark.parametrize(
    "base,status,code",
    [
        ("dead", 503, "ai_unavailable"),
        ("slow", 504, "ai_timeout"),
        ("garbage", 502, "ai_invalid_output"),
    ],
)
def test_strict_ai_errors_map_to_http(ai_env, base: str, status: int, code: str) -> None:
    url = {"dead": _serve(_Hangup), "slow": _serve(_Slow), "garbage": _serve(_Garbage)}[base]
    c = ai_env(LLM_BASE_URL=url, LLM_MODEL="qwen3:8b", LLM_TIMEOUT_S="1", STRICT_AI="true")
    sid = chat(c, "Başlayalım.").json()["session_id"]  # opening is a fixed text, no model call
    r = chat(c, "Galiba suyun yüksekliği önemli ama emin değilim.", sid)
    assert r.status_code == status, r.text
    body = r.json()["error"]
    assert body["code"] == code and body["request_id"] == r.headers["X-Request-ID"]
    assert "emin değilim" not in body["message"]  # never echo student text


def test_demo_fallback_keeps_the_student_in_the_task(ai_env) -> None:
    c = ai_env(LLM_BASE_URL=_closed_port(), LLM_MODEL="qwen3:8b", LLM_TIMEOUT_S="1")
    sid = chat(c, "Başlayalım.").json()["session_id"]
    r = chat(c, "Galiba suyun yüksekliği önemli ama emin değilim.", sid)
    assert r.status_code == 200 and r.json()["fallback_used"] is True


# ------------------------------------------------------------------ K-013


def _hinted_session(c: TestClient) -> str:
    sid = chat(c, "Başlayalım.").json()["session_id"]
    chat(c, "Derinlik aynı olduğu için basınç aynı.", sid)
    chat(c, "Hmm emin değilim.", sid)  # Kiko gives a density hint
    r = chat(c, "Tuzlu su daha yoğun olduğu için dipteki basınç artar.", sid)
    assert r.json()["state"] == "ready_to_evaluate"
    return sid


def test_k013_hinted_task_becomes_assisted_and_keeps_independent_score(ai_env) -> None:
    c = ai_env(MOCK_MODE="true", EVIDENCE_HINT_DOWNGRADE="true")
    sid = _hinted_session(c)
    r = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 200, r.text  # was 422 evidence_rejected before K-013
    ev, sivi = r.json()["evidence"], r.json()["twin"]["topic_mastery"]["sivi_basinci"]
    assert ev["performance_type"] == "assisted" and ev["misconception_resolved"] is True
    assert sivi["independent_score"] == 35  # assisted never raises the independent score
    assert sivi["active_misconceptions"] == ["sivi_basinci_kap_sekline_baglidir"]
    assert sivi["assisted_score"] == 100  # 70 + 35, capped


def test_k013_unhinted_task_stays_independent(ai_env) -> None:
    c = ai_env(MOCK_MODE="true", EVIDENCE_HINT_DOWNGRADE="true")
    sid = chat(c, "Başlayalım.").json()["session_id"]
    chat(c, "Derinlik aynı olduğu için basınç aynı.", sid)
    chat(c, "Kap şekli değil, derinlik ve yoğunluk önemlidir.", sid)
    ev = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid}).json()
    assert ev["evidence"]["performance_type"] == "independent"
    assert ev["twin"]["topic_mastery"]["sivi_basinci"]["independent_score"] == 70


def test_upgrade_assisted_to_independent_is_still_rejected(client_with_fixed_evaluator) -> None:
    c, sid = client_with_fixed_evaluator
    r = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 422 and "performance_type" in r.json()["error"]["message"]


@pytest.fixture
def client_with_fixed_evaluator(ai_env):
    """Assisted scenario + an evaluator that claims 'independent' (an upgrade)."""
    from app.dependencies import build_backend
    from app.models import LearningEvidence
    from app.orchestration.ports import EvaluationResult

    class Upgrader:
        def evaluate(self, session):
            return EvaluationResult(
                LearningEvidence(
                    evidence_id="ev_x",
                    student_id=session.student_id,
                    topic=session.topic,
                    scenario_id=session.scenario_id,
                    performance_type="independent",
                    misconception_resolved=True,
                    resolved_tag="sivi_basinci_kap_sekline_baglidir",
                    confidence_delta=35,
                    student_quote="Derinlik aynı olduğu için basınç aynı.",
                    ai_reasoning="x",
                    teacher_flag="ready_for_gaz_basinci",
                ),
                fallback_used=False,
            )

    ai_env(MOCK_MODE="true")
    backend = build_backend()
    backend.p.evaluator = Upgrader()
    c = TestClient(create_app(backend), raise_server_exceptions=False)
    body = {"student_id": ECE, "scenario_id": "derin_deniz_destekli_01", "message": "Başlayalım."}
    sid = c.post("/api/simulation/chat", json=body).json()["session_id"]
    c.post(
        "/api/simulation/chat",
        json=body | {"session_id": sid, "message": "Derinlik aynı olduğu için basınç aynı."},
    )
    return c, sid


def test_settings_from_compose_defaults_are_valid() -> None:
    s = AISettings.from_env(
        {
            "LLM_BASE_URL": "http://host.docker.internal:11434/v1",
            "LLM_MODEL": "qwen3:8b",
            "LLM_EXTRA_BODY": '{"reasoning_effort":"none"}',
            "LLM_TIMEOUT_S": "12",
            "MOCK_MODE": "false",
            "DEMO_FALLBACK": "true",
            "STRICT_AI": "false",
            "EVALUATOR_LLM": "false",
            "EVIDENCE_HINT_DOWNGRADE": "true",
        }
    )
    assert (
        s.deterministic_fallback_allowed and s.evidence_hint_downgrade and s.cloud_fallback is None
    )
