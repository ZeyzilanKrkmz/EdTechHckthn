"""Aynı testler memory ve PostgreSQL repository'lerinde koşar."""

import json
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import insert, text

from app.db import tables
from app.errors import DomainError
from app.models import (
    ChatMessage,
    ChatRole,
    ComponentHealth,
    ContentTwin,
    ErrorCode,
    LearningEvidence,
    PerformanceType,
    SimulationChatRequest,
    SimulationEvaluateRequest,
    SimulationState,
    StudentTwin,
    Topic,
)
from app.orchestration.fakes import FakeEvidenceEvaluator, FakeKikoChat
from app.orchestration.ports import SimulationSession, transcript_hash
from app.orchestration.services import KikoBackend, Ports
from app.repositories.memory import memory_repositories
from app.repositories.postgres import make_engine, postgres_repositories

FIXTURES = Path(__file__).resolve().parents[2] / "packages" / "contracts" / "fixtures"
ECE = "stu_ece_8a"
HASH = "a" * 64


def _fixture(model, name):
    return model.model_validate(json.loads((FIXTURES / name).read_text(encoding="utf-8")))


TWIN = _fixture(StudentTwin, "student_twin.initial.json")
CONTENT = _fixture(ContentTwin, "content_twin.example.json")
EVIDENCE = _fixture(LearningEvidence, "learning_evidence.example.json")


def _seed(engine):
    """Test verisi; kalıcı seed GIZEM-DB-03'te yazılacak."""
    twin = TWIN.model_dump(mode="json")
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE student_twins, content_twins CASCADE"))
        conn.execute(
            insert(tables.StudentTwin).values(
                student_id=ECE, name=twin["name"], grade=twin["grade"],
                **twin["kiko_state"],
            )
        )
        for topic, mastery in twin["topic_mastery"].items():
            conn.execute(
                insert(tables.TopicMastery).values(student_id=ECE, topic=topic, **mastery)
            )
        conn.execute(insert(tables.ContentTwin).values(**CONTENT.model_dump(mode="json")))


@pytest.fixture(params=["memory", "postgres"])
def repos(request):
    if request.param == "memory":
        return memory_repositories([TWIN], [CONTENT])
    command.upgrade(request.getfixturevalue("alembic_config"), "head")
    engine = request.getfixturevalue("engine")
    _seed(engine)
    return postgres_repositories(engine)


def _session(**changes):
    values = dict(
        session_id="ses_1", student_id=ECE, scenario_id="derin_deniz_baraj_01",
        topic=Topic.sivi_basinci, performance_type=PerformanceType.independent,
    )
    return SimulationSession(**{**values, **changes})


def _message(value):
    return ChatMessage(role=ChatRole.student, text=value)


def _raises(code, call):
    with pytest.raises(DomainError) as error:
        call()
    assert error.value.code is code


def _improved_twin():
    twin = TWIN.model_copy(deep=True)
    twin.topic_mastery[Topic.sivi_basinci].independent_score = 70
    twin.kiko_state.energy_level = 80
    return twin


def test_reads(repos):
    assert repos.twins.get(ECE) == TWIN
    assert repos.twins.list_all() == [TWIN]
    assert repos.twins.get("stu_yok") is None
    assert repos.contents.list_by_topic(CONTENT.topic) == [CONTENT]
    assert repos.contents.list_by_topic(Topic.gaz_basinci) == []
    assert repos.evidence.list_for_student(ECE) == []
    assert repos.evidence.get_for_session("ses_yok") is None
    assert repos.sessions.get("ses_yok") is None


