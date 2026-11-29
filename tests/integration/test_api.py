"""ZEYNEP-BE-02: every locked endpoint has success, 404 and 422 coverage."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import (
    DemoResetResponse,
    ErrorResponse,
    HealthResponse,
    RecommendResponse,
    SimulationChatResponse,
    SimulationEvaluateResponse,
    StudentTwin,
    TeacherDashboardResponse,
)

FIXTURES = Path(__file__).resolve().parents[2] / "packages" / "contracts" / "fixtures"
ECE = "stu_ece_8a"
SCENARIO = "derin_deniz_baraj_01"  # independent (server-defined)
ASSISTED_SCENARIO = "derin_deniz_destekli_01"


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(), raise_server_exceptions=False)


def assert_error(resp, status: int, code: str) -> ErrorResponse:
    assert resp.status_code == status, resp.text
    err = ErrorResponse.model_validate(resp.json())
    assert err.error.code.value == code
    assert err.error.request_id == resp.headers["X-Request-ID"]
    return err


def chat(client: TestClient, message: str, session_id: str | None = None, **kw):
    body = {"student_id": ECE, "scenario_id": SCENARIO, "message": message} | kw
    if session_id:
        body["session_id"] = session_id
    return client.post("/api/simulation/chat", json=body)


def run_successful_dialogue(client: TestClient, scenario_id: str = SCENARIO) -> str:
    r1 = chat(client, "Geniş kaptaki su daha çok bastırır.", scenario_id=scenario_id)
    sid = r1.json()["session_id"]
    chat(client, "Aslında derinlik aynı olduğu için basınç aynı.", sid, scenario_id=scenario_id)
    r3 = chat(
        client, "Kap şekli değil, derinlik ve yoğunluk önemlidir.", sid, scenario_id=scenario_id
    )
    assert r3.json()["state"] == "ready_to_evaluate"
    return sid


# --------------------------------------------------------------------- health


def test_health_success(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = HealthResponse.model_validate(r.json())
    assert body.status == "ok"
    assert body.components["database"].value == "mock"


def test_unknown_route_404(client: TestClient) -> None:
    assert_error(client.get("/api/healthz"), 404, "not_found")


def test_wrong_method_405(client: TestClient) -> None:
    r = client.post("/api/health")
    assert r.status_code == 405
    ErrorResponse.model_validate(r.json())


# ----------------------------------------------------------------------- twin


def test_twin_success(client: TestClient) -> None:
    r = client.get(f"/api/twin/{ECE}")
    assert r.status_code == 200
    twin = StudentTwin.model_validate(r.json())
    assert twin.topic_mastery["sivi_basinci"].independent_score == 35


def test_twin_404(client: TestClient) -> None:
    assert_error(client.get("/api/twin/stu_yok"), 404, "not_found")


def test_twin_422(client: TestClient) -> None:
    err = assert_error(client.get("/api/twin/ECE"), 422, "validation_error")
    assert err.error.details


# ------------------------------------------------------------------ recommend


def test_recommend_success(client: TestClient) -> None:
    r = client.post("/api/recommend", json={"student_id": ECE, "topic": "sivi_basinci"})
    assert r.status_code == 200
    body = RecommendResponse.model_validate(r.json())
    assert body.recommendations
    assert all(rec.content.topic.value == "sivi_basinci" for rec in body.recommendations)
    assert all(rec.why and rec.matched_signals for rec in body.recommendations)


def test_recommend_404(client: TestClient) -> None:
    r = client.post("/api/recommend", json={"student_id": "stu_yok", "topic": "sivi_basinci"})
    assert_error(r, 404, "not_found")


@pytest.mark.parametrize(
    "body",
    [
        {"student_id": ECE, "topic": "isi"},
        {"student_id": ECE, "topic": "sivi_basinci", "limit": 0},
        {"student_id": ECE, "topic": "sivi_basinci", "extra": 1},
        {"topic": "sivi_basinci"},
    ],
)
def test_recommend_422(client: TestClient, body: dict) -> None:
    assert_error(client.post("/api/recommend", json=body), 422, "validation_error")


# ----------------------------------------------------------- simulation/chat


def test_chat_success_new_session(client: TestClient) -> None:
    r = chat(client, "Geniş kaptaki su daha çok bastırır.")
    assert r.status_code == 200
    body = SimulationChatResponse.model_validate(r.json())
    assert body.session_id.startswith("ses_")
    assert body.reply.role.value == "kiko"
    assert body.turn_index == 1
    assert body.performance_type.value == "independent"  # from the scenario, not the client


def test_chat_continues_session(client: TestClient) -> None:
    sid = chat(client, "Geniş kap daha çok bastırır.").json()["session_id"]
    r = chat(client, "Derinlik aynı olduğu için basınç aynı.", sid)
    assert r.json()["session_id"] == sid
    assert r.json()["turn_index"] == 2
    assert r.json()["state"] == "density_transfer"


@pytest.mark.parametrize(
    "kw",
    [
        {"session_id": "ses_yok"},
        {"scenario_id": "bilinmeyen_senaryo"},
        {"student_id": "stu_yok"},
    ],
)
def test_chat_404(client: TestClient, kw: dict) -> None:
    body = {"student_id": ECE, "scenario_id": SCENARIO, "message": "merhaba"} | kw
    assert_error(client.post("/api/simulation/chat", json=body), 404, "not_found")


def test_chat_session_scenario_conflict_409(client: TestClient) -> None:
    sid = chat(client, "merhaba").json()["session_id"]
    body = {"student_id": ECE, "scenario_id": "baska_senaryo", "session_id": sid, "message": "x"}
    assert_error(client.post("/api/simulation/chat", json=body), 409, "conflict")


@pytest.mark.parametrize(
    "kw",
    [
        {"message": ""},
        {"message": "x" * 1001},
        {"performance_type": "guided"},
        {"session_id": "not-a-session"},
        {"unexpected": True},
    ],
)
def test_chat_422(client: TestClient, kw: dict) -> None:
    body = {"student_id": ECE, "scenario_id": SCENARIO, "message": "merhaba"} | kw
    assert_error(client.post("/api/simulation/chat", json=body), 422, "validation_error")


def test_validation_error_does_not_echo_student_text(client: TestClient) -> None:
    secret_text = "GIZLI_OGRENCI_METNI " * 60
    r = client.post(
        "/api/simulation/chat",
        json={"student_id": ECE, "scenario_id": SCENARIO, "message": secret_text},
    )
    assert r.status_code == 422
    assert "GIZLI_OGRENCI_METNI" not in r.text


# ------------------------------------------------------- simulation/evaluate


def test_evaluate_success_updates_twin(client: TestClient) -> None:
    sid = run_successful_dialogue(client)
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 200, r.text
    body = SimulationEvaluateResponse.model_validate(r.json())
    assert body.duplicate is False
    # Which sentence is quoted is the evaluator's choice; it must be the student's own words.
    said = [
        "Aslında derinlik aynı olduğu için basınç aynı.",
        "Kap şekli değil, derinlik ve yoğunluk önemlidir.",
    ]
    assert any(body.evidence.student_quote in s for s in said)
    assert len(body.evidence.student_quote) >= 8
    sivi = body.twin.topic_mastery["sivi_basinci"]
    assert sivi.independent_score == 70
    assert sivi.active_misconceptions == []
    assert sivi.status.value == "mastered"


def test_evaluate_twin_matches_after_demo_fixture(client: TestClient) -> None:
    sid = run_successful_dialogue(client)
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    fixture = json.loads((FIXTURES / "student_twin.after_demo.json").read_text(encoding="utf-8"))
    assert r.json()["twin"] == fixture
    assert r.json()["twin"]["kiko_state"]["energy_level"] == 80


def test_unresolved_attempt_gives_small_energy_reward(client: TestClient) -> None:
    sid = chat(client, "Geniş kap daha çok bastırır.").json()["session_id"]
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    twin = r.json()["twin"]
    assert twin["kiko_state"]["energy_level"] == 67
    assert twin["kiko_state"]["mood"] == "concerned"
    assert twin["topic_mastery"]["sivi_basinci"]["independent_score"] == 35


def test_evaluate_is_idempotent(client: TestClient) -> None:
    sid = run_successful_dialogue(client)
    payload = {"student_id": ECE, "session_id": sid}
    first = client.post("/api/simulation/evaluate", json=payload).json()
    second = client.post("/api/simulation/evaluate", json=payload).json()
    assert second["duplicate"] is True
    assert second["evidence"] == first["evidence"]
    assert second["twin"]["topic_mastery"]["sivi_basinci"]["independent_score"] == 70


def test_assisted_does_not_raise_independent_score(client: TestClient) -> None:
    sid = run_successful_dialogue(client, scenario_id=ASSISTED_SCENARIO)
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    sivi = r.json()["twin"]["topic_mastery"]["sivi_basinci"]
    assert sivi["independent_score"] == 35
    assert sivi["active_misconceptions"] == ["sivi_basinci_kap_sekline_baglidir"]


def test_evaluate_404(client: TestClient) -> None:
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": "ses_yok"})
    assert_error(r, 404, "not_found")


def test_evaluate_404_other_students_session(client: TestClient) -> None:
    sid = chat(client, "merhaba").json()["session_id"]
    r = client.post("/api/simulation/evaluate", json={"student_id": "stu_baska", "session_id": sid})
    assert_error(r, 404, "not_found")


@pytest.mark.parametrize(
    "body",
    [{"student_id": ECE}, {"student_id": ECE, "session_id": "x"}, {"session_id": "ses_a1"}],
)
def test_evaluate_422(client: TestClient, body: dict) -> None:
    assert_error(client.post("/api/simulation/evaluate", json=body), 422, "validation_error")


# ------------------------------------------------------------------ teacher


def test_dashboard_success_empty_then_evidence(client: TestClient) -> None:
    r = client.get("/api/teacher/dashboard")
    assert r.status_code == 200
    body = TeacherDashboardResponse.model_validate(r.json())
    assert body.ai_disclaimer
    assert body.students[0].evidences == []

    sid = run_successful_dialogue(client)
    client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    body = TeacherDashboardResponse.model_validate(
        client.get("/api/teacher/dashboard", params={"student_id": ECE}).json()
    )
    ev = body.students[0].evidences[0]
    assert ev.student_quote and ev.ai_reasoning


def test_dashboard_404(client: TestClient) -> None:
    r = client.get("/api/teacher/dashboard", params={"student_id": "stu_yok"})
    assert_error(r, 404, "not_found")


def test_dashboard_422(client: TestClient) -> None:
    r = client.get("/api/teacher/dashboard", params={"student_id": "ECE"})
    assert_error(r, 422, "validation_error")


# --------------------------------------------------------------------- demo


def test_reset_success_restores_initial_state(client: TestClient) -> None:
    sid = run_successful_dialogue(client)
    client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    r = client.post("/api/demo/reset")
    assert r.status_code == 200
    body = DemoResetResponse.model_validate(r.json())
    assert body.independent_score == 35
    assert body.evidence_count == 0
    twin = client.get(f"/api/twin/{ECE}").json()
    assert twin["topic_mastery"]["sivi_basinci"]["active_misconceptions"] == [
        "sivi_basinci_kap_sekline_baglidir"
    ]


def test_reset_404(client: TestClient) -> None:
    assert_error(client.post("/api/demo/reset", params={"student_id": "stu_yok"}), 404, "not_found")


def test_reset_422(client: TestClient) -> None:
    r = client.post("/api/demo/reset", params={"student_id": "bad id"})
    assert_error(r, 422, "validation_error")


# ------------------------------------------------------------ cross-cutting


def test_request_id_is_propagated(client: TestClient) -> None:
    r = client.get("/api/health", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"
    r = client.get("/api/health", headers={"X-Request-ID": "bad id with spaces"})
    assert r.headers["X-Request-ID"].startswith("req_")


def test_cors_allow_list(client: TestClient) -> None:
    ok = client.options(
        "/api/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options(
        "/api/health",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in bad.headers


def test_cors_wildcard_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "*")
    c = TestClient(create_app())
    r = c.options(
        "/api/health",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in r.headers


def test_internal_error_hides_details(client: TestClient) -> None:
    def boom(*_a, **_k):
        raise RuntimeError("db password=hunter2")

    client.app.state.backend.get_twin = boom
    err = assert_error(client.get(f"/api/twin/{ECE}"), 500, "internal_error")
    assert "hunter2" not in err.error.message


def test_access_log_has_no_student_text(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="kiko.api"):
        chat(client, "OGRENCI_OZEL_CUMLESI derinlik")
    assert caplog.records
    assert all("OGRENCI_OZEL_CUMLESI" not in rec.getMessage() for rec in caplog.records)


def test_openapi_and_docs_available(client: TestClient) -> None:
    spec = client.get("/api/openapi.json").json()
    paths = set(spec["paths"])
    assert {
        "/api/health",
        "/api/twin/{studentId}",
        "/api/recommend",
        "/api/simulation/chat",
        "/api/simulation/evaluate",
        "/api/teacher/dashboard",
        "/api/demo/reset",
    } <= paths
    assert client.get("/api/docs").status_code == 200


def test_transcript_hash_is_stable_and_content_sensitive() -> None:
    from app.models import ChatMessage, ChatRole
    from app.orchestration.ports import transcript_hash

    a = [ChatMessage(role=ChatRole.student, text="Derinlik önemli.")]
    b = [ChatMessage(role=ChatRole.student, text="Derinlik önemli.")]
    c = [ChatMessage(role=ChatRole.student, text="Derinlik önemli!")]
    assert transcript_hash(a) == transcript_hash(b)
    assert transcript_hash(a) != transcript_hash(c)
    assert len(transcript_hash(a)) == 64


# ------------------------------------------------- untrusted evaluator output


class _FixedEvaluator:
    """Misbehaving evaluator: always returns the same id and a chosen quote."""

    def __init__(self, quote: str) -> None:
        self.quote = quote

    def evaluate(self, session):
        from app.models import LearningEvidence
        from app.orchestration.ports import EvaluationResult

        ev = LearningEvidence(
            evidence_id="ev_9021",
            student_id=session.student_id,
            topic=session.topic,
            scenario_id=session.scenario_id,
            performance_type=session.performance_type,
            misconception_resolved=True,
            resolved_tag="sivi_basinci_kap_sekline_baglidir",
            confidence_delta=35,
            student_quote=self.quote,
            ai_reasoning="test",
            teacher_flag="ready_for_gaz_basinci",
        )
        return EvaluationResult(evidence=ev, fallback_used=False)


def _client_with_evaluator(evaluator) -> TestClient:
    from app.dependencies import build_backend

    backend = build_backend()
    backend.p.evaluator = evaluator
    return TestClient(create_app(backend), raise_server_exceptions=False)


def test_backend_assigns_evidence_id_not_model() -> None:
    c = _client_with_evaluator(_FixedEvaluator("Kap şekli değil, derinlik ve yoğunluk önemlidir."))
    ids = set()
    for _ in range(2):
        sid = run_successful_dialogue(c)
        ev = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid}).json()
        assert ev["evidence"]["evidence_id"] == "ev_" + sid.removeprefix("ses_")
        ids.add(ev["evidence"]["evidence_id"])
    assert len(ids) == 2
    dash = c.get("/api/teacher/dashboard", params={"student_id": ECE}).json()
    assert len(dash["students"][0]["evidences"]) == 2


def test_too_short_quote_rejected() -> None:
    c = _client_with_evaluator(_FixedEvaluator("aynı"))  # appears in transcript, but meaningless
    sid = run_successful_dialogue(c)
    r = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert_error(r, 422, "evidence_rejected")
    twin = c.get(f"/api/twin/{ECE}").json()
    assert twin["topic_mastery"]["sivi_basinci"]["independent_score"] == 35


def test_hallucinated_quote_rejected() -> None:
    c = _client_with_evaluator(_FixedEvaluator("Basınç derinlikle doğru orantılıdır."))
    sid = run_successful_dialogue(c)
    r = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert_error(r, 422, "evidence_rejected")


def test_chat_on_completed_session_conflict(client: TestClient) -> None:
    sid = run_successful_dialogue(client)
    client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert_error(chat(client, "Bir şey daha", sid), 409, "conflict")


def test_concurrent_evaluate_loser_reports_duplicate(client: TestClient) -> None:
    store = client.app.state.backend.p.evidence
    original = store.record_with_twin

    def racing(session_id, transcript_hash, evidence, twin):
        original(session_id, transcript_hash, evidence, twin)  # the other request wins
        return False

    store.record_with_twin = racing
    sid = run_successful_dialogue(client)
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 200
    assert r.json()["duplicate"] is True


# ------------------------------------------------ optimistic concurrency (409)


def _stale_n_times(client: TestClient, n: int) -> list[int]:
    from app.orchestration.ports import StaleTwinError

    store = client.app.state.backend.p.evidence
    original = store.record_with_twin
    calls = [0]

    def flaky(*args):
        calls[0] += 1
        if calls[0] <= n:
            raise StaleTwinError()
        return original(*args)

    store.record_with_twin = flaky
    return calls


def test_stale_twin_is_retried_internally(client: TestClient) -> None:
    calls = _stale_n_times(client, 1)
    sid = run_successful_dialogue(client)
    r = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 200
    assert calls[0] == 2
    assert r.json()["twin"]["topic_mastery"]["sivi_basinci"]["independent_score"] == 70


def test_persistently_stale_returns_409_and_client_can_retry(client: TestClient) -> None:
    calls = _stale_n_times(client, 3)  # all internal retries fail
    sid = run_successful_dialogue(client)
    payload = {"student_id": ECE, "session_id": sid}
    assert_error(client.post("/api/simulation/evaluate", json=payload), 409, "conflict")
    assert (
        client.get(f"/api/twin/{ECE}").json()["topic_mastery"]["sivi_basinci"]["independent_score"]
        == 35
    )
    retry = client.post("/api/simulation/evaluate", json=payload)  # client retry
    assert retry.status_code == 200
    assert retry.json()["duplicate"] is False
    assert retry.json()["twin"]["topic_mastery"]["sivi_basinci"]["independent_score"] == 70
    assert calls[0] == 4


# ------------------------------------------- server-authoritative performance_type


def test_client_cannot_upgrade_assisted_task_to_independent(client: TestClient) -> None:
    r = chat(client, "merhaba", scenario_id=ASSISTED_SCENARIO, performance_type="independent")
    assert_error(r, 409, "conflict")


def test_client_can_only_downgrade_mid_session(client: TestClient) -> None:
    """K-026 b: help used -> assisted (allowed); back to independent -> 409."""
    sid = chat(client, "merhaba").json()["session_id"]
    down = chat(client, "devam", sid, performance_type="assisted")
    assert down.status_code == 200 and down.json()["performance_type"] == "assisted"
    assert_error(chat(client, "tekrar", sid, performance_type="independent"), 409, "conflict")


def test_matching_claim_is_accepted(client: TestClient) -> None:
    r = chat(client, "merhaba", performance_type="independent")
    assert r.status_code == 200
    assert r.json()["performance_type"] == "independent"
