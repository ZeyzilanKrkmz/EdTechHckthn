from alembic import command
from sqlalchemy import inspect, text

TABLES = {
    "student_twins",
    "topic_mastery",
    "content_twins",
    "simulation_sessions",
    "learning_evidences",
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


def test_models_match_migration(engine, alembic_config):
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)  # fark varsa hata fırlatır
