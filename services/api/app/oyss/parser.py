"""MEB "OYS Öğrenci Raporu" (.xlsx) okuyucu (ZEYNEP-BE-07).

Düzen (gerçek örnekten): dosya başına tek öğrenci, tek sayfa. Okuyucu hücre adresine değil
etiketlere bakar: "Öğrenci Adı", "Sınıf / Şube", "Ders", "Sınav", "Toplam Puan", "Soru No",
"TOPLAM".

Güvenlik: yalnız .xlsx (zip). Açmadan önce boyut, üye sayısı, toplam açılmış boyut ve sıkıştırma
oranı sınırlanır (zip bombası); makrolu dosya reddedilir; XML'i openpyxl `defusedxml` ile ayrıştırır
(dış varlık / XXE reddedilir). Öğrenci adı loglanmaz.
"""

from __future__ import annotations

import hashlib
import io
import re
import zipfile
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

import openpyxl
from openpyxl.xml import DEFUSEDXML

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100
MAX_ZIP_MEMBERS = 200
MAX_ROWS = 500

_YEAR_RE = re.compile(r"(\d{4})\s*-\s*(\d{4})")
_GRADE_RE = re.compile(r"(\d{1,2})\s*\.?\s*s[ıi]n[ıi]f", re.IGNORECASE)
# The workbook part's own type. A generic `Default Extension="bin" ...macroEnabled...` line is
# present in real MEB reports without any macro, so only the workbook override counts.
_MACRO_WORKBOOK_RE = re.compile(
    rb'<Override[^>]*PartName="/xl/workbook\.xml"[^>]*macroEnabled', re.IGNORECASE
)
_SITTING_RE = re.compile(r"\s*\((as[ıi]l|mazeret)\)\s*$", re.IGNORECASE)

if not DEFUSEDXML:  # pragma: no cover - guarded by requirements.txt
    raise ImportError("defusedxml gerekli: openpyxl XML'i güvenli ayrıştırmalı")


class ReportError(ValueError):
    """Dosya OYS raporu olarak okunamadı. Mesaj öğrenci verisi içermez."""


@dataclass(frozen=True)
class Question:
    number: int
    outcome: str
    max_points: Decimal
    points: Decimal


@dataclass
class Report:
    sha256: str
    full_name: str
    academic_year: str
    course: str
    exam_name: str
    sitting: str  # "asil" | "mazeret"
    grade: int
    total_points: Decimal | None
    questions: list[Question]
    skipped_questions: list[int] = field(default_factory=list)
    total_mismatch: bool = False


def tr_normalize(text: str) -> str:
    """Türkçe harflere duyarlı karşılaştırma anahtarı (I→ı, İ→i, boşluklar tek)."""
    t = text.replace("I", "ı").replace("İ", "i").lower()
    return " ".join(t.split())


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_zip(data: bytes) -> None:
    if len(data) > MAX_FILE_BYTES:
        raise ReportError("Dosya çok büyük.")
    if not data.startswith(b"PK"):
        raise ReportError("Yalnızca Excel (.xlsx) yükleyebilirsiniz.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            members = zf.infolist()
            if len(members) > MAX_ZIP_MEMBERS:
                raise ReportError("Dosya beklenmeyen biçimde.")
            total = sum(m.file_size for m in members)
            packed = sum(m.compress_size for m in members) or 1
            if total > MAX_UNCOMPRESSED_BYTES or total / packed > MAX_COMPRESSION_RATIO:
                raise ReportError("Dosya güvenli açılamıyor.")
            names = {m.filename for m in members}
            if "[Content_Types].xml" not in names or not any(n.startswith("xl/") for n in names):
                raise ReportError("Yalnızca Excel (.xlsx) yükleyebilirsiniz.")
            if any(n.lower().endswith("vbaproject.bin") for n in names):
                raise ReportError("Makrolu Excel dosyaları kabul edilmiyor.")
            if _MACRO_WORKBOOK_RE.search(zf.read("[Content_Types].xml")):
                raise ReportError("Makrolu Excel dosyaları kabul edilmiyor.")
    except zipfile.BadZipFile as exc:
        raise ReportError("Yalnızca Excel (.xlsx) yükleyebilirsiniz.") from exc


def _number(value: object) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value.strip().replace(",", "."))
        except InvalidOperation:
            return None
    return None


