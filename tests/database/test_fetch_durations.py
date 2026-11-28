import json

import pytest

from app.db.csv_list import read_rows, write_rows
from app.db.fetch_durations import FORMAT_DEFAULTS, fill, iso_seconds, reading_minutes, video_id
from app.models import ContentFormat

VID = "abcdefghijk"
VIDEO = f"https://www.youtube.com/watch?v={VID}"


@pytest.mark.parametrize(
    ("url", "expected"),
    [(VIDEO, VID), (f"https://youtu.be/{VID}?t=3", VID), ("https://site.test/?v=" + VID, None),
     ("https://www.youtube.com/watch?v=kisa", None), ("", None)],
)
def test_video_id(url, expected):
    assert video_id(url) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [("PT30M5S", 1805), ("PT1H", 3600), ("PT45S", 45), ("P0D", None), ("bozuk", None)],
)
def test_iso_seconds(value, expected):
    assert iso_seconds(value) == expected


def test_reading_estimate_needs_enough_text():
    assert reading_minutes("<p>" + "kelime " * 450 + "</p>") == 3
    assert reading_minutes("<nav>" + "menu " * 450 + "</nav><p>kısa</p>") is None


def _row(content_id, url, fmt="short_video"):
    return {"content_id": content_id, "gercek_url": url, "format": fmt, "gercek_sure_dk": "7"}


def _api(url, headers):
    assert headers == {"X-goog-api-key": "anahtar"} and "anahtar" not in url
    items = [{"id": VID, "contentDetails": {"duration": "PT29M10S"}}]
    return json.dumps({"items": items}).encode()


def test_fill_rounds_up_and_keeps_human_value():
    rows = [_row("a", VIDEO), _row("b", "https://site.test/sim", "interactive_sim"), _row("c", "")]
    fill(rows, "anahtar", _api)
    assert [(r["otomatik_sure_dk"], r["sure_kaynagi"]) for r in rows] == [
        ("30", "youtube_api"), ("8", "format_varsayilani"), ("", ""),
    ]
    assert all(r["gercek_sure_dk"] == "7" for r in rows)


def test_video_never_gets_a_default_and_formats_match_contract():
    rows = [_row("a", VIDEO, "experiment"), _row("b", "https://eba.test/v", "short_video")]
    fill(rows, None)
    assert [(r["otomatik_sure_dk"], r["sure_kaynagi"]) for r in rows] == [
        ("", "api_anahtari_yok"), ("", "elle"),
    ]
    assert set(FORMAT_DEFAULTS) <= {f.value for f in ContentFormat}


def test_unreadable_article_falls_back_to_default():
    def offline(*_):
        raise OSError("ağ yok")

    rows = [_row("a", "https://site.test/yazi", "reading")]
    fill(rows, None, offline)
    assert (rows[0]["otomatik_sure_dk"], rows[0]["sure_kaynagi"]) == ("6", "format_varsayilani")


def test_without_key_no_request_is_made():
    def fail(*_):
        raise AssertionError("istek atılmamalı")

    rows = [_row("a", VIDEO)]
    fill(rows, None, fail)
    assert rows[0]["sure_kaynagi"] == "api_anahtari_yok"


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1254"])
def test_csv_saved_by_excel_is_readable(tmp_path, encoding):
    path = tmp_path / "list.csv"
    path.write_bytes("content_id;not\ncnt_a;şğı\n".encode(encoding))
    rows, delimiter = read_rows(path)
    assert (rows, delimiter) == ([{"content_id": "cnt_a", "not": "şğı"}], ";")
    write_rows(path, rows, delimiter)
    assert read_rows(path)[0] == rows
