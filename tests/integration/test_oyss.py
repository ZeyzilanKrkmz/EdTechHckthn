"""OYSS demo slice (ZEYNEP-BE-07/08/09/11): synthetic MEB OYS reports through the HTTP API.

Acceptance numbers come from docs/specs/oyss-kazanim-gorevler.md.
"""

from __future__ import annotations

import io
import zipfile

import pytest
from fastapi.testclient import TestClient
from oyss_reports import ECE_SCORES, ROSTER, class_reports, report_bytes, with_member, zip_bomb

from app.main import create_app
from app.models import (
    ClassOutcomesResponse,
    ExamConfirmResponse,
    ExamPreviewResponse,
    StudentOutcomesResponse,
)
from app.oyss.analysis import FORBIDDEN_WORDS

CLS = "cls_8a"
ECE = "stu_ece_8a"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(), raise_server_exceptions=False)


def add_class(c: TestClient) -> dict[str, str]:
    """The 23 synthetic classmates (Ece is seeded): exercises POST /api/students."""
    ids = {"Ece Yıldırım": ECE}
    for name in ROSTER[1:]:
        r = c.post("/api/students", json={"full_name": name, "class_id": CLS, "grade": 8})
        assert r.status_code == 201, r.text
        ids[name] = r.json()["student"]["student_id"]
    return ids


def files(items: list[tuple[str, bytes]]) -> list[tuple[str, tuple[str, bytes, str]]]:
    return [("files", (n, d, XLSX)) for n, d in items]


def preview(c: TestClient, items: list[tuple[str, bytes]]) -> ExamPreviewResponse:
    r = c.post("/api/teacher/exams/preview", data={"class_id": CLS}, files=files(items))
    assert r.status_code == 200, r.text
    return ExamPreviewResponse.model_validate(r.json())


def confirm(c: TestClient, items: list[tuple[str, bytes]], shas: list[str]) -> ExamConfirmResponse:
    r = c.post(
        "/api/teacher/exams/confirm", data={"class_id": CLS, "sha256": shas}, files=files(items)
    )
    assert r.status_code == 200, r.text
    return ExamConfirmResponse.model_validate(r.json())


def upload_class(c: TestClient) -> tuple[list[tuple[str, bytes]], ExamConfirmResponse]:
    items = [(n, d) for n, _, d in class_reports()]
    p = preview(c, items)
    return items, confirm(c, items, [row.sha256 for row in p.rows])


def summary(c: TestClient, **params) -> ClassOutcomesResponse:
    r = c.get(f"/api/teacher/classes/{CLS}/outcomes", params=params)
    assert r.status_code == 200, r.text
    return ClassOutcomesResponse.model_validate(r.json())


def by_topic(stats, topic: str):
    return next(s for s in stats if s.topic and s.topic.value == topic)


# ------------------------------------------------------------------ preview (BE-07)


def test_preview_reads_all_reports_and_stores_nothing(client: TestClient) -> None:
    add_class(client)
    p = preview(client, [(n, d) for n, _, d in class_reports()])
    assert p.ready_count == 20 and len(p.rows) == 20
    rows = {r.file_name[-7:-5]: r for r in p.rows}
    assert rows["16"].skipped_questions == [6]
    assert rows["16"].warnings[0].code.value == "blank_score_skipped"
    assert rows["18"].sitting.value == "mazeret"
    assert {r.exam.exam_name for r in p.rows} == {"1. Dönem 1. Ortak Yazılı Sınavı"}
    assert rows["01"].student_id == ECE
    # Nothing stored: no class summary yet.
    assert client.get(f"/api/teacher/classes/{CLS}/outcomes").status_code == 404


def test_unknown_name_is_unmatched(client: TestClient) -> None:
    p = preview(client, [("x.xlsx", report_bytes("Olmayan Öğrenci", dict(ECE_SCORES)))])
    assert p.rows[0].status.value == "unmatched" and p.rows[0].student_id is None


def test_total_mismatch_warns(client: TestClient) -> None:
    p = preview(client, [("x.xlsx", report_bytes("Ece Yıldırım", dict(ECE_SCORES), total=99))])
    assert [w.code.value for w in p.rows[0].warnings] == ["total_mismatch"]


@pytest.mark.parametrize(
    "data",
    [
        b"ad,puan\nEce,64\n",  # CSV
        b"%PDF-1.7\n...",  # PDF
        pytest.param("macro", id="xlsm"),
        pytest.param("bomb", id="zip-bomb"),
        pytest.param("xxe", id="xxe"),
    ],
)
def test_unsafe_or_non_excel_files_are_unreadable(client: TestClient, data) -> None:
    good = report_bytes("Ece Yıldırım", dict(ECE_SCORES))
    if data == "macro":
        data = with_member(good, "xl/vbaProject.bin", b"\x00" * 64)
    elif data == "bomb":
        data = zip_bomb()
    elif data == "xxe":
        evil = (
            b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]>'
            b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            b'<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>&e;</t></is></c></row>'
            b"</sheetData></worksheet>"
        )
        data = with_member(good, "xl/worksheets/sheet1.xml", evil, replace=True)
    p = preview(client, [("f.xlsx", data)])
    assert p.rows[0].status.value == "unreadable" and p.ready_count == 0


