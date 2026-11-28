#!/bin/sh
# Kiko API container entrypoint (owner: Zeynep).
# With DATABASE_URL: migrate to head and run the idempotent seed, then serve.
# Without it: serve with in-memory repositories (same seed data).
set -e

if [ -n "$DATABASE_URL" ]; then
  echo "kiko: alembic upgrade head"
  alembic -c app/db/alembic.ini upgrade head
  echo "kiko: seed"
  python -m app.db.seed
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
