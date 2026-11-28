"""AI component health for /api/health (backend side; the AI layer stays HTTP-free).

    MOCK_MODE                      -> mock        (no model is called by design)
    model endpoint answers         -> ok
    model down, fallback allowed   -> degraded    (Kiko keeps working on deterministic replies)
    model down, STRICT_AI          -> unavailable (requests will fail)

The probe is a cheap GET <base_url>/models with a short timeout, cached briefly so the
Docker healthcheck does not hammer the model server. It never sends student data.
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request

from app.ai.config import AISettings
from app.models import ComponentHealth

PROBE_TIMEOUT_S = 1.5
CACHE_S = 5.0


class StaticHealth:
    def __init__(self, value: ComponentHealth) -> None:
        self._value = value

    def health(self) -> ComponentHealth:
        return self._value


class AIHealthProbe:
    def __init__(self, settings: AISettings) -> None:
        self._s = settings
        self._cached: tuple[float, ComponentHealth] | None = None

    def health(self) -> ComponentHealth:
        if self._s.mock_mode or self._s.primary is None:
            return ComponentHealth.mock
        now = time.monotonic()
        if self._cached and now - self._cached[0] < CACHE_S:
            return self._cached[1]
        value = ComponentHealth.ok if self._reachable() else self._down_state()
        self._cached = (now, value)
        return value

    def _down_state(self) -> ComponentHealth:
        if self._s.deterministic_fallback_allowed:
            return ComponentHealth.degraded
        return ComponentHealth.unavailable

    def _reachable(self) -> bool:
        primary = self._s.primary
        assert primary is not None
        req = urllib.request.Request(primary.base_url.rstrip("/") + "/models", method="GET")  # noqa: S310
        if primary.api_key:
            req.add_header("Authorization", f"Bearer {primary.api_key}")
        try:
            with urllib.request.urlopen(req, timeout=PROBE_TIMEOUT_S) as resp:  # noqa: S310
                status: int = resp.status
                return 200 <= status < 300
        except (urllib.error.URLError, OSError, ValueError):
            return False
