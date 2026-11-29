"""Kiko API entrypoint. Run from services/api: uvicorn app.main:app --reload"""

from __future__ import annotations

import logging
import os
import re
import secrets
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.dependencies import build_backend
from app.errors import install_error_handlers
from app.models import CONTRACT_VERSION
from app.orchestration.services import KikoBackend
from app.routers import (
    demo,
    health,
    oyss,
    recommend,
    scenarios,
    simulation,
    teacher,
    teacher_ai,
    twin,
)

log = logging.getLogger("kiko.api")
_RID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    # Explicit allow-list only: a wildcard is ignored on purpose.
    return [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]


def create_app(backend: KikoBackend | None = None) -> FastAPI:
    app = FastAPI(
        title="Kiko API",
        version=CONTRACT_VERSION,
        description="Kiko MVP — 8. sınıf Fen Bilimleri, Basınç ünitesi. Human-in-the-loop.",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    app.state.backend = backend or build_backend()

    @app.middleware("http")
    async def request_id_and_access_log(request: Request, call_next):
        incoming = request.headers.get("X-Request-ID", "")
        rid = incoming if _RID_RE.match(incoming) else f"req_{secrets.token_hex(8)}"
        request.state.request_id = rid
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        # No request bodies in logs: student messages must not reach production logs.
        log.info(
            "%s %s %s %.1fms request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - start) * 1000,
            rid,
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    install_error_handlers(app)

    routers = (health, twin, recommend, scenarios, simulation, teacher, teacher_ai, demo, oyss)
    for module in routers:
        app.include_router(module.router, prefix="/api")
    return app


app = create_app()
