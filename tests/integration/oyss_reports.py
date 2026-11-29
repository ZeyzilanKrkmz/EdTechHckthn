"""Synthetic MEB "OYS Öğrenci Raporu" files for tests (names and school are made up).

Same layout as the real report (one student per file). Same seed and order as the generator
handed to GIZEM-DB-07, so the expected class summary is fixed:
sıvı basıncı average 35%, 12 / 20 below 50%; gaz basıncı 2 / 19 (one blank score).
GIZEM-DB-07 replaces ROSTER with the K-021 G-6 sample-class names.
"""

from __future__ import annotations

import io
import random
import zipfile

from openpyxl import Workbook

YEAR = "2026-2027"
COURSE = "Fen Bilimleri"
EXAM = "1. Dönem 1. Ortak Yazılı Sınavı"
OUTCOMES = {
    "mevsim": (
        "Mevsimlerin oluşumunu Dünya'nın eksen eğikliği ve Güneş etrafındaki hareketiyle "
        "ilişkilendirir."
    ),
    "iklim": "İklim ve hava olayları arasındaki farkı örneklerle açıklar.",
    "kati": "Katı basıncını etkileyen değişkenleri deneyerek keşfeder.",
    "sivi": "Sıvı basıncını etkileyen değişkenleri deneyerek açıklar.",
    "gaz": "Gaz basıncının günlük yaşamdaki uygulamalarına örnek verir.",
}
QUESTIONS = [
    (1, "mevsim", 15),
    (2, "mevsim", 20),
    (3, "iklim", 15),
    (4, "kati", 20),
    (5, "sivi", 15),
    (6, "gaz", 15),
]
LEVEL = {
    "mevsim": (0.55, 1.0),
    "iklim": (0.5, 1.0),
    "kati": (0.45, 1.0),
    "sivi": (0.0, 0.7),
    "gaz": (0.4, 1.0),
}
ROSTER = [
    "Ece Yıldırım",
    "Arda Kaya",
    "Zeynep Aksoy",
    "Mert Demir",
    "Elif Şahin",
    "Kerem Öztürk",
    "Defne Arslan",
    "Emir Koç",
    "Nehir Çelik",
    "Yusuf Aydın",
    "Ada Polat",
    "Eren Kurt",
    "Duru Özkan",
    "Alp Erdem",
    "Lina Güneş",
    "Kaan Yalçın",
    "Masal Tekin",
    "Ömer Doğan",
    "İpek Bulut",
    "Berk Kılıç",
    "Azra Karaca",
    "Can Uysal",
    "Ela Turan",
    "Deniz Aslan",
]
ABSENT = {"Azra Karaca", "Can Uysal", "Ela Turan", "Deniz Aslan"}
BLANK = ("Kaan Yalçın", 6)
MAKEUP = "Ömer Doğan"
ECE_SCORES = {1: 15, 2: 10, 3: 12, 4: 14, 5: 4, 6: 9}


def report_bytes(
    name: str,
    scores: dict[int, float | None],
    sitting: str = "Asıl",
    course: str = COURSE,
    total: float | None = None,
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Öğrenci Raporu"
    ws.merge_cells("A1:G2")
    ws["A1"] = f"{YEAR} Eğitim-Öğretim Yılı {course} {EXAM} ({sitting}) Raporu"
    ws["A4"] = "ÖĞRENCİ BİLGİLERİ"
    got = sum(v for v in scores.values() if v is not None)
    rows = [
        ("Öğrenci Adı", name, "Sınıf / Şube", "8. Sınıf"),
        ("Okul", "Baros Deneme Ortaokulu (sentetik)", "Ders", course),
        ("Sınav", f"{EXAM} ({sitting})", "Toplam Puan", got if total is None else total),
    ]
    for r, (a, b, e, f) in enumerate(rows, start=5):
        ws[f"A{r}"], ws[f"B{r}"], ws[f"E{r}"], ws[f"F{r}"] = a, b, e, f
    ws["A10"] = "SORU BAZLI PERFORMANS"
    ws.merge_cells("B11:C11")
    for col, h in zip(
        "ABDE", ["Soru No", "Öğrenme Çıktısı", "Maksimum Puan", "Öğrencinin Puanı"], strict=True
    ):
        ws[f"{col}11"] = h
    row = 12
    for q, key, mx in QUESTIONS:
        ws.merge_cells(f"B{row}:C{row}")
        ws[f"A{row}"], ws[f"B{row}"], ws[f"D{row}"], ws[f"E{row}"] = q, OUTCOMES[key], mx, scores[q]
        row += 1
    ws[f"A{row}"], ws[f"B{row}"], ws[f"D{row}"], ws[f"E{row}"] = "TOPLAM", "TOPLAM", 100, got
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def class_reports() -> list[tuple[str, str, bytes]]:
    """(file name, full name, bytes) for the 20 students who sat the exam."""
    rng = random.Random(2026)
    out = []
    for i, name in enumerate(ROSTER, start=1):
        if name in ABSENT:
            continue
        if name.startswith("Ece "):
            scores: dict[int, float | None] = dict(ECE_SCORES)
        else:
            scores = {}
            for q, key, mx in QUESTIONS:
                lo, hi = LEVEL[key]
                scores[q] = round(mx * rng.uniform(lo, hi))
        if name == BLANK[0]:
            scores[BLANK[1]] = None
        sitting = "Mazeret" if name == MAKEUP else "Asıl"
        out.append(
            (f"OYS_Öğrenci Raporu_{COURSE}_{i:02d}.xlsx", name, report_bytes(name, scores, sitting))
        )
    return out


def with_member(xlsx: bytes, name: str, data: bytes, replace: bool = False) -> bytes:
    """Copy of an .xlsx with one zip member added or replaced (macro / XXE tests)."""
    src = zipfile.ZipFile(io.BytesIO(xlsx))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            if replace and item.filename == name:
                continue
            dst.writestr(item, src.read(item.filename))
        dst.writestr(name, data)
    return buf.getvalue()


def zip_bomb() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/worksheets/sheet1.xml", b"0" * (30 * 1024 * 1024))
    return buf.getvalue()
