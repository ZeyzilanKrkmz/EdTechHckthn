"""SEMRA-AI-01: OpenAI uyumlu provider, sahte taşıma katmanıyla (ağ yok)."""

from __future__ import annotations

import contextlib
import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

import pytest
from app.ai.config import LLMEndpoint
from app.ai.errors import AIInvalidOutputError, AITimeoutError, AIUnavailableError
from app.ai.openai_compat import OpenAICompatProvider
from app.ai.provider import LLMMessage
from app.ai.transport import HttpResponse, ResponseTooLargeError

STUDENT_TEXT = "Bence geniş kaptaki su daha çok bastırır"
MSGS = [LLMMessage("system", "Sen Kiko'sun."), LLMMessage("user", STUDENT_TEXT)]


def ok_body(content: object) -> bytes:
    return json.dumps(
        {"choices": [{"message": {"role": "assistant", "content": content}}]}
    ).encode()


@dataclass
class FakeTransport:
    response: HttpResponse | None = None
    raises: BaseException | None = None
    calls: list[dict[str, object]] = field(default_factory=list)

    def post(
        self, url: str, headers: Mapping[str, str], body: bytes, timeout_s: float
    ) -> HttpResponse:
        self.calls.append(
            {"url": url, "headers": dict(headers), "body": json.loads(body), "timeout_s": timeout_s}
        )
        if self.raises is not None:
            raise self.raises
        assert self.response is not None
        return self.response


def make(
    transport: FakeTransport,
    *,
    api_key: str | None = None,
    extra: Mapping[str, object] | None = None,
) -> OpenAICompatProvider:
    endpoint = LLMEndpoint(
        base_url="http://localhost:11434/v1",
        model="test-model",
        api_key=api_key,
        extra_body=MappingProxyType(dict(extra or {})),
    )
    return OpenAICompatProvider(endpoint, timeout_s=3.0, transport=transport)


def test_sends_openai_compatible_request_and_returns_text() -> None:
    t = FakeTransport(HttpResponse(200, ok_body("Merhaba, sence neden?")))
    assert make(t).chat(MSGS, temperature=0.2, max_tokens=100) == "Merhaba, sence neden?"
    call = t.calls[0]
    assert call["url"] == "http://localhost:11434/v1/chat/completions"
    assert call["timeout_s"] == 3.0
    body = call["body"]
    assert isinstance(body, dict)
    assert body["model"] == "test-model"
    assert body["stream"] is False
    assert body["temperature"] == 0.2
    assert body["max_tokens"] == 100
    assert body["messages"] == [
        {"role": "system", "content": "Sen Kiko'sun."},
        {"role": "user", "content": STUDENT_TEXT},
    ]
    assert "response_format" not in body


def test_json_schema_is_sent_as_structured_output() -> None:
    t = FakeTransport(HttpResponse(200, ok_body('{"a": 1}')))
    schema = {"type": "object", "properties": {"a": {"type": "integer"}}}
    make(t).chat(MSGS, json_schema=schema)
    body = t.calls[0]["body"]
    assert isinstance(body, dict)
    assert body["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "kiko_output", "schema": schema, "strict": True},
    }


def test_extra_body_is_merged_but_cannot_override_core_fields() -> None:
    t = FakeTransport(HttpResponse(200, ok_body("x?")))
    make(t, extra={"think": False, "temperature": 0.9}).chat(MSGS, temperature=0.0)
    body = t.calls[0]["body"]
    assert isinstance(body, dict)
    assert body["think"] is False
    assert body["temperature"] == 0.0  # çağrı parametresi kazanır


def test_authorization_header_only_when_key_set() -> None:
    t1 = FakeTransport(HttpResponse(200, ok_body("x")))
    make(t1).chat(MSGS)
    headers1 = t1.calls[0]["headers"]
    assert isinstance(headers1, dict)
    assert "Authorization" not in headers1

    t2 = FakeTransport(HttpResponse(200, ok_body("x")))
    make(t2, api_key="k-123").chat(MSGS)
    headers2 = t2.calls[0]["headers"]
    assert isinstance(headers2, dict)
    assert headers2["Authorization"] == "Bearer k-123"


def test_think_block_is_stripped() -> None:
    t = FakeTransport(HttpResponse(200, ok_body("<think>\niç ses\n</think>\n\nDerinlik mi?")))
    assert make(t).chat(MSGS) == "Derinlik mi?"


