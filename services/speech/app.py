"""Kiko ses servisi: TTS (Kiko konuşur) ve STT (öğrenci konuşur).

API'den ve veritabanından bağımsızdır. Ses ve metin saklanmaz, loglanmaz.
Çalıştırma: README.md
"""

from __future__ import annotations

import hashlib
import os
import threading
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from engines import AudioError, SpeechToText, TextToSpeech

MAX_TEXT = 500
MAX_AUDIO_BYTES = 5 * 1024 * 1024
TTS_CACHE_SIZE = 64  # Kiko cümleleri tekrarlar; anahtar metnin özetidir, metin tutulmaz
RETRY_MESSAGES = {
    "quiet": "Sesin çok kısık geliyor. Mikrofon seviyesini yükseltip ya da yaklaşıp tekrar dener misin?",
    "silence": "Konuşma duyamadım. Kayda bastıktan bir an sonra konuşmaya başlar mısın?",
    "ok": "Dediğinden emin olamadım. Biraz daha yavaş ve net tekrar eder misin?",
}
STATIC = Path(__file__).parent / "static"


class SpeakRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=MAX_TEXT)


class Transcript(BaseModel):
    accepted: bool
    text: str  # accepted=false ise boş: güvenilmeyen metin öğrenciye yazılmaz
    confidence: float
    message: str | None = None


def create_app(tts: TextToSpeech, stt: SpeechToText, min_confidence: float) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        tts.warm_up()  # ilk istek bekletmesin
        stt.warm_up()
        yield

    app = FastAPI(title="Kiko Speech", lifespan=lifespan)
    origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in origins.split(",") if o.strip()],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    cache: OrderedDict[str, bytes] = OrderedDict()
    cache_lock = threading.Lock()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/tts", response_class=Response)
    def speak(body: SpeakRequest) -> Response:
        key = hashlib.sha256(body.text.encode()).hexdigest()
        with cache_lock:
            audio = cache.get(key)
        if audio is None:
            audio = tts.synthesize(body.text)
            with cache_lock:
                cache[key] = audio
                while len(cache) > TTS_CACHE_SIZE:
                    cache.popitem(last=False)
        return Response(audio, media_type="audio/wav")

    @app.post("/stt")
    def transcribe(audio: UploadFile = File(...)) -> Transcript:
        data = audio.file.read(MAX_AUDIO_BYTES + 1)
        if not data:
            raise HTTPException(422, "Ses kaydı boş.")
        if len(data) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Ses kaydı çok büyük.")
        try:
            text, confidence, hint = stt.transcribe(data)
        except AudioError as exc:
            raise HTTPException(422, str(exc)) from None
        if not text or confidence < min_confidence:
            return Transcript(accepted=False, text="", confidence=confidence, message=RETRY_MESSAGES[hint])
        return Transcript(accepted=True, text=text[:MAX_TEXT], confidence=confidence)

    @app.get("/")
    def demo_page() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    return app


def build_app() -> FastAPI:
    """uvicorn fabrikası: uvicorn app:build_app --factory"""
    return create_app(
        TextToSpeech(),
        SpeechToText(os.environ.get("STT_MODEL", "turbo")),
        float(os.environ.get("STT_MIN_CONFIDENCE", "0.6")),
    )
