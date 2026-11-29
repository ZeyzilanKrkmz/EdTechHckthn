"""Postgres OYSS repository'leri.

Zeynep'in `tests/integration/test_oyss.py` testleri aynen, bellek yerine PostgreSQL ile çalıştırılır.
"""

import os
import sys
from dataclasses import replace
from pathlib import Path

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integration"))
os.environ.setdefault("MOCK_MODE", "true")  # tests/conftest.py ile aynı: model çağrılmaz

import test_oyss  # noqa: E402

from app.db import tables  # noqa: E402
from app.db.seed import seed, seed_sample_class  # noqa: E402
from app.errors import DomainError  # noqa: E402
from app.main import create_app  # noqa: E402
from app.orchestration.oyss_service import OyssService  # noqa: E402
from app.orchestration.ports import ExamImportItem, ExamRecord, StoredQuestion  # noqa: E402
from app.orchestration.services import KikoBackend  # noqa: E402
from app.repositories.postgres import postgres_repositories  # noqa: E402

# Zeynep'in testleri bu modülde de toplanır ve aşağıdaki `client` fixture'ını kullanır.
globals().update({n: f for n, f in vars(test_oyss).items() if n.startswith("test_")})


@pytest.fixture
def repos(engine, alembic_config):
    command.upgrade(alembic_config, "head")
    with engine.begin() as conn:
        conn.execute(
            text("TRUNCATE student_twins, content_twins, classes, outcome_topic_map CASCADE")
        )
    seed(engine)
    yield postgres_repositories(engine)
    with engine.begin() as conn:  # diğer testlere veri kalmasın
        conn.execute(
            text("TRUNCATE student_twins, content_twins, classes, outcome_topic_map CASCADE")
        )


@pytest.fixture
def client(repos) -> TestClient:
    app = create_app()
    oyss = OyssService(repos.twins, repos.directory, repos.exams, repos.outcome_topics)
    app.state.backend = KikoBackend(
        replace(
            app.state.backend.p,
            twins=repos.twins,
            contents=repos.contents,
            evidence=repos.evidence,
            sessions=repos.sessions,
            demo_reset=repos.demo_reset,
            db_health=repos.db_health,
            oyss=oyss,
        )
    )
    return TestClient(app, raise_server_exceptions=False)


def _count(engine, table) -> int:
    with engine.connect() as conn:
        return conn.scalar(select(func.count()).select_from(table))


EXAM = ExamRecord("exm_t", "cls_8a", "2026-2027", "Fen Bilimleri", "Deneme", 8)


def _item(sha: str, student_id: str, points: float = 5.0) -> ExamImportItem:
    return ExamImportItem(
        sha256=sha * 64,
        file_name="a.xlsx",
        student_id=student_id,
        sitting="asil",
        questions=(StoredQuestion(1, "Kazanım", 10.0, points),),
    )


@pytest.mark.parametrize(
    "bad",
    [
        _item("b", "stu_yok"),  # olmayan öğrenci
        _item("b", "stu_ornek_01", points=11.0),  # puan sınır dışı (son satırda hata)
        _item("a", "stu_ornek_01"),  # aynı dosya
        _item("b", "stu_ece_8a"),  # aynı öğrencinin ikinci sonucu
    ],
)
def test_failed_save_writes_nothing(repos, engine, bad):
    seed_sample_class(engine)
    with pytest.raises(DomainError):
        repos.exams.save_imports(EXAM, [_item("a", "stu_ece_8a"), bad])
    for table in (tables.Exam, tables.ExamImport, tables.ExamQuestionResult):
        assert _count(engine, table) == 0


def test_results_survive_a_new_repository_instance(repos, engine):
    repos.exams.save_imports(EXAM, [_item("a", "stu_ece_8a", points=2.5)])
    again = postgres_repositories(engine).exams  # API yeniden başlamış gibi
    assert again.latest_exam("cls_8a") == EXAM
    assert again.questions("stu_ece_8a", "exm_t") == [StoredQuestion(1, "Kazanım", 10.0, 2.5)]


def test_reset_keeps_sample_class_and_removes_added_students_with_their_sessions(
    client, repos, engine
):
    assert seed_sample_class(engine) == 23
    added = client.post(
        "/api/students", json={"full_name": "Yeni Kişi", "class_id": "cls_8a", "grade": 8}
    ).json()["student"]["student_id"]
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO simulation_sessions (session_id, student_id, topic, scenario_id,"
                " performance_type) VALUES ('ses_t', :id, 'sivi_basinci', 'x', 'independent')"
            ),
            {"id": added},
        )
    repos.exams.save_imports(EXAM, [_item("a", added), _item("b", "stu_ornek_01")])

    assert client.post("/api/demo/reset", json={"student_id": "stu_ece_8a"}).status_code == 200
    assert _count(engine, tables.StudentTwin) == 24
    assert _count(engine, tables.SimulationSession) == 0
    assert _count(engine, tables.Exam) == 0 and _count(engine, tables.ExamImport) == 0


def test_uploads_are_written_to_postgres(client, engine):
    """Yukarıdaki testlerin bellek adaptörüyle değil veritabanıyla çalıştığının kanıtı."""
    test_oyss.add_class(client)
    test_oyss.upload_class(client)
    assert _count(engine, tables.Exam) == 1
    assert _count(engine, tables.ExamImport) == 20
