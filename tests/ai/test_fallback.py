"""SEMRA-AI-01/05: timeout ve AI hataları mod-duyarlı biçimde fallback'e düşer."""

from __future__ import annotations

import logging
from collections.abc import Callable

import pytest
from app.ai.config import AISettings
from app.ai.errors import AIInvalidOutputError, AITimeoutError, AIUnavailableError
from app.ai.fallback import DETERMINISTIC, run_with_fallback

OLLAMA = {"LLM_BASE_URL": "http://localhost:11434/v1", "LLM_MODEL": "m"}
STUDENT_TEXT = "Bence geniş kaptaki su daha çok bastırır"


def settings(**flags: str) -> AISettings:
    return AISettings.from_env({**OLLAMA, **flags})


def ok(value: str) -> Callable[[], str]:
    return lambda: value


def fail(exc: Exception) -> Callable[[], str]:
    def _call() -> str:
        raise exc

    return _call


def never_called() -> str:
    raise AssertionError("bu deneme çağrılmamalıydı")


def test_primary_success_is_not_a_fallback() -> None:
    out = run_with_fallback(
        settings(), operation="chat", attempts=[("primary", ok("llm"))], deterministic=never_called
    )
    assert (out.value, out.source, out.fallback_used) == ("llm", "primary", False)


def test_timeout_falls_back_to_deterministic_by_default() -> None:
    out = run_with_fallback(
        settings(),
        operation="chat",
        attempts=[("primary", fail(AITimeoutError("t")))],
        deterministic=ok("det"),
    )
    assert (out.value, out.source, out.fallback_used) == ("det", DETERMINISTIC, True)


def test_chain_tries_cloud_before_deterministic() -> None:
    out = run_with_fallback(
        settings(),
        operation="chat",
        attempts=[("primary", fail(AIUnavailableError("u"))), ("cloud", ok("cloud"))],
        deterministic=never_called,
    )
    assert (out.value, out.source, out.fallback_used) == ("cloud", "cloud", True)


def test_all_llm_attempts_fail_then_deterministic() -> None:
    out = run_with_fallback(
        settings(),
        operation="evaluate",
        attempts=[
            ("primary", fail(AITimeoutError("t"))),
            ("cloud", fail(AIInvalidOutputError("i"))),
        ],
        deterministic=ok("det"),
    )
    assert out.source == DETERMINISTIC
    assert out.fallback_used is True


def test_mock_mode_never_calls_any_model() -> None:
    out = run_with_fallback(
        AISettings.from_env({"MOCK_MODE": "true"}),
        operation="chat",
        attempts=[("primary", never_called)],
        deterministic=ok("det"),
    )
    assert (out.value, out.source, out.fallback_used) == ("det", DETERMINISTIC, True)


def test_mock_mode_wins_over_strict_ai() -> None:
    # Bilinçli tasarım: MOCK_MODE model çağrısını tamamen kapatır; STRICT_AI yalnız
    # gerçek model hatalarının yedeğe düşmesini engeller.
    out = run_with_fallback(
        AISettings.from_env({"MOCK_MODE": "true", "STRICT_AI": "true"}),
        operation="chat",
        attempts=[("primary", never_called)],
        deterministic=ok("det"),
    )
    assert out.source == DETERMINISTIC


def test_strict_ai_raises_first_error_without_trying_others() -> None:
    with pytest.raises(AITimeoutError):
        run_with_fallback(
            settings(STRICT_AI="true"),
            operation="chat",
            attempts=[("primary", fail(AITimeoutError("t"))), ("cloud", never_called)],
            deterministic=never_called,
        )


def test_demo_fallback_off_raises_last_error() -> None:
    with pytest.raises(AIInvalidOutputError):
        run_with_fallback(
            settings(DEMO_FALLBACK="false"),
            operation="chat",
            attempts=[
                ("primary", fail(AITimeoutError("t"))),
                ("cloud", fail(AIInvalidOutputError("i"))),
            ],
            deterministic=never_called,
        )


def test_programming_errors_are_not_swallowed() -> None:
    with pytest.raises(KeyError):
        run_with_fallback(
            settings(),
            operation="chat",
            attempts=[("primary", fail(KeyError("bug")))],
            deterministic=never_called,
        )


def test_deterministic_failure_propagates() -> None:
    with pytest.raises(RuntimeError):
        run_with_fallback(
            settings(),
            operation="chat",
            attempts=[("primary", fail(AITimeoutError("t")))],
            deterministic=fail(RuntimeError("det broke")),
        )


def test_no_attempts_uses_deterministic_when_allowed() -> None:
    out = run_with_fallback(settings(), operation="chat", attempts=[], deterministic=ok("det"))
    assert out.source == DETERMINISTIC


def test_no_attempts_and_no_fallback_is_a_programming_error() -> None:
    with pytest.raises(ValueError, match="deneme"):
        run_with_fallback(
            settings(DEMO_FALLBACK="false"), operation="chat", attempts=[], deterministic=ok("x")
        )


def test_timeout_and_invalid_json_are_logged_as_distinct_classes_without_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="kiko.ai")
    run_with_fallback(
        settings(),
        operation="chat",
        attempts=[
            ("primary", fail(AITimeoutError(f"t {STUDENT_TEXT}"))),
            ("cloud", fail(AIInvalidOutputError("i"))),
        ],
        deterministic=ok("det"),
    )
    joined = "\n".join(r.getMessage() for r in caplog.records)
    assert "error=AITimeoutError code=ai_timeout" in joined
    assert "error=AIInvalidOutputError code=ai_invalid_output" in joined
    assert STUDENT_TEXT not in joined
