"""SEMRA-AI-01: AI kodu DB, repository, route veya FastAPI'ye doğrudan erişemez."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from app.ai.openai_compat import OpenAICompatProvider
from app.ai.provider import LLMProvider

APP = Path(__file__).resolve().parents[2] / "services" / "api" / "app"
AI_DIRS = [APP / "ai", APP / "simulation"]

FORBIDDEN_PREFIXES = (
    "app.db",
    "app.repositories",
    "app.routers",
    "app.dependencies",
    "app.main",
    "app.errors",  # FastAPI'ye bağlı; çeviri backend'de
    "app.orchestration.services",
    "app.orchestration.fakes",
    "fastapi",
    "starlette",
    "sqlalchemy",
    "psycopg",
    "psycopg2",
    "asyncpg",
    "pgvector",
)


def _py_files() -> list[Path]:
    return sorted(p for d in AI_DIRS if d.exists() for p in d.rglob("*.py"))


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
    return names


def test_ai_package_exists_and_is_scanned() -> None:
    assert _py_files(), "taranacak AI dosyası bulunamadı; yol yanlış olabilir"


@pytest.mark.parametrize("path", _py_files(), ids=lambda p: str(p.relative_to(APP)))
def test_ai_module_has_no_forbidden_imports(path: Path) -> None:
    bad = [
        name
        for name in _imports(path)
        if any(name == f or name.startswith(f + ".") for f in FORBIDDEN_PREFIXES)
    ]
    assert not bad, f"{path.name} yasaklı import içeriyor: {bad}"


def test_relative_imports_are_not_used() -> None:
    # Göreli importlar sınır taramasını atlatabilir; mutlak import zorunlu.
    for path in _py_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        rel = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.level > 0]
        assert not rel, f"{path.name} göreli import kullanıyor"


def test_openai_compat_provider_satisfies_protocol() -> None:
    # mypy --strict bu atamayı yapısal olarak doğrular; çalışma zamanında da örneklenebilir olmalı.
    from types import MappingProxyType

    from app.ai.config import LLMEndpoint

    provider: LLMProvider = OpenAICompatProvider(
        LLMEndpoint("http://localhost:11434/v1", "m", None, MappingProxyType({})), timeout_s=1.0
    )
    assert provider.name == "primary"
