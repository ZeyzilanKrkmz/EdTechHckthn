"""Doğrulama listesine süre önerisi yazar. services/api içinden:

    python -m app.db.fetch_durations ../../data/seeds/dogrulama_listesi.csv

- YouTube: resmi Data API v3; anahtar YOUTUBE_API_KEY ortam değişkeninden okunur.
- Okuma yazısı: kelime sayısından TAHMİN.
- Simülasyon, quiz, deney yazısı (ve okunamayan yazı): format bazlı VARSAYILAN.
  Bunlar ölçüm değildir; `gercek_sure_dk` ile üzerine yazılabilir.
- Videoda varsayılan yoktur: videonun gerçek bir uzunluğu vardır.

Yalnız `otomatik_sure_dk` ve `sure_kaynagi` sütunlarını yazar; `gercek_sure_dk`'ya dokunmaz.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
from collections.abc import Callable
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from app.db.csv_list import read_rows, write_rows

MAX_MINUTES = 120  # ContentTwin.duration_min üst sınırı
WORDS_PER_MINUTE = 150  # 8. sınıf için yaklaşık okuma hızı varsayımı
# Ekip varsayımı (dakika); anahtarlar ContentFormat değerleridir.
FORMAT_DEFAULTS = {"interactive_sim": 8, "quiz": 5, "experiment": 10, "reading": 6}
_ISO = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")


def video_id(url: str) -> str | None:
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
    if host == "youtu.be":
        candidate = parts.path.lstrip("/")
    elif host == "youtube.com":
        candidate = parse_qs(parts.query).get("v", [""])[0]
    else:
        return None
    return candidate if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate) else None


def minutes(seconds: float) -> int:
    return max(1, math.ceil(seconds / 60))


def iso_seconds(value: str) -> int | None:
    match = _ISO.match(value)
    if not match:
        return None
    days, hours, mins, secs = (int(g or 0) for g in match.groups())
    total = days * 86400 + hours * 3600 + mins * 60 + secs
    return total or None  # canlı yayınlar P0D döner


def _get(url: str, headers: dict[str, str]) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": "duration-check", **headers}), timeout=15) as r:
        return r.read(2_000_000)


def youtube_durations(ids: list[str], key: str, get: Callable = _get) -> dict[str, int]:
    found: dict[str, int] = {}
    for start in range(0, len(ids), 50):  # API istek başına en çok 50 ID kabul eder
        query = urlencode({"part": "contentDetails", "id": ",".join(ids[start : start + 50])})
        # Anahtar URL'de değil başlıkta: hata mesajı ve loglara düşmez.
        body = get(f"https://www.googleapis.com/youtube/v3/videos?{query}", {"X-goog-api-key": key})
        for item in json.loads(body)["items"]:
            if seconds := iso_seconds(item["contentDetails"]["duration"]):
                found[item["id"]] = minutes(seconds)
    return found


class _Paragraphs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.words = 0

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.depth = 1

    def handle_endtag(self, tag):
        if tag == "p":
            self.depth = 0

    def handle_data(self, data):
        if self.depth:
            self.words += len(data.split())


def reading_minutes(html: str) -> int | None:
    parser = _Paragraphs()
    parser.feed(html)
    # Çok az metin: sayfa içeriği okunamadı demektir, tahmin üretme.
    return minutes(parser.words / WORDS_PER_MINUTE * 60) if parser.words >= 80 else None


def fill(rows: list[dict], key: str | None, get: Callable = _get) -> None:
    ids = {r["content_id"]: video_id(r.get("gercek_url") or "") for r in rows}
    wanted = sorted({v for v in ids.values() if v})
    videos = youtube_durations(wanted, key, get) if key and wanted else {}
    for row in rows:
        url = (row.get("gercek_url") or "").strip()
        fmt = row.get("yeni_format") or row.get("format")
        value, source = None, ""
        if vid := ids[row["content_id"]]:
            value = videos.get(vid)
            source = "youtube_api" if value else ("bulunamadi" if key else "api_anahtari_yok")
        elif url:
            if fmt == "reading" and urlsplit(url).scheme in ("http", "https"):
                try:
                    value = reading_minutes(get(url, {}).decode("utf-8", errors="replace"))
                except OSError:
                    value = None
            source = "okuma_tahmini" if value else "elle"
            if not value and fmt in FORMAT_DEFAULTS:
                value, source = FORMAT_DEFAULTS[fmt], "format_varsayilani"
        if value and value > MAX_MINUTES:
            source += "_sinir_asildi"
        row["otomatik_sure_dk"] = str(value or "")
        row["sure_kaynagi"] = source


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Kullanım: python -m app.db.fetch_durations <liste.csv>")
        return 2
    path = Path(argv[0])
    rows, delimiter = read_rows(path)
    fill(rows, os.environ.get("YOUTUBE_API_KEY"))
    try:
        write_rows(path, rows, delimiter)
    except PermissionError:
        print("Dosya yazılamadı: Excel'de açıksa kapatın.")
        return 1
    for row in rows:
        if row["sure_kaynagi"]:
            print(f"{row['content_id']:<12} {row['otomatik_sure_dk'] or '-':>4}  {row['sure_kaynagi']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
