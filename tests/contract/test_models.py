"""ZEYNEP-BE-01 contract tests: fixtures, strict validation, bounds, generated files."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from app import models as m

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "packages" / "contracts" / "fixtures"

FIXTURE_MODELS: dict[str, type[BaseModel]] = {
    "student_twin.initial.json": m.StudentTwin,
    "student_twin.after_demo.json": m.StudentTwin,
    "content_twin.example.json": m.ContentTwin,
    "learning_evidence.example.json": m.LearningEvidence,
    "health.response.json": m.HealthResponse,
    "recommend.response.json": m.RecommendResponse,
    "simulation_chat.response.json": m.SimulationChatResponse,
    "simulation_evaluate.response.json": m.SimulationEvaluateResponse,
    "teacher_dashboard.after_demo.response.json": m.TeacherDashboardResponse,
    "demo_reset.response.json": m.DemoResetResponse,
    "error.not_found.response.json": m.ErrorResponse,
    "oyss_preview.response.json": m.ExamPreviewResponse,
    "oyss_student_outcomes.response.json": m.StudentOutcomesResponse,
    "oyss_class_outcomes.response.json": m.ClassOutcomesResponse,
    "student_create.response.json": m.CreateStudentResponse,
    "scenario_summary.example.json": m.ScenarioSummary,
}


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_every_fixture_is_covered() -> None:
    on_disk = {p.name for p in FIXTURES.glob("*.json")}
    assert on_disk == set(FIXTURE_MODELS)


@pytest.mark.parametrize("name,model", FIXTURE_MODELS.items())
def test_fixture_roundtrip(name: str, model: type[BaseModel]) -> None:
    raw = load(name)
    obj = model.model_validate(raw)
    assert json.loads(obj.model_dump_json()) == raw


def test_ece_demo_scores() -> None:
    initial = m.StudentTwin.model_validate(load("student_twin.initial.json"))
    after = m.StudentTwin.model_validate(load("student_twin.after_demo.json"))
    sivi0 = initial.topic_mastery[m.Topic.sivi_basinci]
    sivi1 = after.topic_mastery[m.Topic.sivi_basinci]
    assert initial.student_id == "stu_ece_8a"
    assert sivi0.independent_score == 35
    assert sivi0.status is m.MasteryStatus.needs_simulation
    assert sivi0.active_misconceptions == ["sivi_basinci_kap_sekline_baglidir"]
    assert sivi1.independent_score == 70
    assert sivi1.active_misconceptions == []
    assert set(sivi0.active_misconceptions) <= m.KNOWN_MISCONCEPTIONS


@pytest.mark.parametrize(
    "fixture,model",
    [
        ("student_twin.initial.json", m.StudentTwin),
        ("content_twin.example.json", m.ContentTwin),
        ("learning_evidence.example.json", m.LearningEvidence),
        ("simulation_chat.response.json", m.SimulationChatResponse),
    ],
)
def test_extra_fields_forbidden(fixture: str, model: type[BaseModel]) -> None:
    raw = load(fixture) | {"unexpected": 1}
    with pytest.raises(ValidationError, match="extra"):
        model.model_validate(raw)


def test_nested_extra_forbidden() -> None:
    raw = load("student_twin.initial.json")
    raw["topic_mastery"]["sivi_basinci"]["bonus"] = 1
    with pytest.raises(ValidationError):
        m.StudentTwin.model_validate(raw)


@pytest.mark.parametrize("score", [-1, 101])
def test_score_bounds(score: int) -> None:
    raw = load("student_twin.initial.json")
    raw["topic_mastery"]["sivi_basinci"]["independent_score"] = score
    with pytest.raises(ValidationError):
        m.StudentTwin.model_validate(raw)


@pytest.mark.parametrize("delta,ok", [(0, True), (50, True), (-1, False), (51, False)])
def test_confidence_delta_bounds(delta: int, ok: bool) -> None:
    raw = load("learning_evidence.example.json") | {"confidence_delta": delta}
    if ok:
        m.LearningEvidence.model_validate(raw)
    else:
        with pytest.raises(ValidationError):
            m.LearningEvidence.model_validate(raw)


def test_performance_type_enum() -> None:
    raw = load("learning_evidence.example.json") | {"performance_type": "guided"}
    with pytest.raises(ValidationError):
        m.LearningEvidence.model_validate(raw)


def test_unknown_topic_key_rejected() -> None:
    raw = load("student_twin.initial.json")
    raw["topic_mastery"]["isi"] = raw["topic_mastery"]["sivi_basinci"]
    with pytest.raises(ValidationError):
        m.StudentTwin.model_validate(raw)


def test_resolved_tag_consistency() -> None:
    raw = load("learning_evidence.example.json")
    with pytest.raises(ValidationError):
        m.LearningEvidence.model_validate(raw | {"resolved_tag": None})
    with pytest.raises(ValidationError):
        m.LearningEvidence.model_validate(raw | {"misconception_resolved": False})
    m.LearningEvidence.model_validate(
        raw | {"misconception_resolved": False, "resolved_tag": None, "confidence_delta": 0}
    )


def test_string_score_not_coerced_from_float() -> None:
    raw = load("student_twin.initial.json")
    raw["topic_mastery"]["sivi_basinci"]["independent_score"] = 35.5
    with pytest.raises(ValidationError):
        m.StudentTwin.model_validate(raw)


def test_generated_files_up_to_date() -> None:
    script = REPO / "packages" / "contracts" / "scripts" / "export_contracts.py"
    res = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def test_removed_v2_fields_are_rejected_again() -> None:
    """Transition is over: the removed fields are unknown fields like any other."""
    twin = load("student_twin.initial.json") | {"learning_profile": {"attention_span_min": 6}}
    with pytest.raises(ValidationError, match="extra"):
        m.StudentTwin.model_validate(twin)
    content = load("content_twin.example.json") | {"duration_min": 4}
    with pytest.raises(ValidationError, match="extra"):
        m.ContentTwin.model_validate(content)
