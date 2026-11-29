"""AI yapılandırması — env'den okunur, kodda model adı veya URL yoktur (SEMRA-AI-01).

Env değişkenleri:
    MOCK_MODE              true → model çağrısı yok, deterministik yol (varsayılan: false)
    DEMO_FALLBACK          true → model hatası/timeout sonrası deterministik yol (varsayılan: true)
    STRICT_AI              true → otomatik fallback yok, hata görünür (DEMO_FALLBACK'i ezer;
                           MOCK_MODE'u ezmez: mock'ta model hiç çağrılmaz)
    LLM_BASE_URL           OpenAI uyumlu uç (MOCK_MODE dışında zorunlu)
                           ör. Ollama: http://localhost:11434/v1
    LLM_MODEL              model adı, ör. qwen3:8b (MOCK_MODE dışında zorunlu)
    LLM_API_KEY            opsiyonel (Ollama gerektirmez)
    LLM_EXTRA_BODY         opsiyonel JSON nesnesi; isteğe eklenir (ör. thinking kapatma parametresi)
    LLM_TIMEOUT_S          saniye, 0 < t <= 120 (varsayılan: 20)
    LLM_FALLBACK_ENABLED   true → bulut yedeği açık (varsayılan: false; K-006, ekip onayı bekliyor)
    LLM_FALLBACK_BASE_URL  bulut yedeği ucu (https zorunlu)
    LLM_FALLBACK_MODEL     bulut yedeği model adı
    LLM_FALLBACK_API_KEY   bulut yedeği anahtarı (yalnız .env'de; asla commit edilmez)
    LLM_FALLBACK_EXTRA_BODY  opsiyonel JSON nesnesi
    EVALUATOR_LLM          true → kanıt önerisi için LLM evaluator çağrılır (varsayılan: false;
                           K-014: demoda kanıt ve gerekçe kural tabanlı, LLM yalnız Kiko sohbetinde)
    EVIDENCE_HINT_DOWNGRADE  true → ipucuyla çözülen bağımsız oturum `assisted` kanıt olur (K-013).
                           Varsayılan true (PR #9 backend izni verdi). false yalnız eski
                           backend için: tür korunur, öğretmen incelemesi istenir, gerekçede
                           ipucu yazar.
    ASSISTANT_TIMEOUT_S    öğretmen asistanının LLM zaman aşımı (varsayılan 30, en çok 120).
    EMBED_MODEL            öğretmen asistanının kanıt araması için embedding modeli (varsayılan
                           bge-m3; boş → kelime eşleşmesi). LLM_BASE_URL'deki /embeddings ucu.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from urllib.parse import urlparse

from app.ai.errors import AIConfigError

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}

DEFAULT_TIMEOUT_S = 20.0
MAX_TIMEOUT_S = 120.0


@dataclass(frozen=True)
class LLMEndpoint:
    """Bir OpenAI uyumlu uç. `api_key` repr'de gösterilmez."""

    base_url: str
    model: str
    api_key: str | None = field(default=None, repr=False)
    extra_body: Mapping[str, object] = field(default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True)
