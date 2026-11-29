"""8-A sınıfı: varsayılan seed (yalnız Ece) ve ayrı komutla yüklenen sentetik sınıf."""

import ast
from collections import Counter
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import func, select, text, update

from app.db import tables
from app.db.seed import seed, seed_sample_class
from app.models import Topic
from app.oyss.parser import tr_normalize
from app.recommender import recommend
from app.repositories.postgres import postgres_repositories

REPORTS = Path(__file__).resolve().parents[1] / "integration" / "oyss_reports.py"
ECE = "stu_ece_8a"
S = tables.StudentTwin


def report_roster() -> list[str]:
    """Sentetik rapor üreticisindeki ROSTER (dosya çalıştırılmadan okunur)."""
    for node in ast.parse(REPORTS.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and node.targets[0].id == "ROSTER":
            return ast.literal_eval(node.value)
    raise AssertionError("ROSTER bulunamadı")


@pytest.fixture
def seeded(engine, alembic_config):
    command.upgrade(alembic_config, "head")
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE student_twins, content_twins, classes, outcome_topic_map CASCADE"))
    seed(engine)
    return engine


def rows(engine, *columns):
    with engine.connect() as conn:
        return conn.execute(select(*columns).order_by(S.student_id)).all()


def test_default_seed_puts_only_ece_in_the_class_and_maps_outcomes(seeded):
    assert rows(seeded, S.student_id, S.class_id, S.full_name, S.name, S.is_sample) == [
        (ECE, "cls_8a", "Ece Yıldırım", "Ece", False)
    ]
    with seeded.connect() as conn:
        assert sorted(conn.scalars(select(tables.OutcomeTopic.topic))) == sorted(
            t.value for t in Topic
        )


def test_default_seed_links_an_existing_unassigned_ece(seeded):
    with seeded.begin() as conn:
        conn.execute(update(S).values(class_id=None, full_name=None, full_name_key=None))
    seed(seeded)
    assert rows(seeded, S.class_id, S.full_name) == [("cls_8a", "Ece Yıldırım")]


def test_sample_class_matches_report_names_and_is_idempotent(seeded):
    assert seed_sample_class(seeded) == 23
    assert seed_sample_class(seeded) == 0

    stored = rows(seeded, S.student_id, S.full_name, S.full_name_key, S.is_sample)
    assert len(stored) == 24
    assert sorted(r.full_name for r in stored) == sorted(report_roster())
    assert all(r.full_name_key == tr_normalize(r.full_name) for r in stored)
    assert [r.student_id for r in stored if not r.is_sample] == [ECE]

    # Her örnek öğrenci kontrata uyan, okunabilir bir twin'dir.
    twins = postgres_repositories(seeded).twins.list_all()
    assert len(twins) == 24
    assert all(set(t.topic_mastery) == set(Topic) for t in twins)


def test_sample_class_is_varied_so_recommendations_differ(seeded):
    seed_sample_class(seeded)
    repos = postgres_repositories(seeded)
    sample = [t for t in repos.twins.list_all() if t.student_id != ECE]
    sivi = Topic.sivi_basinci
    states = Counter(
        (t.topic_mastery[sivi].independent_score, t.topic_mastery[sivi].assisted_score,
         bool(t.topic_mastery[sivi].active_misconceptions))
        for t in sample
    )
    assert states == {(70, 70, False): 7, (35, 100, False): 6, (35, 70, True): 8, (0, 0, False): 2}

    contents = repos.contents.list_by_topic(sivi)
    lists = {
        tuple(r.content.content_id for r in recommend(t, sivi, contents, 3)) for t in sample
    }
    assert len(lists) >= 3


def test_sample_class_keeps_a_student_who_already_has_the_name(seeded):
    with seeded.begin() as conn:
        conn.execute(
            tables.StudentTwin.__table__.insert().values(
                student_id="stu_elle", name="Arda", grade=8, energy_level=50,
                current_zone="bataklik_gecidi", mood="curious", class_id="cls_8a",
                full_name="Arda Kaya", full_name_key=tr_normalize("Arda Kaya"), added_in_app=True,
            )
        )
    assert seed_sample_class(seeded) == 22
    with seeded.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(S)) == 24
