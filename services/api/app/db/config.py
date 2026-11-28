"""Veritabanı bağlantı adresi."""

import os
from pathlib import Path

from sqlalchemy.engine import URL, make_url

_LOCAL_ENV = Path(__file__).resolve().parents[4] / "infra" / "postgres" / ".env"


def database_url() -> URL:
    """DATABASE_URL varsa onu, yoksa yerel infra/postgres/.env ayarlarını kullanır."""
    if explicit := os.environ.get("DATABASE_URL"):
        return make_url(explicit)
    if not _LOCAL_ENV.is_file():
        raise RuntimeError("DATABASE_URL tanımlı değil ve infra/postgres/.env bulunamadı.")
    env = dict(
        line.strip().split("=", 1)
        for line in _LOCAL_ENV.read_text(encoding="utf-8").splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    )
    return URL.create(
        "postgresql+psycopg",
        username=env["POSTGRES_USER"],
        password=env["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=int(env.get("POSTGRES_PORT", "5433")),
        database=env["POSTGRES_DB"],
    )