class AISettings:
    mock_mode: bool
    demo_fallback: bool
    strict_ai: bool
    timeout_s: float
    primary: LLMEndpoint | None
    cloud_fallback: LLMEndpoint | None
    evaluator_llm: bool = False
    evidence_hint_downgrade: bool = True
    # Öğretmen asistanının kanıt araması (RAG) için yerel embedding modeli; LLM_BASE_URL'deki
    # OpenAI uyumlu /embeddings ucu. None → kelime eşleşmesiyle sıralama (K-021, bge-m3 1024 boyut).
    embed_model: str | None = None
    # Öğretmen asistanının LLM zaman aşımı (sn); sohbetinkinden ayrı (canlı ölçüm 6–29 sn).
    assistant_timeout_s: float = 30.0

    @property
    def deterministic_fallback_allowed(self) -> bool:
        """STRICT_AI açıkken otomatik fallback yoktur."""
        return self.demo_fallback and not self.strict_ai

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> AISettings:
        e = os.environ if env is None else env
        mock_mode = _bool(e, "MOCK_MODE", default=False)
        demo_fallback = _bool(e, "DEMO_FALLBACK", default=True)
        strict_ai = _bool(e, "STRICT_AI", default=False)
        timeout_s = _timeout(e)

        primary: LLMEndpoint | None = None
        if not mock_mode:
            primary = _endpoint(e, prefix="LLM_", require_https_for_key=False)

        cloud: LLMEndpoint | None = None
        if _bool(e, "LLM_FALLBACK_ENABLED", default=False):
            cloud = _endpoint(e, prefix="LLM_FALLBACK_", require_https_for_key=True)

        return cls(
            mock_mode=mock_mode,
            demo_fallback=demo_fallback,
            strict_ai=strict_ai,
            timeout_s=timeout_s,
            primary=primary,
            cloud_fallback=cloud,
            evaluator_llm=_bool(e, "EVALUATOR_LLM", default=False),
            evidence_hint_downgrade=_bool(e, "EVIDENCE_HINT_DOWNGRADE", default=True),
            embed_model=None if mock_mode else (e.get("EMBED_MODEL", "bge-m3").strip() or None),
            assistant_timeout_s=_timeout(e, key="ASSISTANT_TIMEOUT_S", default=30.0),
        )


def _bool(env: Mapping[str, str], key: str, *, default: bool) -> bool:
    raw = env.get(key)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise AIConfigError(f"{key} geçersiz: true/false bekleniyor.")


def _timeout(
    env: Mapping[str, str], *, key: str = "LLM_TIMEOUT_S", default: float = DEFAULT_TIMEOUT_S
) -> float:
    raw = env.get(key)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise AIConfigError(f"{key} sayı olmalı.") from exc
    if not 0 < value <= MAX_TIMEOUT_S:
        raise AIConfigError(f"{key} 0 ile {MAX_TIMEOUT_S:g} arasında olmalı.")
    return value


def _endpoint(env: Mapping[str, str], *, prefix: str, require_https_for_key: bool) -> LLMEndpoint:
    base_url = (env.get(f"{prefix}BASE_URL") or "").strip()
    model = (env.get(f"{prefix}MODEL") or "").strip()
    api_key = (env.get(f"{prefix}API_KEY") or "").strip() or None
    if not base_url or not model:
        raise AIConfigError(
            f"{prefix}BASE_URL ve {prefix}MODEL tanımlı olmalı (veya MOCK_MODE=true)."
        )

    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise AIConfigError(f"{prefix}BASE_URL http(s) adresi olmalı.")
    remote = parsed.hostname not in _LOCAL_HOSTS
    if api_key and remote and parsed.scheme != "https":
        raise AIConfigError(
            f"{prefix}BASE_URL: anahtar uzak bir adrese yalnız https ile gönderilir."
        )
    if require_https_for_key and parsed.scheme != "https":
        raise AIConfigError(f"{prefix}BASE_URL https olmalı.")

    return LLMEndpoint(
        base_url=base_url.rstrip("/"),
        model=model,
        api_key=api_key,
        extra_body=MappingProxyType(_json_object(env, f"{prefix}EXTRA_BODY")),
    )


def _json_object(env: Mapping[str, str], key: str) -> dict[str, object]:
    raw = env.get(key)
    if raw is None or not raw.strip():
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIConfigError(f"{key} geçerli JSON olmalı.") from exc
    if not isinstance(value, dict):
        raise AIConfigError(f"{key} bir JSON nesnesi olmalı.")
    reserved = {"model", "messages", "stream"} & value.keys()
    if reserved:
        raise AIConfigError(f"{key} şu alanları ezemez: {', '.join(sorted(reserved))}.")
    return value
