"""Model sarmalayıcıları. Ağır kütüphaneler yalnız kullanıldığında yüklenir."""

from __future__ import annotations

import io
import math
import re
import threading
import wave

SAMPLE_RATE_STT = 16000
MAX_AUDIO_SECONDS = 30

# Whisper'ın sessizlikte/gürültüde ürettiği bilinen uydurma kalıplar.
_HALLUCINATIONS = (
    "izlediğiniz için teşekkür",
    "abone olmayı unutmayın",
    "sesli betimleme",
    "altyazı m.k",
)

_ONES = ("", "birinci", "ikinci", "üçüncü", "dördüncü", "beşinci",
         "altıncı", "yedinci", "sekizinci", "dokuzuncu")
_TENS = ("", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan")
_TENS_ORDINAL = ("", "onuncu", "yirminci", "otuzuncu", "kırkıncı", "ellinci",
                 "altmışıncı", "yetmişinci", "sekseninci", "doksanıncı")
# "8. sınıf": noktadan sonra küçük harf geliyorsa sıra sayısıdır, cümle sonu değil.
_ORDINAL = re.compile(r"\b([1-9]\d?)\.(?=\s+[a-zçğıöşü])")


class AudioError(ValueError):
    """Ses çözülemedi veya sınır dışında."""


def _ordinal(number: int) -> str:
    tens, ones = divmod(number, 10)
    if ones == 0:
        return _TENS_ORDINAL[tens]
    return f"{_TENS[tens]} {_ONES[ones]}".strip()


def spell_ordinals(text: str) -> str:
    return _ORDINAL.sub(lambda m: _ordinal(int(m.group(1))), text)


def is_hallucination(text: str) -> bool:
    lowered = text.replace("I", "ı").replace("İ", "i").lower()
    if not re.search(r"[a-zçğıöşü0-9]", lowered):
        return True
    return any(phrase in lowered for phrase in _HALLUCINATIONS)


def confidence_of(segments) -> float:
    """Süre ağırlıklı 0..1 güven: exp(avg_logprob) * konuşma olasılığı."""
    total = score = 0.0
    for segment in segments:
        duration = max(segment.end - segment.start, 0.01)
        score += math.exp(segment.avg_logprob) * (1.0 - segment.no_speech_prob) * duration
        total += duration
    return round(min(max(score / total, 0.0), 1.0), 3) if total else 0.0


class TextToSpeech:
    def __init__(self) -> None:
        self._model = None
        self._lock = threading.Lock()

    def warm_up(self) -> None:
        self.synthesize("Merhaba, ben Kiko.")

    def synthesize(self, text: str) -> bytes:
        import numpy as np

        with self._lock:
            if self._model is None:
                from ema_lightning import EMA

                self._model = EMA(device="cpu")
            speech = self._model.say(spell_ordinals(text), seed=7)
        pcm = (np.clip(speech.audio, -1, 1) * 32767).astype("<i2").tobytes()
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(speech.sample_rate)
            out.writeframes(pcm)
        return buffer.getvalue()


class SpeechToText:
    def __init__(self, model_name: str) -> None:
        self._name = model_name
        self._model = None
        self._lock = threading.Lock()

    def _load(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self._name, device="cpu", compute_type="int8")
        return self._model

    def warm_up(self) -> None:
        with self._lock:
            self._load()

    def transcribe(self, data: bytes) -> tuple[str, float]:
        from faster_whisper.audio import decode_audio

        try:
            audio = decode_audio(io.BytesIO(data), sampling_rate=SAMPLE_RATE_STT)
        except Exception:
            raise AudioError("Ses dosyası okunamadı.") from None
        if audio.size == 0:
            raise AudioError("Ses kaydı boş.")
        if audio.size > MAX_AUDIO_SECONDS * SAMPLE_RATE_STT:
            raise AudioError(f"Ses kaydı en fazla {MAX_AUDIO_SECONDS} saniye olabilir.")
        with self._lock:
            segments = list(self._load().transcribe(
                audio, language="tr", vad_filter=True, beam_size=5,
                condition_on_previous_text=False,
            )[0])
        text = " ".join(s.text.strip() for s in segments).strip()
        if is_hallucination(text):
            return "", 0.0
        return text, confidence_of(segments)
