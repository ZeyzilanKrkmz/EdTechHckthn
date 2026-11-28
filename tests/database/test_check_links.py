from urllib.error import URLError

import pytest

from app.db.check_links import check, read_links

YOUTUBE = "https://www.youtube.com/watch?v=abc"


@pytest.mark.parametrize(
    ("url", "status", "expected"),
    [
        ("https://site.test/a", 200, "ok"),
        ("https://site.test/a", 404, "bozuk"),
        ("https://site.test/a", 403, "elle_kontrol"),  # bot engeli olabilir
        ("https://site.test/a", 500, "elle_kontrol"),
        (YOUTUBE, 200, "ok"),
        (YOUTUBE, 401, "bozuk"),
        (YOUTUBE, 404, "bozuk"),
    ],
)
def test_status_mapping(url, status, expected):
    assert check(url, lambda _: status) == expected


def test_youtube_is_checked_through_oembed():
    seen = []
    check(YOUTUBE, lambda target: seen.append(target) or 200)
    assert seen[0].startswith("https://www.youtube.com/oembed?")


def test_no_request_for_invalid_or_placeholder():
    def fail(_):
        raise AssertionError("istek atılmamalı")

    assert check("file:///etc/passwd", fail) == "gecersiz"
    assert check("https://example.org/sivi-01", fail) == "yer_tutucu"


def test_network_error_is_not_reported_as_broken():
    def offline(_):
        raise URLError("ağ yok")

    assert check("https://site.test/a", offline) == "elle_kontrol"


def test_csv_without_candidate_is_skipped(tmp_path):
    path = tmp_path / "list.csv"
    path.write_text("content_id;gercek_url\ncnt_a;https://site.test/a\ncnt_b;\n", encoding="utf-8")
    assert read_links(path) == [("cnt_a", "https://site.test/a")]
