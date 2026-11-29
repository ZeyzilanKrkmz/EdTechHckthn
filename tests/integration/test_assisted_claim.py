"""K-026 b and the K-031 / K-032 scenario registry.

K-026 b: a message sent with performance_type="assisted" (the student used a sentence-starter
help) turns an independent session into an assisted one, one way only. The evidence is then
assisted: it raises the assisted score, never the independent one. Needs the session
repositories to persist performance_type (GIZEM, PR #19).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.orchestration.services import SCENARIOS

ECE = "stu_ece_8a"
SCENARIO = "derin_deniz_baraj_01"
DEPTH = "Derinlik aynı olduğu için basınç aynı."
DENSITY = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(), raise_server_exceptions=False)


def send(c: TestClient, message: str, sid: str | None = None, **kw) -> dict:
    body = {"student_id": ECE, "scenario_id": SCENARIO, "message": message} | kw
    if sid:
        body["session_id"] = sid
    r = c.post("/api/simulation/chat", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def sivi(c: TestClient) -> dict:
    return c.get(f"/api/twin/{ECE}").json()["topic_mastery"]["sivi_basinci"]


def test_help_mid_task_makes_the_evidence_assisted(client: TestClient) -> None:
    before = sivi(client)
    sid = send(client, "Başlayalım!")["session_id"]
    assert send(client, DEPTH, sid)["performance_type"] == "independent"
    # The density answer is sent with the sentence-starter help.
    r = send(client, DENSITY, sid, performance_type="assisted")
    assert r["performance_type"] == "assisted" and r["state"] == "ready_to_evaluate"
    ev = client.post("/api/simulation/evaluate", json={"student_id": ECE, "session_id": sid})
    assert ev.status_code == 200, ev.text
    assert ev.json()["evidence"]["performance_type"] == "assisted"
    after = sivi(client)
    assert after["independent_score"] == before["independent_score"] == 35
    assert after["assisted_score"] > before["assisted_score"] or after["assisted_score"] == 100
    assert after["active_misconceptions"] == before["active_misconceptions"]


def test_downgrade_is_kept_for_later_messages(client: TestClient) -> None:
    sid = send(client, "Başlayalım!", performance_type="assisted")["session_id"]
    # Later messages without the help do not turn it back into independent.
    assert send(client, DEPTH, sid)["performance_type"] == "assisted"
    r = client.post(
        "/api/simulation/chat",
        json={
            "student_id": ECE,
            "scenario_id": SCENARIO,
            "session_id": sid,
            "message": DENSITY,
            "performance_type": "independent",
        },
    )
    assert r.status_code == 409


@pytest.mark.parametrize(
    ("scenario_id", "topic"),
    [
        ("dalgic_gol_01", "sivi_basinci"),
        ("bataklik_kar_ayakkabisi_01", "kati_basinci"),
        ("zirve_balon_01", "gaz_basinci"),
    ],
)
def test_new_scenarios_are_registered_as_independent(
    client: TestClient, scenario_id: str, topic: str
) -> None:
    assert SCENARIOS[scenario_id].topic.value == topic
    r = client.post(
        "/api/simulation/chat",
        json={"student_id": ECE, "scenario_id": scenario_id, "message": "Başlayalım!"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["performance_type"] == "independent"