def test_session_save_can_only_downgrade_performance_type(repos):
    repos.sessions.create(_session())
    stale = repos.sessions.get("ses_1")  # hâlâ independent

    session = repos.sessions.get("ses_1")
    session.performance_type = PerformanceType.assisted
    repos.sessions.save(session)
    assert repos.sessions.get("ses_1").performance_type is PerformanceType.assisted

    # Eskimiş ya da kötü niyetli kopya yükseltemez; hiçbir alan yazılmaz.
    stale.transcript.append(_message("yeni mesaj"))
    _raises(ErrorCode.conflict, lambda: repos.sessions.save(stale))
    stored = repos.sessions.get("ses_1")
    assert stored.performance_type is PerformanceType.assisted
    assert stored.transcript == []

    repos.sessions.save(stored)  # aynı türle kayıt serbest


def test_session_roundtrip_and_conflicts(repos):
    repos.sessions.create(_session())
    _raises(ErrorCode.conflict, lambda: repos.sessions.create(_session()))
    _raises(
        ErrorCode.conflict,
        lambda: repos.sessions.create(_session(session_id="ses_2", student_id="stu_yok")),
    )

    first = repos.sessions.get("ses_1")
    stale = repos.sessions.get("ses_1")
    first.transcript.append(_message("Derinlik önemli."))
    first.state = SimulationState.depth_probe
    repos.sessions.save(first)
    assert repos.sessions.get("ses_1") == first

    # Eski kopyadan gelen kayıt önceki mesajı ezemez.
    stale.transcript.append(_message("Başka mesaj"))
    _raises(ErrorCode.conflict, lambda: repos.sessions.save(stale))
    assert repos.sessions.get("ses_1") == first
    _raises(ErrorCode.not_found, lambda: repos.sessions.save(_session(session_id="ses_yok")))


def test_record_with_twin_is_idempotent(repos):
    repos.sessions.create(_session())
    assert repos.evidence.record_with_twin("ses_1", HASH, EVIDENCE, _improved_twin()) is True
    assert repos.evidence.record_with_twin("ses_1", HASH, EVIDENCE, TWIN) is False

    assert repos.twins.get(ECE) == _improved_twin()
    assert repos.evidence.list_for_student(ECE) == [EVIDENCE]
    assert repos.evidence.get_for_session("ses_1") == EVIDENCE


def test_rejected_evidence_leaves_twin_unchanged(repos):
    _raises(
        ErrorCode.conflict,
        lambda: repos.evidence.record_with_twin("ses_yok", HASH, EVIDENCE, _improved_twin()),
    )
    assert repos.twins.get(ECE) == TWIN
    assert repos.evidence.list_for_student(ECE) == []


def test_backend_demo_flow_runs_on_repositories(repos):
    backend = KikoBackend(
        Ports(
            twins=repos.twins, contents=repos.contents, evidence=repos.evidence,
            sessions=repos.sessions, demo_reset=repos.demo_reset, db_health=repos.db_health,
            chat=FakeKikoChat(), evaluator=FakeEvidenceEvaluator(),
        )
    )
    request = dict(
        student_id=ECE, scenario_id="derin_deniz_baraj_01",
        performance_type=PerformanceType.independent,
    )
    first = backend.chat(SimulationChatRequest(message="Derinlik önemli", **request))
    backend.chat(
        SimulationChatRequest(
            message="Yoğunluk da etkiler", session_id=first.session_id, **request
        )
    )
    evaluate = SimulationEvaluateRequest(student_id=ECE, session_id=first.session_id)

    result = backend.evaluate(evaluate)
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 70
    assert backend.evaluate(evaluate).duplicate is True
    session = repos.sessions.get(first.session_id)
    assert session.state is SimulationState.completed
    assert len(transcript_hash(session.transcript)) == 64
    assert len(repos.evidence.list_for_student(ECE)) == 1


def test_unreachable_database_is_reported_not_raised():
    engine = make_engine("postgresql+psycopg://x:x@127.0.0.1:1/x")
    repos = postgres_repositories(engine)
    assert repos.db_health.health() is ComponentHealth.unavailable
    _raises(ErrorCode.db_unavailable, lambda: repos.twins.get(ECE))


def test_healthy_repositories(repos):
    assert repos.db_health.health() in (ComponentHealth.ok, ComponentHealth.mock)
