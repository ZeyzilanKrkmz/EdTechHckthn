"""Ses servisi: doğrulama ve güven kuralları (modeller sahte)."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services" / "speech"))

import app as speech_app  # noqa: E402
from engines import AudioError, confidence_of, is_hallucination, spell_ordinals  # noqa: E402


class FakeTts:
    def __init__(self):
        self.texts = []

    def warm_up(self):
        pass

    def synthesize(self, text):
        self.texts.append(text)
        return b"RIFF-sahte"


class FakeStt:
    result = ("Basınç derinliğe bağlıdır.", 0.9, "ok")

    def warm_up(self):
        pass

    def transcribe(self, data):
        if data == b"bozuk":
            raise AudioError("Ses dosyası okunamadı.")
        return self.result


@pytest.fixture
def fakes():
    return FakeTts(), FakeStt()


@pytest.fixture
def client(fakes):
    with TestClient(speech_app.create_app(*fakes, min_confidence=0.6)) as test_client:
        yield test_client


def _upload(client, data):
    return client.post("/stt", files={"audio": ("kayit", data)})


def test_health_and_demo_page(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert "Kiko ses denemesi" in client.get("/").text


def test_tts_returns_wav_with_trimmed_text(client, fakes):
    response = client.post("/tts", json={"text": "  Merhaba  "})
    assert response.status_code == 200 and response.headers["content-type"] == "audio/wav"
    assert fakes[0].texts[-1] == "Merhaba"


def test_tts_reuses_audio_for_the_same_sentence(client, fakes):
    client.post("/tts", json={"text": "Tekrar"})
    before = len(fakes[0].texts)
    assert client.post("/tts", json={"text": "Tekrar"}).status_code == 200
    assert len(fakes[0].texts) == before


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "   "}, {"text": None},
                                  {"text": "a" * 501}, {"text": "a", "x": 1}])
def test_tts_rejects_invalid_text(client, body):
    assert client.post("/tts", json=body).status_code == 422


def test_stt_accepts_confident_text(client):
    assert _upload(client, b"ses").json() == {
        "accepted": True, "text": "Basınç derinliğe bağlıdır.", "confidence": 0.9, "message": None}


@pytest.mark.parametrize("result", [("Yanlış olabilir", 0.59, "ok"), ("", 0.99, "silence"), ("", 0.0, "quiet")])
def test_stt_never_returns_untrusted_text(client, fakes, result):
    fakes[1].result = result
    body = _upload(client, b"ses").json()
    assert body["accepted"] is False and body["text"] == ""
    assert body["message"] == speech_app.RETRY_MESSAGES[result[2]]


@pytest.mark.parametrize(("data", "status"), [(b"", 422), (b"bozuk", 422),
                                              (b"x" * (speech_app.MAX_AUDIO_BYTES + 1), 413)])
def test_stt_rejects_bad_audio(client, data, status):
    assert _upload(client, data).status_code == status


def test_stt_requires_file(client):
    assert client.post("/stt").status_code == 422


@pytest.mark.parametrize(("text", "expected"), [
    ("8. sınıfta", "sekizinci sınıfta"),
    ("10. soru", "onuncu soru"),
    ("21. yüzyıl", "yirmi birinci yüzyıl"),
    ("Puanın 35. Harika!", "Puanın 35. Harika!"),  # cümle sonu
    ("35'ten 70'e", "35'ten 70'e"),
])
def test_spell_ordinals(text, expected):
    assert spell_ordinals(text) == expected


@pytest.mark.parametrize("text", ["İzlediğiniz için teşekkür ederim.", "... ... ...", ""])
def test_known_hallucinations_are_dropped(text):
    assert is_hallucination(text)


def test_normal_answer_is_not_a_hallucination():
    assert not is_hallucination("Basınç derinliğe bağlıdır.")


def test_confidence():
    segment = SimpleNamespace(start=0.0, end=2.0, avg_logprob=0.0, no_speech_prob=0.25)
    assert confidence_of([segment]) == 0.75
    assert confidence_of([]) == 0.0
