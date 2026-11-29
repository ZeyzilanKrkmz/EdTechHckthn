"""Öğretmen asistanı için kanıt araması (RAG, K-021 F4/F5).

Kapsam önce yapılandırılmış olarak daraltılır (sınıf ya da tek öğrenci); kalan belgeler
öğretmenin sorusuna anlamca yakınlığa göre sıralanır. Embedding yerel modelle (bge-m3, 1024
boyut) LLM_BASE_URL'deki OpenAI uyumlu /embeddings ucundan alınır; veri makineden çıkmaz.
Model yoksa ya da hata verirse kelime eşleşmesiyle sıralanır ve bu `ranking` alanında görünür.
Bu modül veritabanına erişmez; pgvector'a taşınınca yalnız `Embedder` kaynağı değişir.
"""

from __future__ import annotations

import json
import logging
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from app.ai.config import AISettings
from app.ai.errors import AIError, AIInvalidOutputError, AITimeoutError, AIUnavailableError
from app.ai.transport import HttpTransport, ResponseTooLargeError, UrllibTransport
from app.simulation.state_machine import fold

log = logging.getLogger("kiko.ai.retrieval")

LEXICAL = "lexical"
EMBEDDING = "embedding"
# Kelime eşleşmesinde anlam taşımayan sözcükler (katlanmış yazımla).
_STOP = frozenset(
    {
        "ve",
        "ile",
        "de",
        "da",
        "bu",
        "su",
        "bir",
        "mi",
        "mu",
        "ne",
        "neden",
        "nasil",
        "icin",
        "gibi",
        "daha",
        "cok",
        "en",
        "hangi",
        "kim",
        "kimler",
        "ogrenci",
        "ogrenciler",
        "sinif",
        "sinifta",
        "ki",
        "ya",
    }
)


class Embedder(Protocol):
    @property
    def name(self) -> str: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Her metin için bir vektör. Hatalar: AITimeoutError, AIUnavailableError,
        AIInvalidOutputError."""
        ...


class OpenAICompatEmbedder:
    """Ollama / OpenAI uyumlu `/embeddings` ucu. Sağlayıcı çıktısı güvenilmez: boyut denetlenir."""

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        timeout_s: float,
        transport: HttpTransport | None = None,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/embeddings"
        self._model = model
        self._timeout_s = timeout_s
        self._transport = transport or UrllibTransport()

    @property
    def name(self) -> str:
        return f"embed:{self._model}"

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        body = json.dumps({"model": self._model, "input": list(texts)}).encode("utf-8")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        started = time.monotonic()
        try:
            resp = self._transport.post(self._url, headers, body, self._timeout_s)
        except TimeoutError as exc:
            raise AITimeoutError("Embedding modeli zaman aşımına uğradı.") from exc
        except ResponseTooLargeError as exc:
            raise AIInvalidOutputError("Embedding yanıtı çok büyük.") from exc
        except (ConnectionError, OSError) as exc:
            raise AIUnavailableError("Embedding modeline ulaşılamadı.") from exc
        if not 200 <= resp.status < 300:
            raise AIUnavailableError(f"Embedding ucu HTTP {resp.status} döndürdü.")
        vectors = _parse_vectors(resp.body, len(texts))
        log.info(
            "embed_call model=%s n=%d dim=%d ms=%d",
            self._model,
            len(texts),
            len(vectors[0]),
            int((time.monotonic() - started) * 1000),
        )
        return vectors


def _parse_vectors(body: bytes, expected: int) -> list[list[float]]:
    try:
        data = json.loads(body)
        items = sorted(data["data"], key=lambda d: d["index"])
        vectors = [[float(x) for x in item["embedding"]] for item in items]
    except (ValueError, KeyError, TypeError) as exc:
        raise AIInvalidOutputError("Embedding yanıtı okunamadı.") from exc
    if len(vectors) != expected or not vectors or len({len(v) for v in vectors}) != 1:
        raise AIInvalidOutputError("Embedding yanıtının boyutu tutarsız.")
    return vectors


def build_embedder(
    settings: AISettings, *, transport: HttpTransport | None = None
) -> Embedder | None:
    if settings.mock_mode or settings.embed_model is None or settings.primary is None:
        return None
    return OpenAICompatEmbedder(
        settings.primary.base_url,
        settings.embed_model,
        timeout_s=settings.timeout_s,
        transport=transport,
    )


@dataclass(frozen=True)
class Doc:
    """Aranabilir birim: bir kanıt ya da hesaplanmış bir olgu. `id` atıf kimliğidir."""

    id: str
    text: str
    student_id: str | None = None


@dataclass(frozen=True)
class Ranked:
    docs: list[Doc]
    ranking: str  # "embedding" | "lexical"


@dataclass
class EvidenceIndex:
    """Belge vektörlerini bellekte tutar (aynı metin tekrar gömülmez)."""

    embedder: Embedder | None = None
    _cache: dict[str, list[float]] = field(default_factory=dict)

    def rank(self, question: str, docs: Sequence[Doc], k: int) -> Ranked:
        if not docs:
            return Ranked([], LEXICAL)
        if self.embedder is not None:
            try:
                return Ranked(self._rank_embedding(question, docs, k), EMBEDDING)
            except AIError as exc:
                # Asistan çalışmaya devam eder; sıralama kelime eşleşmesine düşer (görünür).
                log.warning("embed_failed error=%s code=%s", type(exc).__name__, exc.code.value)
        return Ranked(rank_lexical(question, docs, k), LEXICAL)

    def _rank_embedding(self, question: str, docs: Sequence[Doc], k: int) -> list[Doc]:
        if self.embedder is None:
            raise AIUnavailableError("Embedding modeli yapılandırılmadı.")
        missing = [d.text for d in docs if d.text not in self._cache]
        if missing:
            unique = list(dict.fromkeys(missing))
            for text, vec in zip(unique, self.embedder.embed(unique), strict=True):
                self._cache[text] = vec
        (q,) = self.embedder.embed([question])
        scored = [(cosine(q, self._cache[d.text]), i, d) for i, d in enumerate(docs)]
        scored.sort(key=lambda s: (-s[0], s[1]))
        return [d for _, _, d in scored[:k]]


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise AIInvalidOutputError("Vektör boyutları farklı.")
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b, strict=True)) / (na * nb)


def _tokens(text: str) -> set[str]:
    return {w[:6] for w in fold(text).replace("?", " ").split() if w not in _STOP and len(w) > 2}


def rank_lexical(question: str, docs: Sequence[Doc], k: int) -> list[Doc]:
    """Kök (ilk 6 harf) örtüşmesi; eşitlikte belge sırası korunur (deterministik)."""
    q = _tokens(question)
    scored = [(len(q & _tokens(d.text)), i, d) for i, d in enumerate(docs)]
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [d for _, _, d in scored[:k]]
