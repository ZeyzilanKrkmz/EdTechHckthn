"""Y6.3 / K-027 b: a repeated scenario adds nothing to the score and goes to the teacher.

Uses the real Kiko services in MOCK_MODE (tests/conftest.py), as the demo does.
Yol A = independent completion; Yol B = hint in the density step -> assisted evidence (K-013).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import SimulationEvaluateRequest
from app.orchestration.ports import StaleTwinError

ECE = "stu_ece_8a"
SCENARIO = "derin_deniz_baraj_01"
# Same sentences as Semra's reference runs (tests/ai/test_api_wiring.py: DEMO, HINTED).
DEPTH = "Derinlik aynı olduğu için basınç aynı."
DENSITY = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."
HINT_TRIGGER = "Aynıdır herhalde."


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(), raise_server_exceptions=False)


def dialogue(c: TestClient, hint: bool = False) -> str:
    body = {"student_id": ECE, "scenario_id": SCENARIO}
    sid = c.post("/api/simulation/chat", json=body | {"message": "Başlayalım!"}).json()[
        "session_id"
    ]
    msgs = [DEPTH, HINT_TRIGGER, DENSITY] if hint else [DEPTH, DENSITY]
    for m in msgs:
        r = c.post("/api/simulation/chat", json=body | {"session_id": sid, "message": m})
        assert r.status_code == 200, r.text
    assert r.json()["state"] == "ready_to_evaluate"
    return sid


def evaluate(c: TestClient, sid: str) -> dict:
    r = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 200, r.text
    return r.json()


def sivi(body: dict) -> dict:
    return body["twin"]["topic_mastery"]["sivi_basinci"]


def test_path_a_twice_stays_at_70_and_second_needs_review(client: TestClient) -> None:
    first = evaluate(client, dialogue(client))
    assert first["evidence"]["confidence_delta"] == 35 and sivi(first)["independent_score"] == 70
    energy = first["twin"]["kiko_state"]["energy_level"]

    second = evaluate(client, dialogue(client))
    ev = second["evidence"]
    assert ev["performance_type"] == "independent"
    assert ev["confidence_delta"] == 0 and ev["teacher_flag"] == "needs_teacher_review"
    assert "daha önce kaydedildi" in ev["ai_reasoning"]
    assert sivi(second)["independent_score"] == 70 and sivi(second)["status"] == "mastered"
    assert second["twin"]["kiko_state"]["energy_level"] == energy + 5  # effort reward only
    dash = client.get("/api/teacher/dashboard", params={"student_id": ECE}).json()
    assert [e["confidence_delta"] for e in dash["students"][0]["evidences"]] == [35, 0]


def test_path_b_then_a_keeps_independent_35(client: TestClient) -> None:
    b = evaluate(client, dialogue(client, hint=True))
    assert b["evidence"]["performance_type"] == "assisted"
    assert sivi(b)["independent_score"] == 35

    a = evaluate(client, dialogue(client))
    assert a["evidence"]["confidence_delta"] == 0
    assert a["evidence"]["teacher_flag"] == "needs_teacher_review"
    m = sivi(a)
    assert m["independent_score"] == 35
    assert m["assisted_score"] == sivi(b)["assisted_score"]
    assert m["active_misconceptions"] == ["sivi_basinci_kap_sekline_baglidir"]  # unreviewed repeat


def test_after_demo_reset_the_first_session_counts_again(client: TestClient) -> None:
    evaluate(client, dialogue(client))
    client.post("/api/demo/reset", json={"student_id": ECE})
    again = evaluate(client, dialogue(client))
    assert again["evidence"]["confidence_delta"] == 35 and sivi(again)["independent_score"] == 70


def test_same_session_evaluated_twice_is_still_a_duplicate_not_a_repeat(client: TestClient) -> None:
    sid = dialogue(client)
    evaluate(client, sid)
    dup = evaluate(client, sid)
    assert dup["duplicate"] is True and dup["evidence"]["confidence_delta"] == 35


def test_concurrent_first_evidence_is_seen_on_retry(client: TestClient) -> None:
    """Session A hits a stale twin because session B was recorded meanwhile: A becomes a repeat."""
    backend = client.app.state.backend
    store = backend.p.evidence
    original = store.record_with_twin
    sid_a, sid_b = dialogue(client), dialogue(client)
    calls = {"n": 0}

    def racing(session_id, transcript_hash, evidence, twin):
        calls["n"] += 1
        if calls["n"] == 1:  # A's first attempt: B wins the race first
            store.record_with_twin = original
            backend._evaluate(SimulationEvaluateRequest(student_id=ECE, session_id=sid_b))
            store.record_with_twin = racing
            raise StaleTwinError()
        return original(session_id, transcript_hash, evidence, twin)

    store.record_with_twin = racing
    a = evaluate(client, sid_a)
    assert a["evidence"]["confidence_delta"] == 0
    assert sivi(a)["independent_score"] == 70  # B's +35 only, not +70
