"""Domain errors and the central error response format (AGENTS.md ZEYNEP-BE-02)."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.ai.errors import AIError
from app.models import ErrorBody, ErrorCode, ErrorResponse

log = logging.getLogger("kiko.api")

STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.validation_error: 422,
    ErrorCode.not_found: 404,
    ErrorCode.conflict: 409,
    ErrorCode.evidence_rejected: 422,
    ErrorCode.ai_timeout: 504,
    ErrorCode.ai_invalid_output: 502,
    ErrorCode.ai_unavailable: 503,
    ErrorCode.db_unavailable: 503,
    ErrorCode.internal_error: 500,
}


class DomainError(Exception):
    """Raised by services; translated to ErrorResponse by the API layer."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class NotFoundError(DomainError):
    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.not_found, message)


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "req_unknown")


def error_response(
    request: Request,
    code: ErrorCode,
    message: str,
    details: list[dict[str, str]] | None = None,
) -> JSONResponse:
    rid = _request_id(request)
    body = ErrorResponse(
        error=ErrorBody(code=code, message=message, request_id=rid, details=details)
    )
    return JSONResponse(
        status_code=STATUS_BY_CODE[code],
        content=body.model_dump(mode="json"),
        headers={"X-Request-ID": rid},
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        return error_response(request, exc.code, exc.message)

    @app.exception_handler(AIError)
    async def _ai(request: Request, exc: AIError) -> JSONResponse:
        # Only reached when no fallback applies (STRICT_AI): timeout 504, invalid 502,
        # unavailable 503. Messages name the provider, never student text.
        log.warning("ai error code=%s request_id=%s", exc.code.value, _request_id(request))
        return error_response(request, exc.code, exc.message[:500])

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Never echo the rejected input back (may contain student text).
        details = [
            {
                "loc": ".".join(str(p) for p in err.get("loc", ())),
                "msg": str(err.get("msg", ""))[:200],
                "type": str(err.get("type", "")),
            }
            for err in exc.errors()
        ]
        return error_response(request, ErrorCode.validation_error, "Geçersiz istek.", details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return error_response(request, ErrorCode.not_found, "Kaynak bulunamadı.")
        if exc.status_code == 405:
            resp = error_response(request, ErrorCode.validation_error, "Metot desteklenmiyor.")
            resp.status_code = 405
            return resp
        resp = error_response(request, ErrorCode.internal_error, "İstek işlenemedi.")
        resp.status_code = exc.status_code
        return resp

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error request_id=%s", _request_id(request))
        return error_response(request, ErrorCode.internal_error, "Beklenmeyen bir hata oluştu.")
