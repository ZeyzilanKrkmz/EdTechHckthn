"""OpenAI uyumlu `/chat/completions` provider'ı (K-006).

Ollama (`http://localhost:11434/v1`) ve OpenAI uyumlu bulut sağlayıcıları aynı kodla
konuşulur; fark yalnız `LLMEndpoint` ayarlarındadır.

Loglama: yalnız sağlayıcı adı, model, HTTP durumu, süre ve karakter sayıları.
Prompt, öğrenci mesajı veya model çıktısı asla loglanmaz (AGENTS §11).
"""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Mapping, Sequence

from app.ai.config import LLMEndpoint
from app.ai.errors import AIInvalidOutputError, AITimeoutError, AIUnavailableError
from app.ai.provider import LLMMessage
from app.ai.transport import HttpTransport, ResponseTooLargeError, UrllibTransport

log = logging.getLogger("kiko.ai.provider")

# Qwen3 gibi "thinking" modelleri cevaba <think>...</think> bloğu ekleyebilir.
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_THINK_TAG = re.compile(r"</?think\b", re.IGNORECASE)


class OpenAICompatProvider:
    def __init__(
        self,
        endpoint: LLMEndpoint,
        *,
        timeout_s: float,
        name: str = "primary",
        transport: HttpTransport | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._timeout_s = timeout_s
        self._name = name
        self._transport: HttpTransport = transport or UrllibTransport()

    @property
    def name(self) -> str:
        return self._name

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> str:
        if not messages:
            raise ValueError("messages boş olamaz")
        payload = self._payload(messages, json_schema, temperature, max_tokens)
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._endpoint.api_key:
            headers["Authorization"] = f"Bearer {self._endpoint.api_key}"
        url = f"{self._endpoint.base_url}/chat/completions"

        started = time.monotonic()
        try:
            resp = self._transport.post(
                url, headers, json.dumps(payload).encode("utf-8"), self._timeout_s
            )
        except TimeoutError as exc:
            self._log("timeout", started)
            raise AITimeoutError(f"{self._name} sağlayıcısı zaman aşımına uğradı.") from exc
        except ResponseTooLargeError as exc:
            self._log("too_large", started)
            raise AIInvalidOutputError(f"{self._name} yanıtı çok büyük.") from exc
        except (ConnectionError, OSError) as exc:
            self._log("unreachable", started)
            raise AIUnavailableError(f"{self._name} sağlayıcısına ulaşılamadı.") from exc

        if not 200 <= resp.status < 300:
            # 3xx dahil (yönlendirme izlenmez). Gövde loglanmaz/döndürülmez:
            # prompt'u yankılıyor olabilir.
            self._log(f"http_{resp.status}", started)
            raise AIUnavailableError(f"{self._name} sağlayıcısı HTTP {resp.status} döndürdü.")

        text = self._extract_text(resp.body)
        self._log("ok", started, out_chars=len(text))
        return text

    def _payload(
        self,
        messages: Sequence[LLMMessage],
        json_schema: Mapping[str, object] | None,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, object]:
        payload: dict[str, object] = dict(self._endpoint.extra_body)
        payload.update(
            {
                "model": self._endpoint.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }
        )
        if json_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "kiko_output", "schema": dict(json_schema), "strict": True},
            }
        return payload

    def _extract_text(self, body: bytes) -> str:
        try:
            data = json.loads(body)
            choice = data["choices"][0]
            content = choice["message"]["content"]
            finish_reason = choice.get("finish_reason")
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            raise AIInvalidOutputError(f"{self._name} yanıtı beklenen biçimde değil.") from exc
        if not isinstance(content, str):
            raise AIInvalidOutputError(f"{self._name} yanıtında metin yok.")
        if finish_reason == "length":
            # Token sınırında kesilmiş cevap: yarım cümle veya kapanmamış düşünce olabilir.
            raise AIInvalidOutputError(f"{self._name} yanıtı token sınırında kesildi.")
        text = _THINK_BLOCK.sub("", content).strip()
        if _THINK_TAG.search(text):
            # Kapanmamış/dengesiz düşünce bloğu: modelin iç düşüncesi (doğru cevap dahil)
            # öğrenciye sızmamalı (Sokratik kural, AGENTS §8 SEMRA-AI-02).
            raise AIInvalidOutputError(f"{self._name} yanıtında kapanmamış düşünce bloğu var.")
        if not text:
            raise AIInvalidOutputError(f"{self._name} boş yanıt döndürdü.")
        return text

    def _log(self, outcome: str, started: float, *, out_chars: int = 0) -> None:
        log.info(
            "llm_call provider=%s model=%s outcome=%s ms=%d out_chars=%d",
            self._name,
            self._endpoint.model,
            outcome,
            int((time.monotonic() - started) * 1000),
            out_chars,
        )
