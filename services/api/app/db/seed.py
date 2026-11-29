"""Demo seed'i (GIZEM-DB-03). services/api içinden: python -m app.db.seed

Tekrar çalıştırmak güvenlidir: içerikler dosyadaki hale güncellenir, var olan
öğrencinin ilerlemesine dokunulmaz (başlangıca dönüş demo reset'in işidir).

`--sample-class` ayrıca 8-A'nın sentetik sınıf arkadaşlarını ekler (is_sample=true).
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from sqlalchemy import Engine, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import tables
from app.models import (
    ContentTwin,
    KikoMood,
    KikoState,
    MasteryStatus,
    StudentTwin,
    Topic,
    TopicMastery,
    Zone,
)
from app.oyss.parser import tr_normalize

SEED_DIR = Path(__file__).resolve().parents[4] / "data" / "seeds"
_METADATA = ("url_verified_on", "needs_human_review")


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


def load_classes(seed_dir: Path = SEED_DIR) -> list[dict]:
    classes = _read("classes.json", seed_dir)
    _unique([c["class_id"] for c in classes])
    return classes


def load_outcome_topics(seed_dir: Path = SEED_DIR) -> list[dict]:
    rows = [
        {
            "outcome_key": tr_normalize(r["outcome"]),
            "outcome": r["outcome"],
            "topic": Topic(r["topic"]).value,
        }
        for r in _read("outcome_topics.json", seed_dir)
    ]
    _unique([r["outcome_key"] for r in rows])
    return rows


_SIVI_TAG = "sivi_basinci_kap_sekline_baglidir"
# Sıvı basıncı başlangıç durumları: (destekli, bağımsız, durum, aktif yanılgılar).
# Sayılar app/ai/teacher/sample.py'deki örnek sınıf kurallarıyla aynıdır.
_SAMPLE_PROFILES = {
    "independent": (70, 70, MasteryStatus.in_progress, []),
    "assisted": (100, 35, MasteryStatus.in_progress, []),
    "misconception": (70, 35, MasteryStatus.needs_simulation, [_SIVI_TAG]),
    "untried": (0, 0, MasteryStatus.foggy, []),
}


def _sample_twin(student_id: str, full_name: str, grade: int, profile: str) -> StudentTwin:
    """Gösterim amaçlı sentetik öğrenci. Skorların arkasında kanıt kaydı yoktur (is_sample)."""
    if profile not in _SAMPLE_PROFILES:
        raise ValueError(f"Bilinmeyen örnek öğrenci profili: {profile}")
    words = full_name.split()
    mastery = {topic: _SAMPLE_PROFILES["untried"] for topic in Topic}
    mastery[Topic.sivi_basinci] = _SAMPLE_PROFILES[profile]
    return StudentTwin(
        student_id=student_id,
        name=" ".join(words[:-1]) or full_name,
        grade=grade,
        topic_mastery={
            topic: TopicMastery(
                assisted_score=assisted,
                independent_score=independent,
                status=status,
                active_misconceptions=misconceptions,
            )
            for topic, (assisted, independent, status, misconceptions) in mastery.items()
        },
        kiko_state=KikoState(
            energy_level=50, current_zone=Zone.bataklik_gecidi, mood=KikoMood.curious
        ),
    )


def seed(engine: Engine, seed_dir: Path = SEED_DIR) -> None:
    # Önce tüm dosyalar doğrulanır, sonra tek transaction'da yazılır.
    students = load_students(seed_dir)
    contents = load_contents(seed_dir)
    classes = load_classes(seed_dir)
    outcome_topics = load_outcome_topics(seed_dir)
    with Session(engine) as db, db.begin():
        write_contents(db, contents)
        for twin in students:
            insert_student_if_missing(db, twin)
        for school_class in classes:
            write_class(db, school_class)
        for row in outcome_topics:
            db.execute(
                insert(tables.OutcomeTopic)
                .values(row)
                .on_conflict_do_update(index_elements=["outcome_key"], set_=row)
            )


def write_class(db: Session, school_class: dict) -> None:
    columns = {key: school_class[key] for key in ("class_id", "name", "grade")}
    db.execute(insert(tables.SchoolClass).values(columns).on_conflict_do_nothing())
    for member in school_class["members"]:
        # Yalnız henüz sınıfa bağlanmamış satır güncellenir.
        db.execute(
            update(tables.StudentTwin)
            .where(
                tables.StudentTwin.student_id == member["student_id"],
                tables.StudentTwin.class_id.is_(None),
            )
            .values(
                class_id=school_class["class_id"],
                full_name=member["full_name"],
                full_name_key=tr_normalize(member["full_name"]),
            )
        )


def seed_sample_class(engine: Engine, seed_dir: Path = SEED_DIR) -> int:
    """Sentetik sınıf arkadaşlarını ekler; eklenen öğrenci sayısını döndürür.

    Aynı kimlik ya da sınıfta aynı ad zaten varsa o satıra dokunulmaz. Önce `seed` çalışmalıdır.
    """
    sample = _read("sample_class.json", seed_dir)[0]
    class_id = sample["class_id"]
    grade = next(c["grade"] for c in load_classes(seed_dir) if c["class_id"] == class_id)
    rows = sample["students"]
    _unique([r["student_id"] for r in rows])
    _unique([tr_normalize(r["full_name"]) for r in rows])
    twins = [
        (_sample_twin(r["student_id"], r["full_name"], grade, r["profile"]), r["full_name"])
        for r in rows
    ]

    added = 0
    with Session(engine) as db, db.begin():
        for twin, full_name in twins:
            values = {
                **student_columns(twin),
                "class_id": class_id,
                "full_name": full_name,
                "full_name_key": tr_normalize(full_name),
                "is_sample": True,
            }
            if _insert_twin(db, twin, values):
                added += 1
    return added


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
        **data["kiko_state"],
    }


def insert_student_if_missing(db: Session, twin: StudentTwin) -> None:
    _insert_twin(db, twin, student_columns(twin))


def _insert_twin(db: Session, twin: StudentTwin, values: dict) -> bool:
    created = db.execute(
        insert(tables.StudentTwin)
        .values(values)
        .on_conflict_do_nothing()
        .returning(tables.StudentTwin.student_id)
    ).first()
    if created is not None:
        insert_mastery(db, twin)
    return created is not None


if __name__ == "__main__":
    from app.repositories.postgres import make_engine

    parser = argparse.ArgumentParser(description="Demo seed'i")
    parser.add_argument(
        "--sample-class", action="store_true", help="8-A sentetik sınıf arkadaşlarını da ekle"
    )
    args = parser.parse_args()
    engine = make_engine()
    seed(engine)
    if args.sample_class:
        print(f"Örnek sınıf: {seed_sample_class(engine)} öğrenci eklendi.")
    print("Seed tamamlandı.")
