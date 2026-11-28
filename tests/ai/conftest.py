import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "live: yerel Ollama ile isteğe bağlı sentetik prova")


@pytest.fixture(autouse=True)
def _memory_storage_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """AI testleri hiçbir zaman gerçek veritabanına yazmaz.

    `app.dependencies.build_backend()` DATABASE_URL tanımlıysa Postgres deposunu seçer;
    kabukta açık kalan bir DATABASE_URL testlerin `stu_ece_8a` kanıtı yazmasına yol açardı
    (denetim bulgusu). Testler bellek deposuyla çalışır.
    """
    monkeypatch.delenv("DATABASE_URL", raising=False)