def test_meb_default_bin_content_type_is_not_a_macro(client: TestClient) -> None:
    """Real MEB reports declare a generic macroEnabled type for `.bin` with no macro part."""
    good = report_bytes("Ece Yıldırım", dict(ECE_SCORES))
    ct = (
        zipfile.ZipFile(io.BytesIO(good))
        .read("[Content_Types].xml")
        .replace(
            b"<Default ",
            b'<Default Extension="bin" '
            b'ContentType="application/vnd.ms-excel.sheet.binary.macroEnabled.main"/><Default ',
            1,
        )
    )
    meb_like = with_member(good, "[Content_Types].xml", ct, replace=True)
    assert preview(client, [("meb.xlsx", meb_like)]).rows[0].status.value != "unreadable"
    # A workbook whose own type is macro-enabled (.xlsm) is still rejected.
    xlsm_ct = ct.replace(b"spreadsheetml.sheet.main+xml", b"ms-excel.sheet.macroEnabled.main+xml")
    xlsm = with_member(good, "[Content_Types].xml", xlsm_ct, replace=True)
    assert preview(client, [("m.xlsm", xlsm)]).rows[0].status.value == "unreadable"


def test_preview_validation(client: TestClient) -> None:
    r = client.post(
        "/api/teacher/exams/preview", data={"class_id": "cls_yok"}, files=files([("a.xlsx", b"PK")])
    )
    assert r.status_code == 404
    r = client.post(
        "/api/teacher/exams/preview", data={"class_id": "8A"}, files=files([("a.xlsx", b"PK")])
    )
    assert r.status_code == 422


# ------------------------------------------------------------------ confirm (BE-08)


def test_confirm_saves_and_computes_student_outcomes(client: TestClient) -> None:
    add_class(client)
    _, res = upload_class(client)
    assert res.saved_count == 20
    r = client.get(f"/api/teacher/students/{ECE}/outcomes")
    body = StudentOutcomesResponse.model_validate(r.json())
    out = {o.outcome[:5]: o for o in body.exams[0].outcomes}
    assert (out["Mevsi"].points, out["Mevsi"].max_points, out["Mevsi"].question_count) == (
        25,
        35,
        2,
    )
    assert round(out["Mevsi"].ratio, 2) == 0.71
    assert (out["Sıvı "].points, out["Sıvı "].max_points) == (4, 15)
    assert out["Sıvı "].topic.value == "sivi_basinci" and out["İklim"].topic is None
    assert "tek sınav kesin teşhis değildir" in body.disclaimer
    # Exam results never touch Kiko mastery.
    twin = client.get(f"/api/twin/{ECE}").json()["topic_mastery"]["sivi_basinci"]
    assert twin["independent_score"] == 35 and twin["active_misconceptions"]


def test_same_files_again_add_nothing(client: TestClient) -> None:
    add_class(client)
    items, _ = upload_class(client)
    p = preview(client, items)
    assert {r.status.value for r in p.rows} == {"already_imported"}
    again = confirm(client, items, [r.sha256 for r in p.rows])
    assert again.saved_count == 0
    assert summary(client).students_with_results == 20


def test_second_file_for_same_student_is_rejected(client: TestClient) -> None:
    add_class(client)
    upload_class(client)
    other = report_bytes("Ece Yıldırım", {**ECE_SCORES, 5: 15}, sitting="Mazeret")
    p = preview(client, [("ece_mazeret.xlsx", other)])
    assert p.rows[0].status.value == "already_has_result"
    res = confirm(client, [("ece_mazeret.xlsx", other)], [p.rows[0].sha256])
    assert res.saved_count == 0
    sivi = next(
        o
        for o in client.get(f"/api/teacher/students/{ECE}/outcomes").json()["exams"][0]["outcomes"]
        if o["topic"] == "sivi_basinci"
    )
    assert sivi["points"] == 4  # old record unchanged


def test_asil_and_mazeret_in_one_confirm_keep_only_first(client: TestClient) -> None:
    a = report_bytes("Ece Yıldırım", dict(ECE_SCORES))
    b = report_bytes("Ece Yıldırım", dict(ECE_SCORES), sitting="Mazeret")
    p = preview(client, [("a.xlsx", a), ("b.xlsx", b)])
    assert [r.status.value for r in p.rows] == ["ready", "already_has_result"]
    res = confirm(client, [("a.xlsx", a), ("b.xlsx", b)], [r.sha256 for r in p.rows])
    assert [r.status.value for r in res.rows] == ["saved", "already_has_result"]


