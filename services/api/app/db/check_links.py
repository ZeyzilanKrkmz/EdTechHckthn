"""İçerik bağlantılarını kontrol eder. services/api içinden:

    python -m app.db.check_links                  # data/seeds/content_twins.json
    python -m app.db.check_links liste.csv        # `gercek_url` veya `url` sütunu

Sonuç yalnız bağlantının açılabildiğini söyler; içeriğin uygunluğunu insan onaylar.
Bozuk bağlantı varsa çıkış kodu 1'dir.
"""

from __future__ import annotations

import csv
import json
import sys
from collections.abc import Callable
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

DEFAULT = Path(__file__).resolve().parents[4] / "data" / "seeds" / "content_twins.json"
_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}


def _status(url: str) -> int:
    request = Request(url, headers={"User-Agent": "link-check"})
    try:
        with urlopen(request, timeout=15) as response:
            return response.status
    except HTTPError as error:
        return error.code


def check(url: str, fetch: Callable[[str], int] = _status) -> str:
    """`ok` | `bozuk` | `elle_kontrol` | `yer_tutucu` | `gecersiz`."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return "gecersiz"
    if parts.hostname == "example.org":
        return "yer_tutucu"
    youtube = parts.hostname in _YOUTUBE_HOSTS
    # YouTube sayfası silinmiş videoda da 200 döner; oEmbed gerçek durumu verir.
    target = f"https://www.youtube.com/oembed?format=json&url={quote(url, safe='')}" if youtube else url
    try:
        status = fetch(target)
    except (URLError, TimeoutError, OSError):
        return "elle_kontrol"
    if 200 <= status < 300:
        return "ok"
    if status in (404, 410) or (youtube and status in (400, 401, 403)):
        return "bozuk"
    return "elle_kontrol"


def read_links(path: Path) -> list[tuple[str, str]]:
    if path.suffix == ".json":
        rows = json.loads(path.read_text(encoding="utf-8"))
    else:
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file, delimiter=";"))
    pairs = ((r["content_id"], (r.get("gercek_url") if "gercek_url" in r else r["url"])) for r in rows)
    return [(content_id, url.strip()) for content_id, url in pairs if url and url.strip()]


def main(argv: list[str]) -> int:
    results = [(cid, check(url), url) for cid, url in read_links(Path(argv[0]) if argv else DEFAULT)]
    for content_id, result, url in results:
        print(f"{result:<13} {content_id:<12} {url}")
    return 1 if any(result in ("bozuk", "gecersiz") for _, result, _ in results) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
