#!/bin/sh
# Kiko API container entrypoint (owner: Zeynep).
# With DATABASE_URL: migrate to head and run the idempotent seed, then serve.
# Without it: serve with in-memory repositories (same seed data).
set -e

if [ -n "$DATABASE_URL" ]; then
  echo "kiko: alembic upgrade head"
  if ! alembic -c app/db/alembic.ini upgrade head; then
    # Most common cause on a demo machine: the data volume was created with another
    # POSTGRES_PASSWORD (compose project name is fixed to "kiko", so every clone shares it).
    echo "kiko: HATA veritabanına bağlanılamadı ya da migration başarısız." >&2
    echo "kiko: 'password authentication failed' görüyorsan .env'deki POSTGRES_PASSWORD" >&2
    echo "kiko: volume'u ilk oluşturan şifreyle aynı olmalı. Eski veriyi silmek sorun değilse:" >&2
    echo "kiko:   docker compose down -v && docker compose up --build -d --wait" >&2
    exit 1
  fi
  echo "kiko: seed"
  python -m app.db.seed
fi

# Load the local model in the background so the first student turn does not hit
# LLM_TIMEOUT_S on a cold start (qwen3:8b: 40-99 s cold, ~3 s warm). Never blocks
# startup; failure only means the first turns use the deterministic fallback.
# Skipped in MOCK_MODE, with AI_WARMUP=false, or before app/ai/warmup.py exists.
if [ "${MOCK_MODE:-false}" != "true" ] && [ "${AI_WARMUP:-true}" = "true" ]    && [ -f app/ai/warmup.py ]; then
  echo "kiko: ai warmup (background)"
  python -m app.ai.warmup &
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
