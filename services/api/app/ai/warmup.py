"""Demo öncesi model ısınması: `python -m app.ai.warmup` (R-014).

Ölçüm: qwen3:8b soğuk yükleme 40–99 sn, ılık cevap ~3 sn. Isınma yapılmazsa ilk öğrenci
mesajı `LLM_TIMEOUT_S` sınırına takılır ve yedek cevaba düşer. Bu komut aynı ayarlarla
(env) birincil sağlayıcıya bir kez uzun süreli istek atar.

Çıkış kodu: 0 = model ısındı (veya MOCK_MODE), 1 = sağlayıcıya ulaşılamadı / zaman aşımı.
Öğrenci verisi gönderilmez; mesaj sabittir.
"""

from __future__ import annotations

import logging
import sys
import time

from app.ai.config import AISettings
from app.ai.errors import AIInvalidOutputError, AITimeoutError, AIUnavailableError
from app.ai.openai_compat import OpenAICompatProvider
from app.ai.provider import LLMMessage

log = logging.getLogger("kiko.ai.warmup")

WARMUP_TIMEOUT_S = 180.0
_PING = [LLMMessage("user", "Merhaba, tek kelimeyle cevap ver.")]


def warm_up(settings: AISettings, *, timeout_s: float = WARMUP_TIMEOUT_S) -> bool:
    """Birincil sağlayıcıyı ısıtır. True: model cevap verdi (veya mock); False: ulaşılamadı."""
    if settings.mock_mode or settings.primary is None:
        log.info("warmup skipped reason=mock_mode")
        return True
    provider = OpenAICompatProvider(settings.primary, timeout_s=timeout_s, name="warmup")
    started = time.monotonic()
    try:
        provider.chat(_PING, max_tokens=32)
    except AIInvalidOutputError:
        pass  # model yüklendi ve cevap üretti; içerik önemli değil
    except (AITimeoutError, AIUnavailableError) as exc:
        log.error("warmup failed error=%s", type(exc).__name__)
        return False
    log.info("warmup ok model=%s seconds=%.1f", settings.primary.model, time.monotonic() - started)
    return True


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    return 0 if warm_up(AISettings.from_env()) else 1


if __name__ == "__main__":
    sys.exit(main())
