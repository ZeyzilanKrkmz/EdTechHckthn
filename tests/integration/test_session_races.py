"""Chat/evaluate races on one session and the container healthcheck.

Before: evaluate could record evidence for transcript T1 while a chat appended
T2; the session save then failed (409), evidence existed but the session never
became `completed`, so the student could keep chatting on a frozen task.
"""

from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

from app import healthcheck
from app.dependencies import build_backend
from app.main import create_app
from app.models import SimulationState
from app.orchestration.ports import transcript_hash

ECE = "stu_ece_8a"
SCENARIO = "derin_deniz_baraj_01"
WAIT = 5.0


def _chat(c: TestClient, message: str, sid: str | None = None):
    body = {"student_id": ECE, "scenario_id": SCENARIO, "message": message}
    if sid:
        body["session_id"] = sid
    return c.post("/api/simulation/chat", json=body)


def _evaluate(c: TestClient, sid: str):
    return c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})


def _ready_session(c: TestClient) -> str:
    sid = _chat(c, "Geniş kaptaki su daha çok bastırır.").json()["session_id"]
    _chat(c, "Aslında derinlik aynı olduğu için basınç aynı.", sid)
    r = _chat(c, "Kap şekli değil, derinlik ve yoğunluk önemlidir.", sid)
    assert r.json()["state"] == "ready_to_evaluate"
    return sid


class _Gate:
    """Wraps a port method so it blocks until released (to force an interleaving)."""

    def __init__(self, fn) -> None:
        self.fn = fn
        self.entered = threading.Event()
        self.release = threading.Event()

    def __call__(self, *args, **kwargs):
        self.entered.set()
        assert self.release.wait(WAIT)
        return self.fn(*args, **kwargs)


def _run(fn, out: dict, key: str) -> threading.Thread:
    t = threading.Thread(target=lambda: out.__setitem__(key, fn()))
    t.start()
    return t


@pytest.fixture
def setup():
    backend = build_backend()
    return backend, TestClient(create_app(backend), raise_server_exceptions=False)


def _assert_consistent(backend, sid: str) -> None:
    session = backend.p.sessions.get(sid)
    evidence = backend.p.evidence.get_for_session(sid)
    assert session.state is SimulationState.completed
    assert evidence is not None
    # The stored transcript is exactly the one the evidence was computed from.
    assert any(transcript_hash(session.transcript) == h for (s, h) in
               getattr(backend.p.evidence, "_s").evidence if s == sid)


def test_evaluate_waits_for_inflight_chat(setup) -> None:
    backend, c = setup
    sid = _ready_session(c)
    gate = _Gate(backend.p.chat.reply)
    backend.p.chat.reply = gate
    out: dict = {}

    t_chat = _run(lambda: _chat(c, "Bir de şunu sorayım.", sid), out, "chat")
    assert gate.entered.wait(WAIT)
    t_eval = _run(lambda: _evaluate(c, sid), out, "eval")
    t_eval.join(0.3)
    assert t_eval.is_alive(), "evaluate must not run while a chat turn is in flight"

    gate.release.set()
    t_chat.join(WAIT)
    t_eval.join(WAIT)
    assert out["chat"].status_code == 200
    assert out["eval"].status_code in (200, 422), out["eval"].text  # never 409/500
    if out["eval"].status_code == 200:
        _assert_consistent(backend, sid)
        assert _chat(c, "Son bir şey", sid).status_code == 409


def test_chat_during_evaluate_gets_409_and_session_completes(setup) -> None:
    backend, c = setup
    sid = _ready_session(c)
    gate = _Gate(backend.p.evaluator.evaluate)
    backend.p.evaluator.evaluate = gate
    out: dict = {}

    t_eval = _run(lambda: _evaluate(c, sid), out, "eval")
    assert gate.entered.wait(WAIT)
    t_chat = _run(lambda: _chat(c, "Bir şey daha", sid), out, "chat")
    t_chat.join(0.3)
    assert t_chat.is_alive(), "chat must wait for the running evaluate"

    gate.release.set()
    t_eval.join(WAIT)
    t_chat.join(WAIT)
    assert out["eval"].status_code == 200, out["eval"].text
    assert out["eval"].json()["duplicate"] is False
    assert out["chat"].status_code == 409
    _assert_consistent(backend, sid)


def test_evidence_without_completed_state_is_healed(setup) -> None:
    """Evidence written but the `completed` save was lost (crash, other process)."""
    backend, c = setup
    sid = _ready_session(c)
    assert _evaluate(c, sid).status_code == 200
    store = getattr(backend.p.sessions, "_s")
    store.sessions[sid].state = SimulationState.ready_to_evaluate  # simulate lost save

    assert _chat(c, "Devam edebilir miyim?", sid).status_code == 409
    assert backend.p.sessions.get(sid).state is SimulationState.completed


def test_duplicate_evaluate_heals_completed_state(setup) -> None:
    backend, c = setup
    sid = _ready_session(c)
    assert _evaluate(c, sid).status_code == 200
    getattr(backend.p.sessions, "_s").sessions[sid].state = SimulationState.ready_to_evaluate

    r = _evaluate(c, sid)
    assert r.status_code == 200 and r.json()["duplicate"] is True
    assert backend.p.sessions.get(sid).state is SimulationState.completed


def test_other_sessions_are_not_blocked(setup) -> None:
    backend, c = setup
    sid_a = _ready_session(c)
    sid_b = None
    # Find a second session that does not share sid_a's lock stripe.
    while sid_b is None or backend._lock_for(sid_b) is backend._lock_for(sid_a):
        sid_b = _chat(c, "Geniş kaptaki su daha çok bastırır.").json()["session_id"]
    gate = _Gate(backend.p.evaluator.evaluate)
    backend.p.evaluator.evaluate = gate
    out: dict = {}
    t_eval = _run(lambda: _evaluate(c, sid_a), out, "eval")
    assert gate.entered.wait(WAIT)
    try:
        assert _chat(c, "Aslında derinlik aynı olduğu için basınç aynı.", sid_b).status_code == 200
    finally:
        gate.release.set()
        t_eval.join(WAIT)


# ------------------------------------------------------------ container health


@pytest.mark.parametrize(
    ("database", "ai", "healthy"),
    [
        ("ok", "ok", True),
        ("mock", "mock", True),
        ("ok", "unavailable", True),  # AI down: fallback keeps the demo running
        ("ok", "degraded", True),
        ("unavailable", "ok", False),  # DB down: container is not usable
    ],
)
def test_healthcheck_depends_on_database_not_ai(database, ai, healthy) -> None:
    body = {"status": "x", "components": {"api": "ok", "database": database, "ai": ai}}
    assert healthcheck.is_healthy(body) is healthy


def test_healthcheck_rejects_malformed_body() -> None:
    assert healthcheck.is_healthy({}) is False
    assert healthcheck.is_healthy({"components": {"api": "ok"}}) is False


def test_healthcheck_unreachable_api_is_unhealthy() -> None:
    assert healthcheck.main("http://127.0.0.1:9/api/health", timeout=0.5) == 1


def test_real_health_body_with_db_down_is_unhealthy(setup) -> None:
    from app.models import ComponentHealth
    from app.orchestration.ai_health import StaticHealth

    backend, c = setup
    assert healthcheck.is_healthy(c.get("/api/health").json()) is True
    backend.p.db_health = StaticHealth(ComponentHealth.unavailable)
    r = c.get("/api/health")
    assert r.status_code == 200  # the endpoint still answers for the UI
    assert healthcheck.is_healthy(r.json()) is False
