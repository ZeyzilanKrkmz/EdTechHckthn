import json
import shutil
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import func, select, text, update

from app import models, recommender
from app.db import tables
from app.db.seed import SEED_DIR, load_contents, load_students, seed
from app.repositories.postgres import postgres_repositories

FIXTURES = Path(__file__).resolve().parents[2] / "packages" / "contracts" / "fixtures"
ECE = "stu_ece_8a"


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def empty_db(engine, alembic_config):
    command.upgrade(alembic_config, "head")
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE student_twins, content_twins CASCADE"))
    return engine


def _counts(engine):
    models_ = (tables.StudentTwin, tables.TopicMastery, tables.ContentTwin)
    with engine.connect() as conn:
        return tuple(conn.scalar(select(func.count()).select_from(m)) for m in models_)


def test_seed_files_match_contract_fixtures():
    assert load_students()[0] == models.StudentTwin.model_validate(
        _json(FIXTURES / "student_twin.initial.json")
    )
    # Fixture örnek veridir (adresi example.org); seed gerçek kaynak taşır.
    example = models.ContentTwin.model_validate(_json(FIXTURES / "content_twin.example.json"))
    seeded = {content.content_id: content for content, _ in load_contents()}[example.content_id]
    for field in ("topic", "target_misconception"):
        assert getattr(seeded, field) == getattr(example, field)


def test_content_is_balanced_real_and_verification_is_honest():
    contents = load_contents()
    assert len(contents) >= 24
    for topic in models.Topic:
        assert sum(c.topic == topic for c, _ in contents) >= 8
    for content, meta in contents:
        assert content.target_misconception in models.KNOWN_MISCONCEPTIONS | {None}
        assert "example.org" not in content.url
        assert meta["url_verified_on"] is not None and meta["needs_human_review"] is False
        # Süreler ölçülmedi: doğrulanmış gibi işaretlenmez.
        assert meta["duration_verified"] is False


def test_seed_is_idempotent_and_keeps_student_progress(empty_db):
    seed(empty_db)
    first = _counts(empty_db)
    with empty_db.begin() as conn:
        conn.execute(update(tables.TopicMastery).values(independent_score=70))
        conn.execute(update(tables.ContentTwin).values(title="eski"))
    seed(empty_db)

    repos = postgres_repositories(empty_db)
    assert _counts(empty_db) == first == (1, len(load_students()[0].topic_mastery), 24)
    assert repos.twins.get(ECE).topic_mastery["sivi_basinci"].independent_score == 70
    assert all(c.title != "eski" for c in repos.contents.list_by_topic(models.Topic.sivi_basinci))


def test_fresh_seed_gives_initial_ece_and_short_first_recommendation(empty_db):
    seed(empty_db)
    repos = postgres_repositories(empty_db)
    twin = repos.twins.get(ECE)
    assert twin.topic_mastery["sivi_basinci"].independent_score == 35

    topic = models.Topic.sivi_basinci
    first = recommender.recommend(twin, topic, repos.contents.list_by_topic(topic), 3)[0]
    assert first.content.duration_min <= 6
    assert first.content.target_misconception in twin.topic_mastery[topic].active_misconceptions


def test_invalid_seed_writes_nothing(empty_db, tmp_path):
    shutil.copytree(SEED_DIR, tmp_path, dirs_exist_ok=True)
    path = tmp_path / "content_twins.json"
    records = _json(path)
    records[-1]["duration_min"] = 0
    path.write_text(json.dumps(records), encoding="utf-8")

    with pytest.raises(ValueError):
        seed(empty_db, tmp_path)
    assert _counts(empty_db) == (0, 0, 0)


@pytest.mark.parametrize(
    ("values", "enum"),
    [
        (tables.TOPICS, models.Topic),
        (tables.ZONES, models.Zone),
        (tables.CONTENT_FORMATS, models.ContentFormat),
        (tables.TEACHER_FLAGS, models.TeacherFlag),
        (tables.MASTERY_STATUSES, models.MasteryStatus),
        (tables.KIKO_MOODS, models.KikoMood),
        (tables.DIFFICULTIES, models.Difficulty),
        (tables.SIMULATION_STATES, models.SimulationState),
        (tables.PERFORMANCE_TYPES, models.PerformanceType),
    ],
)
def test_database_allowed_values_match_contract(values, enum):
    assert set(values) == {member.value for member in enum}
