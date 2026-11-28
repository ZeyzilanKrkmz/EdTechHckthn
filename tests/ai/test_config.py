"""SEMRA-AI-01: AI ayarları env'den okunur; model adı/URL koda gömülü değildir."""

from __future__ import annotations

import pytest
from app.ai.config import DEFAULT_TIMEOUT_S, AISettings
from app.ai.errors import (
    AIConfigError,
    AIError,
    AIInvalidOutputError,
    AITimeoutError,
    AIUnavailableError,
)
from app.models import ErrorCode

OLLAMA = {"LLM_BASE_URL": "http://localhost:11434/v1", "LLM_MODEL": "test-model"}


def test_reads_primary_endpoint_from_env() -> None:
    s = AISettings.from_env(OLLAMA)
    assert s.primary is not None
    assert s.primary.base_url == "http://localhost:11434/v1"
    assert s.primary.model == "test-model"
    assert s.primary.api_key is None
    assert s.cloud_fallback is None


def test_defaults_are_safe_for_demo() -> None:
    s = AISettings.from_env(OLLAMA)
    assert s.mock_mode is False
    assert s.demo_fallback is True
    assert s.strict_ai is False
    assert s.deterministic_fallback_allowed is True
    assert s.timeout_s == DEFAULT_TIMEOUT_S


@pytest.mark.parametrize("missing", ["LLM_BASE_URL", "LLM_MODEL"])
def test_missing_model_or_url_fails_loudly_instead_of_using_hidden_default(missing: str) -> None:
    env = {k: v for k, v in OLLAMA.items() if k != missing}
    with pytest.raises(AIConfigError):
        AISettings.from_env(env)


def test_mock_mode_needs_no_model_config() -> None:
    s = AISettings.from_env({"MOCK_MODE": "true"})
    assert s.mock_mode is True
    assert s.primary is None


def test_strict_ai_disables_automatic_fallback_even_if_demo_fallback_on() -> None:
    s = AISettings.from_env({**OLLAMA, "STRICT_AI": "true", "DEMO_FALLBACK": "true"})
    assert s.deterministic_fallback_allowed is False


@pytest.mark.parametrize(
    ("raw", "expected"), [("1", True), ("YES", True), (" on ", True), ("0", False), ("", False)]
)
def test_bool_parsing(raw: str, expected: bool) -> None:
    assert AISettings.from_env({**OLLAMA, "STRICT_AI": raw}).strict_ai is expected


def test_invalid_bool_is_rejected() -> None:
    with pytest.raises(AIConfigError, match="STRICT_AI"):
        AISettings.from_env({**OLLAMA, "STRICT_AI": "maybe"})


@pytest.mark.parametrize("raw", ["abc", "0", "-1", "121"])
def test_invalid_timeout_is_rejected(raw: str) -> None:
    with pytest.raises(AIConfigError, match="LLM_TIMEOUT_S"):
        AISettings.from_env({**OLLAMA, "LLM_TIMEOUT_S": raw})


def test_timeout_from_env() -> None:
    assert AISettings.from_env({**OLLAMA, "LLM_TIMEOUT_S": "7.5"}).timeout_s == 7.5


@pytest.mark.parametrize("url", ["ftp://x/v1", "localhost:11434", "file:///etc/passwd", "http://"])
def test_non_http_urls_are_rejected(url: str) -> None:
    with pytest.raises(AIConfigError):
        AISettings.from_env({**OLLAMA, "LLM_BASE_URL": url})


def test_api_key_is_not_sent_to_remote_host_over_plain_http() -> None:
    with pytest.raises(AIConfigError, match="https"):
        AISettings.from_env(
            {"LLM_BASE_URL": "http://api.example.com/v1", "LLM_MODEL": "m", "LLM_API_KEY": "k"}
        )


def test_api_key_never_appears_in_repr() -> None:
    s = AISettings.from_env({**OLLAMA, "LLM_API_KEY": "secret-value-123"})
    assert s.primary is not None
    assert s.primary.api_key == "secret-value-123"
    assert "secret-value-123" not in repr(s)


def test_cloud_fallback_is_off_by_default_even_if_configured() -> None:
    env = {
        **OLLAMA,
        "LLM_FALLBACK_BASE_URL": "https://cloud.example.com/v1",
        "LLM_FALLBACK_MODEL": "cloud-model",
        "LLM_FALLBACK_API_KEY": "k",
    }
    assert AISettings.from_env(env).cloud_fallback is None
    enabled = AISettings.from_env({**env, "LLM_FALLBACK_ENABLED": "true"})
    assert enabled.cloud_fallback is not None
    assert enabled.cloud_fallback.model == "cloud-model"


def test_cloud_fallback_requires_https() -> None:
    env = {
        **OLLAMA,
        "LLM_FALLBACK_ENABLED": "true",
        "LLM_FALLBACK_BASE_URL": "http://localhost:9999/v1",
        "LLM_FALLBACK_MODEL": "m",
    }
    with pytest.raises(AIConfigError, match="https"):
        AISettings.from_env(env)


def test_extra_body_is_parsed_and_read_only() -> None:
    s = AISettings.from_env({**OLLAMA, "LLM_EXTRA_BODY": '{"think": false}'})
    assert s.primary is not None
    assert dict(s.primary.extra_body) == {"think": False}
    with pytest.raises(TypeError):
        s.primary.extra_body["x"] = 1  # type: ignore[index]


@pytest.mark.parametrize(
    "raw", ["not json", "[1, 2]", '{"model": "other"}', '{"messages": []}', '{"stream": true}']
)
def test_extra_body_rejects_invalid_or_reserved_keys(raw: str) -> None:
    with pytest.raises(AIConfigError, match="LLM_EXTRA_BODY"):
        AISettings.from_env({**OLLAMA, "LLM_EXTRA_BODY": raw})


def test_trailing_slash_is_normalised() -> None:
    s = AISettings.from_env({**OLLAMA, "LLM_BASE_URL": "http://localhost:11434/v1/"})
    assert s.primary is not None
    assert s.primary.base_url == "http://localhost:11434/v1"


@pytest.mark.parametrize(
    ("exc_type", "code"),
    [
        (AITimeoutError, ErrorCode.ai_timeout),
        (AIInvalidOutputError, ErrorCode.ai_invalid_output),
        (AIUnavailableError, ErrorCode.ai_unavailable),
        (AIConfigError, ErrorCode.ai_unavailable),
    ],
)
def test_errors_carry_contract_error_codes(exc_type: type[AIError], code: ErrorCode) -> None:
    err = exc_type("mesaj")
    assert isinstance(err, AIError)
    assert err.code is code
    assert err.message == "mesaj"
