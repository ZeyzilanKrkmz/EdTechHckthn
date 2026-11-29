"""GET /api/scenarios (contract 2.2): the task list the student UI reads.

Built from the registries, so the list, the chat and the evaluator always agree.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from app.main import create_app
from app.models import KNOWN_MISCONCEPTIONS, ZONE_TOPIC, PerformanceType, ScenarioSummary
from app.orchestration.scenario_catalog import list_scenarios
from app.orchestration.services import SCENARIOS

ECE = "stu_ece_8a"


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(), raise_server_exceptions=False)


def catalogue(c: TestClient) -> list[ScenarioSummary]:
    r = c.get("/api/scenarios")
    assert r.status_code == 200, r.text
    return TypeAdapter(list[ScenarioSummary]).validate_python(r.json())


def test_lists_the_four_tasks_in_registry_order(client: TestClient) -> None:
    items = catalogue(client)
    assert [s.scenario_id for s in items] == [
        "derin_deniz_baraj_01",
        "dalgic_gol_01",
        "bataklik_kar_ayakkabisi_01",
        "zirve_balon_01",
    ]
    by_id = {s.scenario_id: s for s in items}
    assert by_id["derin_deniz_baraj_01"].assisted_ids == ["derin_deniz_destekli_01"]
    assert (
        by_id["bataklik_kar_ayakkabisi_01"].topic.value,
        by_id["bataklik_kar_ayakkabisi_01"].zone.value,
    ) == (
        "kati_basinci",
        "bataklik_gecidi",
    )
    assert by_id["zirve_balon_01"].zone.value == "zirve_kampi"


def test_fields_are_consistent_with_the_contract(client: TestClient) -> None:
    for s in catalogue(client):
        assert ZONE_TOPIC[s.zone] is s.topic
        assert [st.state.value for st in s.stages] == ["depth_probe", "density_transfer"]
        assert all(st.title for st in s.stages)
        assert s.misconception in KNOWN_MISCONCEPTIONS
        assert s.title and s.setting and s.opening


def test_opening_is_what_kiko_says_when_the_task_starts(client: TestClient) -> None:
    for s in catalogue(client):
        r = client.post(
            "/api/simulation/chat",
            json={"student_id": ECE, "scenario_id": s.scenario_id, "message": "Başlayalım!"},
        )
        assert r.status_code == 200, (s.scenario_id, r.text)
        assert r.json()["reply"]["text"] == s.opening
        for assisted in s.assisted_ids:
            a = client.post(
                "/api/simulation/chat",
                json={"student_id": ECE, "scenario_id": assisted, "message": "Başlayalım!"},
            )
            assert a.status_code == 200 and a.json()["performance_type"] == "assisted"


def test_tasks_without_a_spec_or_assisted_only_are_not_listed() -> None:
    registered = {sid: sc.performance_type for sid, sc in SCENARIOS.items()}
    registered["bilinmeyen_gorev_01"] = PerformanceType.independent  # no spec
    ids = [s.scenario_id for s in list_scenarios(registered)]
    assert "bilinmeyen_gorev_01" not in ids
    assert "derin_deniz_destekli_01" not in ids  # only under its task's assisted_ids