def parse_report(data: bytes) -> Report:
    _check_zip(data)
    try:
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=False)
    except Exception as exc:  # defusedxml (XXE), bozuk XML, beklenmeyen içerik
        raise ReportError("Dosya güvenli okunamadı.") from exc
    ws = wb.worksheets[0]
    if ws.max_row > MAX_ROWS:
        raise ReportError("Dosya beklenmeyen biçimde.")

    cells: dict[str, tuple[int, int]] = {}
    title = ""
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str):
                key = tr_normalize(c.value)
                cells.setdefault(key, (c.row, c.column))
                if not title and "eğitim-öğretim yılı" in key:
                    title = c.value

    def right_of(label: str) -> object:
        pos = cells.get(tr_normalize(label))
        if pos is None:
            raise ReportError("OYS raporu değil: beklenen alanlar bulunamadı.")
        r, col = pos
        for x in range(col + 1, col + 5):
            v = ws.cell(r, x).value
            if v not in (None, ""):
                return v
        return None

    full_name = str(right_of("Öğrenci Adı") or "").strip()
    course = str(right_of("Ders") or "").strip()
    exam_raw = str(right_of("Sınav") or "").strip()
    grade_raw = str(right_of("Sınıf / Şube") or "")
    total = _number(right_of("Toplam Puan"))
    year = _YEAR_RE.search(title)
    grade = _GRADE_RE.search(grade_raw)
    if not (full_name and course and exam_raw and year and grade):
        raise ReportError("OYS raporu değil: beklenen alanlar bulunamadı.")
    sitting_m = _SITTING_RE.search(exam_raw)
    sitting = "mazeret" if sitting_m and "mazeret" in sitting_m.group(1).lower() else "asil"
    exam_name = _SITTING_RE.sub("", exam_raw).strip()

    head = cells.get(tr_normalize("Soru No"))
    if head is None:
        raise ReportError("OYS raporu değil: soru tablosu bulunamadı.")
    hrow = head[0]
    cols = {
        tr_normalize(str(ws.cell(hrow, x).value)): x
        for x in range(1, ws.max_column + 1)
        if ws.cell(hrow, x).value is not None
    }
    try:
        c_out = cols[tr_normalize("Öğrenme Çıktısı")]
        c_max = cols[tr_normalize("Maksimum Puan")]
        c_pts = cols[tr_normalize("Öğrencinin Puanı")]
    except KeyError as exc:
        raise ReportError("OYS raporu değil: soru tablosu sütunları eksik.") from exc

    questions: list[Question] = []
    skipped: list[int] = []
    for r in range(hrow + 1, ws.max_row + 1):
        no = ws.cell(r, head[1]).value
        if isinstance(no, float) and no.is_integer():
            no = int(no)
        if not isinstance(no, int) or isinstance(no, bool):
            break  # TOPLAM satırı ya da tablo sonu
        outcome = str(ws.cell(r, c_out).value or "").strip()
        mx = _number(ws.cell(r, c_max).value)
        pts = _number(ws.cell(r, c_pts).value)
        if not outcome or mx is None or mx <= 0 or pts is None or pts < 0 or pts > mx:
            skipped.append(no)  # boş ya da geçersiz puan: ne paya ne paydaya girer
            continue
        questions.append(Question(no, " ".join(outcome.split()), mx, pts))

    if not questions:
        raise ReportError("Dosyada geçerli puanlı soru yok.")
    got = sum((q.points for q in questions), Decimal(0))
    return Report(
        sha256=sha256_of(data),
        full_name=" ".join(full_name.split()),
        academic_year=f"{year.group(1)}-{year.group(2)}",
        course=course,
        exam_name=exam_name,
        sitting=sitting,
        grade=int(grade.group(1)),
        total_points=total,
        questions=questions,
        skipped_questions=skipped,
        total_mismatch=total is not None and abs(total - got) > Decimal("0.01"),
    )
