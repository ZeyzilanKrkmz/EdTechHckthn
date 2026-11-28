"""Doğrulama listesini okur/yazar. Excel'in kaydettiği biçimlere dayanıklıdır."""

from __future__ import annotations

import csv
from pathlib import Path


def read_rows(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("cp1254")  # Türkçe Excel "CSV" kaydı
    header = content.splitlines()[0] if content else ""
    delimiter = ";" if header.count(";") >= header.count(",") else ","
    return list(csv.DictReader(content.splitlines(keepends=True), delimiter=delimiter)), delimiter


def write_rows(path: Path, rows: list[dict], delimiter: str) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)
