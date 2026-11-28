"""Shared test defaults for every test package (owner: Zeynep, integration).

`app.dependencies.build_backend()` wires the real Kiko services, which refuse to start
without AI settings (by design, AIConfigError). Tests that only need repositories or
swap in their own AI services get a model-free default. Tests that set the AI env
explicitly are unaffected (setdefault). DATABASE_URL is left alone (tests/database needs it).
"""

import os

os.environ.setdefault("MOCK_MODE", "true")