def body_with(content: str, finish_reason: str | None) -> bytes:
    return json.dumps(
        {"choices": [{"message": {"content": content}, "finish_reason": finish_reason}]}
    ).encode()


LEAK = "Öğrenci yanılıyor; doğru cevap: basınç yalnız derinliğe ve yoğunluğa bağlıdır"


@pytest.mark.parametrize(
    "body",
    [
        body_with(f"<think>\n{LEAK}", "length"),  # token sınırında kesilmiş düşünce
        body_with(f"<think>\n{LEAK}", "stop"),  # kapanmamış düşünce
        body_with(f"<THINK>\n{LEAK}", None),  # büyük harf, kapanmamış
        body_with(f"{LEAK}</think> Derinlik mi?", "stop"),  # yalnız kapanış etiketi
        body_with("Peki derinlik", "length"),  # yarım cümle
    ],
)
def test_truncated_or_unclosed_thinking_never_reaches_student(body: bytes) -> None:
    with pytest.raises(AIInvalidOutputError):
        make(FakeTransport(HttpResponse(200, body))).chat(MSGS)


def test_uppercase_closed_think_block_is_stripped() -> None:
    t = FakeTransport(HttpResponse(200, body_with("<THINK>iç</THINK> Derinlik mi?", "stop")))
    assert make(t).chat(MSGS) == "Derinlik mi?"


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_redirect_status_is_not_accepted_as_model_output(status: int) -> None:
    t = FakeTransport(HttpResponse(status, ok_body("Derinlik mi?")))
    with pytest.raises(AIUnavailableError):
        make(t).chat(MSGS)


def test_oversized_response_maps_to_invalid_output() -> None:
    with pytest.raises(AIInvalidOutputError):
        make(FakeTransport(raises=ResponseTooLargeError())).chat(MSGS)


def test_timeout_maps_to_ai_timeout_error() -> None:
    t = FakeTransport(raises=TimeoutError())
    with pytest.raises(AITimeoutError):
        make(t).chat(MSGS)


@pytest.mark.parametrize("exc", [ConnectionError("refused"), OSError("network down")])
def test_connection_problems_map_to_ai_unavailable(exc: BaseException) -> None:
    with pytest.raises(AIUnavailableError):
        make(FakeTransport(raises=exc)).chat(MSGS)


@pytest.mark.parametrize("status", [400, 401, 404, 429, 500, 503])
def test_http_errors_map_to_ai_unavailable_without_echoing_body(status: int) -> None:
    echoed = json.dumps({"error": f"bad request: {STUDENT_TEXT}"}).encode()
    t = FakeTransport(HttpResponse(status, echoed))
    with pytest.raises(AIUnavailableError) as info:
        make(t).chat(MSGS)
    assert STUDENT_TEXT not in str(info.value)


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"{}",
        b'{"choices": []}',
        b'{"choices": [{"message": {}}]}',
        ok_body(None),
        ok_body(123),
        ok_body("   "),
        ok_body("<think>sadece düşünce</think>"),
    ],
)
def test_malformed_responses_map_to_ai_invalid_output(body: bytes) -> None:
    with pytest.raises(AIInvalidOutputError):
        make(FakeTransport(HttpResponse(200, body))).chat(MSGS)


def test_empty_messages_is_a_programming_error() -> None:
    with pytest.raises(ValueError, match="messages"):
        make(FakeTransport(HttpResponse(200, ok_body("x")))).chat([])


@pytest.mark.parametrize("scenario", ["ok", "timeout", "http_error"])
def test_logs_never_contain_student_text_prompt_or_key(
    scenario: str, caplog: pytest.LogCaptureFixture
) -> None:
    answer = "Peki derinlik neyi değiştirir?"
    t = {
        "ok": FakeTransport(HttpResponse(200, ok_body(answer))),
        "timeout": FakeTransport(raises=TimeoutError()),
        "http_error": FakeTransport(HttpResponse(500, b"boom " + STUDENT_TEXT.encode())),
    }[scenario]
    caplog.set_level(logging.DEBUG, logger="kiko.ai")
    with contextlib.suppress(AITimeoutError, AIUnavailableError):
        make(t, api_key="secret-key-xyz").chat(MSGS)
    assert caplog.records, "her çağrı tek satır metrik logu üretmeli"
    joined = "\n".join(r.getMessage() for r in caplog.records)
    for forbidden in (STUDENT_TEXT, "Sen Kiko'sun.", answer, "secret-key-xyz"):
        assert forbidden not in joined