def test_file_changed_after_preview_is_rejected(client: TestClient) -> None:
    a = report_bytes("Ece Yıldırım", dict(ECE_SCORES))
    p = preview(client, [("a.xlsx", a)])
    tampered = report_bytes("Ece Yıldırım", {**ECE_SCORES, 5: 15})
    res = confirm(client, [("a.xlsx", tampered)], [p.rows[0].sha256])
    assert res.rows[0].status.value == "changed_since_preview" and res.saved_count == 0
    r = client.post(
        "/api/teacher/exams/confirm",
        data={"class_id": CLS, "sha256": []},
        files=files([("a.xlsx", a)]),
    )
    assert r.status_code == 422


# ------------------------------------------------------------ class summary (BE-09)


def test_class_summary_matches_expected_numbers(client: TestClient) -> None:
    add_class(client)
    upload_class(client)
    s = summary(client)
    assert (s.roster_size, s.students_with_results) == (24, 20)
    assert s.coverage_text == "Sınıf: 24 öğrenci · sonucu yüklenen: 20."
    top = s.top_struggles[0]
    assert top.topic.value == "sivi_basinci" and top.action.value == "class_review"
    assert (top.below_threshold, top.students_with_data) == (12, 20)
    assert round(top.average_ratio * 100) == 35 and top.question_count == 1
    assert "12 / 20" in top.reason and "%60" in top.reason
    gaz = by_topic(s.outcomes, "gaz_basinci")
    assert (gaz.below_threshold, gaz.students_with_data, gaz.action.value) == (
        2,
        19,
        "targeted_practice",
    )
    assert len(gaz.below_threshold_students) == 2
    assert [o.action.value for o in s.outcomes].count("none") == 3
    # Recommendation texts never use diagnosis wording (the disclaimer says so on purpose).
    texts = " ".join([s.coverage_text] + [o.reason for o in s.outcomes]).lower()
    assert not any(w in texts for w in FORBIDDEN_WORDS)


def test_threshold_parameter_changes_counts(client: TestClient) -> None:
    add_class(client)
    upload_class(client)
    low = summary(client, threshold=20)
    assert by_topic(low.outcomes, "sivi_basinci").below_threshold < 12
    assert (
        client.get(f"/api/teacher/classes/{CLS}/outcomes", params={"threshold": 101}).status_code
        == 422
    )


def test_low_data_is_not_a_top_struggle(client: TestClient) -> None:
    add_class(client)
    items = [(n, d) for n, _, d in class_reports()][:3]
    p = preview(client, items)
    confirm(client, items, [r.sha256 for r in p.rows])
    s = summary(client)
    assert s.top_struggles == [] and all(o.low_data for o in s.outcomes)


def test_outcome_endpoints_404(client: TestClient) -> None:
    assert client.get("/api/teacher/classes/cls_yok/outcomes").status_code == 404
    assert client.get("/api/teacher/students/stu_yok/outcomes").status_code == 404
    assert client.get(f"/api/teacher/students/{ECE}/outcomes").json()["exams"] == []


# ---------------------------------------------------------- create student (BE-11)


def test_create_student_initial_state_and_duplicates(client: TestClient) -> None:
    r = client.post(
        "/api/students", json={"full_name": "  Defne   Arslan ", "class_id": CLS, "grade": 8}
    )
    assert r.status_code == 201
    body = r.json()
    sid = body["student"]["student_id"]
    assert body["full_name"] == "Defne Arslan"
    twin = client.get(f"/api/twin/{sid}").json()
    assert twin["name"] == "Defne" and twin["kiko_state"]["energy_level"] == 50
    assert {t["status"] for t in twin["topic_mastery"].values()} == {"foggy"}
    assert (
        client.post(
            "/api/students", json={"full_name": "defne arslan", "class_id": CLS, "grade": 8}
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/students", json={"full_name": "Ece Yıldırım", "class_id": CLS, "grade": 8}
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/students", json={"full_name": "Ad Soyad", "class_id": "cls_yok", "grade": 8}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/students", json={"full_name": "Ad Soyad", "class_id": CLS, "grade": 8, "x": 1}
        ).status_code
        == 422
    )


def test_demo_reset_clears_oyss_and_added_students(client: TestClient) -> None:
    ids = add_class(client)
    items, _ = upload_class(client)
    client.post("/api/demo/reset", json={"student_id": ECE})
    assert client.get(f"/api/twin/{ids['Arda Kaya']}").status_code == 404
    assert client.get(f"/api/teacher/classes/{CLS}/outcomes").status_code == 404
    assert (
        client.get(f"/api/twin/{ECE}").json()["topic_mastery"]["sivi_basinci"]["independent_score"]
        == 35
    )
    # Same files can be uploaded again after reset.
    add_class(client)
    p = preview(client, items)
    assert p.ready_count == 20
