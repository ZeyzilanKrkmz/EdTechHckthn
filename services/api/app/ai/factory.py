"""Ayarlardan provider zinciri kurar (K-006: Ollama → bulut yedeği → deterministik).

Sıra önemlidir: ilk provider birincildir (`fallback_used=False`); sonrakiler yedektir.
MOCK_MODE'da liste boştur; deterministik yol `run_with_fallback` içinde kalır.
"""

from __future__ import annotations

from app.ai.config import AISettings
from app.ai.openai_compat import OpenAICompatProvider
from app.ai.provider import LLMProvider
from app.ai.transport import HttpTransport

PRIMARY = "primary"
CLOUD = "cloud"


def build_providers(
    settings: AISettings, *, transport: HttpTransport | None = None
) -> list[LLMProvider]:
    providers: list[LLMProvider] = []
    if settings.mock_mode:
        return providers
    if settings.primary is not None:
        providers.append(
            OpenAICompatProvider(
                settings.primary, timeout_s=settings.timeout_s, name=PRIMARY, transport=transport
            )
        )
    if settings.cloud_fallback is not None:
        providers.append(
            OpenAICompatProvider(
                settings.cloud_fallback,
                timeout_s=settings.timeout_s,
                name=CLOUD,
                transport=transport,
            )
        )
    return providers
