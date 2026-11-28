# Build context: repo root (needs data/seeds).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/api

COPY services/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/api/app ./app
# app/db/seed.py resolves seeds as <repo root>/data/seeds -> /data/seeds here.
COPY data/seeds /data/seeds
COPY services/api/docker-entrypoint.sh /usr/local/bin/kiko-entrypoint
RUN chmod +x /usr/local/bin/kiko-entrypoint \
 && useradd --create-home kiko
USER kiko

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
ENTRYPOINT ["kiko-entrypoint"]
