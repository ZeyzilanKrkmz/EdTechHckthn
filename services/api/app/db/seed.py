"""Demo seed'i (GIZEM-DB-03). services/api içinden: python -m app.db.seed

Tekrar çalıştırmak güvenlidir: içerikler dosyadaki hale güncellenir, var olan
öğrencinin ilerlemesine dokunulmaz (başlangıca dönüş demo reset'in işidir).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sqlalchemy import Engine
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import tables
from app.models import ContentTwin, StudentTwin

SEED_DIR = Path(__file__).resolve().parents[4] / "data" / "seeds"
_METADATA = ("url_verified_on", "duration_verified", "needs_human_review")


def _read(name: str, seed_dir: Path) -> list[dict]:
    data = json.loads((seed_dir / name).read_text(encoding="utf-8"))
    return data if isinstance(data, list) else [data]


def _unique(ids: list[str]) -> None:
    if len(ids) != len(set(ids)):
        raise ValueError("Seed dosyasında tekrar eden ID var.")


def load_students(seed_dir: Path = SEED_DIR) -> list[StudentTwin]:
    students = [StudentTwin.model_validate(r) for r in _read("student_twins.initial.json", seed_dir)]
    _unique([s.student_id for s in students])
    return students


def load_contents(seed_dir: Path = SEED_DIR) -> list[tuple[ContentTwin, dict]]:
    """(kontrat nesnesi, yalnız DB'de tutulan doğrulama bilgisi) çiftleri."""
    result = []
    for record in _read("content_twins.json", seed_dir):
        meta = {key: record.pop(key) for key in _METADATA}
        verified_on = meta["url_verified_on"]
        meta["url_verified_on"] = date.fromisoformat(verified_on) if verified_on else None
        if meta["needs_human_review"] is False and meta["url_verified_on"] is None:
            raise ValueError("Doğrulama tarihi olmayan içerik incelenmiş sayılamaz.")
        result.append((ContentTwin.model_validate(record), meta))
    _unique([content.content_id for content, _ in result])
    return result


def seed(engine: Engine, seed_dir: Path = SEED_DIR) -> None:
    # Önce tüm dosyalar doğrulanır, sonra tek transaction'da yazılır.
    students = load_students(seed_dir)
    contents = load_contents(seed_dir)
    with Session(engine) as db, db.begin():
        write_contents(db, contents)
        for twin in students:
            insert_student_if_missing(db, twin)


def write_contents(db: Session, contents: list[tuple[ContentTwin, dict]]) -> None:
    for content, meta in contents:
        values = {**content.model_dump(mode="json"), **meta}
        db.execute(
            insert(tables.ContentTwin)
            .values(values)
            .on_conflict_do_update(index_elements=["content_id"], set_=values)
        )


def insert_mastery(db: Session, twin: StudentTwin) -> None:
    for topic, mastery in twin.model_dump(mode="json")["topic_mastery"].items():
        db.execute(
            insert(tables.TopicMastery).values(
                student_id=twin.student_id, topic=topic, **mastery
            )
        )


def student_columns(twin: StudentTwin) -> dict:
    data = twin.model_dump(mode="json")
    return {
        "student_id": data["student_id"], "name": data["name"], "grade": data["grade"],
        **data["learning_profile"], **data["kiko_state"],
    }


def insert_student_if_missing(db: Session, twin: StudentTwin) -> None:
    created = db.execute(
        insert(tables.StudentTwin)
        .values(student_columns(twin))
        .on_conflict_do_nothing(index_elements=["student_id"])
        .returning(tables.StudentTwin.student_id)
    ).first()
    if created is not None:
        insert_mastery(db, twin)


if __name__ == "__main__":
    from app.repositories.postgres import make_engine

    seed(make_engine())
    print("Seed tamamlandı.")
