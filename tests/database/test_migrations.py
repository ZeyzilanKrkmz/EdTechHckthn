from alembic import command
from sqlalchemy import inspect, text

TABLES = {
    "student_twins",
    "topic_mastery",
    "content_twins",
    "simulation_sessions",
    "learning_evidences",
    "classes",
    "exams",
    "exam_imports",
    "exam_question_results",
    "outcome_topic_map",
}


def _state(engine):
    with engine.connect() as conn:
        tables = set(inspect(conn).get_table_names()) - {"alembic_version"}
        vector = conn.scalar(text("SELECT count(*) FROM pg_extension WHERE extname = 'vector'"))
    return tables, vector


def test_upgrade_downgrade_upgrade(engine, alembic_config):
    command.downgrade(alembic_config, "base")
    assert _state(engine) == (set(), 0)

    command.upgrade(alembic_config, "head")
    assert _state(engine) == (TABLES, 1)

    command.downgrade(alembic_config, "base")
    assert _state(engine) == (set(), 0)

    command.upgrade(alembic_config, "head")
    assert _state(engine) == (TABLES, 1)


def _columns(engine, table):
    with engine.connect() as conn:
        return {column["name"] for column in inspect(conn).get_columns(table)}


def test_0002_keeps_existing_rows_in_both_directions(engine, alembic_config):
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "0001")
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO student_twins (student_id, name, grade, attention_span_min,"
            " energy_level, current_zone, mood)"
            " VALUES ('stu_x', 'X', 8, 6, 50, 'derin_deniz_ussu', 'curious')"
        ))
        conn.execute(text(
            "INSERT INTO content_twins (content_id, title, source_platform, url, topic,"
            " format, duration_min, difficulty, why_template)"
            " VALUES ('cnt_x', 'X', 'X', 'https://example.org', 'sivi_basinci',"
            " 'quiz', 4, 'easy', 'X')"
        ))
    names = text("SELECT student_id FROM student_twins UNION ALL SELECT content_id FROM content_twins")

    command.upgrade(alembic_config, "head")
    assert "attention_span_min" not in _columns(engine, "student_twins")
    assert "duration_min" not in _columns(engine, "content_twins")
    with engine.connect() as conn:
        assert sorted(conn.scalars(names)) == ["cnt_x", "stu_x"]

    command.downgrade(alembic_config, "0001")
    assert {"attention_span_min", "preferred_formats"} <= _columns(engine, "student_twins")
    assert {"duration_min", "duration_verified"} <= _columns(engine, "content_twins")
    with engine.connect() as conn:
        assert sorted(conn.scalars(names)) == ["cnt_x", "stu_x"]

    command.downgrade(alembic_config, "base")  # diğer testlere veri kalmasın
    command.upgrade(alembic_config, "head")


def test_0003_keeps_existing_students_in_both_directions(engine, alembic_config):
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "0002")
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO student_twins (student_id, name, grade, energy_level, current_zone, mood)"
            " VALUES ('stu_x', 'X', 8, 50, 'derin_deniz_ussu', 'curious')"
        ))
    row = text("SELECT class_id, full_name, is_sample, added_in_app FROM student_twins")

    command.upgrade(alembic_config, "head")
    with engine.connect() as conn:
        assert conn.execute(row).all() == [(None, None, False, False)]

    command.downgrade(alembic_config, "0002")
    assert "class_id" not in _columns(engine, "student_twins")
    with engine.connect() as conn:
        assert conn.scalars(text("SELECT student_id FROM student_twins")).all() == ["stu_x"]

    command.downgrade(alembic_config, "base")  # diğer testlere veri kalmasın
    command.upgrade(alembic_config, "head")


def test_models_match_migration(engine, alembic_config):
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)  # fark varsa hata fırlatır
