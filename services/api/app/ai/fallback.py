"""Mod-duyarlı yedek zinciri (SEMRA-AI-01; AI-05'te genişleyecek).

Sıra: LLM denemeleri (ör. primary → cloud) → deterministik yol.

    MOCK_MODE=true      → hiçbir LLM çağrılmaz; deterministik yol, fallback_used=True
    STRICT_AI=true      → ilk AI hatası olduğu gibi yükselir; otomatik fallback yok
    DEMO_FALLBACK=true  → AI hatalarında sıradaki denemeye, en sonda deterministik yola geçilir
    DEMO_FALLBACK=false → tüm LLM denemeleri başarısızsa son hata yükselir

Yalnız `AIError` yakalanır. Programlama hataları (ör. KeyError) gizlenmez.
Loglarda yalnız işlem adı, deneme adı ve hata sınıfı bulunur.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from app.ai.config import AISettings
from app.ai.errors import AIError

log = logging.getLogger("kiko.ai.fallback")

DETERMINISTIC = "deterministic"


@dataclass(frozen=True)
class Outcome[T]:
    value: T
    source: str  # hangi deneme cevap verdi: "primary" | "cloud" | "deterministic"
    fallback_used: bool  # birincil LLM dışında bir kaynak kullanıldıysa True


def run_with_fallback[T](
    settings: AISettings,
    *,
    operation: str,
    attempts: Sequence[tuple[str, Callable[[], T]]],
    deterministic: Callable[[], T],
) -> Outcome[T]:
    """`attempts` sırayla denenir; ilk deneme birincil kabul edilir."""
    if settings.mock_mode:
        log.info("ai_fallback op=%s source=%s reason=mock_mode", operation, DETERMINISTIC)
        return Outcome(deterministic(), DETERMINISTIC, fallback_used=True)

    last_error: AIError | None = None
    for index, (name, call) in enumerate(attempts):
        try:
            value = call()
        except AIError as exc:
            log.warning(
                "ai_attempt_failed op=%s attempt=%s error=%s code=%s",
                operation,
                name,
                type(exc).__name__,
                exc.code.value,
            )
            if settings.strict_ai:
                raise
            last_error = exc
            continue
        if index > 0:
            log.info("ai_fallback op=%s source=%s", operation, name)
        return Outcome(value, name, fallback_used=index > 0)

    if settings.deterministic_fallback_allowed:
        reason = type(last_error).__name__ if last_error else "no_attempts"
        log.info("ai_fallback op=%s source=%s reason=%s", operation, DETERMINISTIC, reason)
        return Outcome(deterministic(), DETERMINISTIC, fallback_used=True)

    if last_error is not None:
        raise last_error
    raise ValueError("deterministik yedek kapalıyken en az bir deneme gerekli")
