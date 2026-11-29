"""R-014: demo öncesi ısınma komutu."""

from __future__ import annotations

import socket

from app.ai.config import AISettings
from app.ai.warmup import warm_up


def test_mock_mode_skips_warmup() -> None:
    assert warm_up(AISettings.from_env({"MOCK_MODE": "true"})) is True


def test_unreachable_model_reports_failure_fast() -> None:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    settings = AISettings.from_env(
        {"LLM_BASE_URL": f"http://127.0.0.1:{port}/v1", "LLM_MODEL": "qwen3:8b"}
    )
    assert warm_up(settings, timeout_s=2.0) is False
