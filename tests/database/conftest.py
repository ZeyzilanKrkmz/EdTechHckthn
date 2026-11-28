"""Her koşu için geçici bir veritabanı açar ve sonunda siler; geliştirme verisine dokunmaz."""

import os
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.db.config import database_url

ALEMBIC_INI = Path(__file__).resolve().parents[2] / "services" / "api" / "app" / "db" / "alembic.ini"


@pytest.fixture(scope="session")
def test_url():
    base = database_url()
    name = f"kiko_test_{uuid.uuid4().hex[:8]}"
    admin = create_engine(base, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 5})
    with admin.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{name}"'))
    url = base.set(database=name)
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
    try:
        yield url
    finally:
        if previous is None:
            del os.environ["DATABASE_URL"]
        else:
            os.environ["DATABASE_URL"] = previous
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture(scope="session")
def alembic_config(test_url):
    return Config(str(ALEMBIC_INI))


@pytest.fixture(scope="session")
def engine(test_url):
    engine = create_engine(test_url)
    yield engine
    engine.dispose()


@pytest.fixture
def conn(engine, alembic_config):
    """Şeması güncel bağlantı; testin yaptığı her şey geri alınır."""
    command.upgrade(alembic_config, "head")
    with engine.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()
