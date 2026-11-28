"""Container healthcheck (Dockerfile HEALTHCHECK). Exit 0 = healthy.

`/api/health` always answers 200 so the UI can show *which* part is down.
The container, however, is only useful if its data store works: a
`database: unavailable` component makes the container unhealthy. An unavailable
AI does not — restarting the API cannot bring Ollama back, and the deterministic
fallback keeps the demo running.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from typing import Any

URL = "http://127.0.0.1:8000/api/health"


def is_healthy(body: dict[str, Any]) -> bool:
    components = body.get("components") or {}
    return components.get("api") == "ok" and components.get("database") not in (
        None,
        "unavailable",
    )


def main(url: str = URL, timeout: float = 2.5) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = json.load(resp)
    except Exception:
        return 1
    return 0 if is_healthy(body) else 1


if __name__ == "__main__":
    sys.exit(main())
