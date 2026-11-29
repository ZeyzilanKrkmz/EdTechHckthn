"""K-030: öğretmen paneli AI uçları (sınıf analizi, asistan, oturum özeti).

Gerçek Kiko servisleri MOCK_MODE'da (tests/conftest.py), bellek deposu. Kabul (Semra'nın
CROSS_TEAM_REQUEST'i): reset → Ece "yanılgısı süren"; Yol A sonrası "ipucusuz çözen"; asistan
"Ece ne öğrendi?" sorusuna her cümlesi atıflı cevap; MOCK'ta şablon cevap.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

ECE = "stu_ece_8a"
CLASS = "cls_8a"
SCENARIO = "derin_deniz_baraj_01"
DEPTH = "Derinlik aynı olduğu için basınç aynı."
DENSITY = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."


@pytest.fixture
def client() -> TestClient:
    c = TestClient(create_app(), raise_server_exceptions=False)
    assert c.post("/api/demo/reset", json={"student_id": ECE}).status_code == 200
    return c


def _group_of(overview: dict, student_id: str) -> str:
    for g in overview["groups"]:
        if student_id in g["student_ids"]:
            return g["key"]
    raise AssertionError(f"{student_id} hiçbir grupta değil")


def _path_a(c: TestClient) -> str:
    body = {"student_id": ECE, "scenario_id": SCENARIO}
    sid = c.post("/api/simulation/chat", json=body | {"message": "Başlayalım!"}).json()[
        "session_id"
    ]
    for m in (DEPTH, DENSITY):
        r = c.post("/api/simulation/chat", json=body | {"session_id": sid, "message": m})
        assert r.status_code == 200, r.text
    r = c.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert r.status_code == 200, r.text
    return sid


def test_overview_is_a_labelled_sample_class_with_every_student_in_one_group(
    client: TestClient,
) -> None:
    r = client.get(f"/api/teacher/classes/{CLASS}/overview")
    assert r.status_code == 200, r.text
    ov = r.json()
    assert ov["class_id"] == CLASS and ov["is_sample"] is True
    assert ov["students"] == 24
    members = [s for g in ov["groups"] for s in g["student_ids"]]
    assert sorted(members) == sorted(set(members)) and len(members) == 24
    assert ov["with_evidence"]["total"] == 24


def test_ece_moves_from_misconception_to_independent_after_path_a(client: TestClient) -> None:
    before = client.get(f"/api/teacher/classes/{CLASS}/overview").json()
    assert _group_of(before, ECE) in {"not_resolved", "no_evidence"}
    _path_a(client)
    after = client.get(f"/api/teacher/classes/{CLASS}/overview").json()
    assert _group_of(after, ECE) == "independent"


def test_assistant_answers_with_citations_and_template_in_mock(client: TestClient) -> None:
    _path_a(client)
    r = client.post(
        "/api/teacher/assistant/ask", json={"class_id": CLASS, "question": "Ece ne öğrendi?"}
    )
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["fallback_used"] is True  # MOCK_MODE: model yok, şablon cevap
    assert a["is_sample"] is True and a["sentences"]
    assert all(s["citations"] for s in a["sentences"])


def test_assistant_refuses_out_of_scope_and_validates_input(client: TestClient) -> None:
    r = client.post(
        "/api/teacher/assistant/ask",
        json={"class_id": CLASS, "question": "Ece'nin ailesi nasıl?"},
    )
    assert r.status_code == 200 and r.json()["refusal"]
    too_long = {"class_id": CLASS, "question": "a" * 501}
    assert client.post("/api/teacher/assistant/ask", json=too_long).status_code == 422
    unknown = {"class_id": CLASS, "question": "Nasıl?", "student_id": "stu_yok"}
    assert client.post("/api/teacher/assistant/ask", json=unknown).status_code == 404
    extra = {"class_id": CLASS, "question": "Nasıl?", "x": 1}
    assert client.post("/api/teacher/assistant/ask", json=extra).status_code == 422


def test_unknown_class_is_404(client: TestClient) -> None:
    assert client.get("/api/teacher/classes/cls_yok/overview").status_code == 404
    assert (
        client.post(
            "/api/teacher/assistant/ask", json={"class_id": "cls_yok", "question": "Nasıl?"}
        ).status_code
        == 404
    )


def test_session_summary_for_a_live_session_and_404_for_unknown(client: TestClient) -> None:
    sid = _path_a(client)
    r = client.get(f"/api/teacher/sessions/{sid}/summary")
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["session_id"] == sid and s["student_id"] == ECE and s["text"]
    assert client.get("/api/teacher/sessions/ses_yok/summary").status_code == 404


def test_reset_removes_live_summary_without_falling_back_to_sample_ece(
    client: TestClient,
) -> None:
    sid = _path_a(client)
    assert client.get(f"/api/teacher/sessions/{sid}/summary").status_code == 200
    assert client.post("/api/demo/reset", json={"student_id": ECE}).status_code == 200
    assert client.get(f"/api/teacher/sessions/{sid}/summary").status_code == 404
    # The sample generator has this Ece session, but she is live in this API.
    assert client.get("/api/teacher/sessions/ses_ece_8a_1/summary").status_code == 404


def test_sample_classmate_summary_remains_available(client: TestClient) -> None:
    r = client.get("/api/teacher/sessions/ses_ali_8a_1/summary")
    assert r.status_code == 200, r.text
    assert r.json()["student_id"] == "stu_ali_8a"
