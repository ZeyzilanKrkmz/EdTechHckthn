"""Temporary in-memory OYSS adapters (owner: Zeynep) until GIZEM-DB-06 lands.

Implements the OYSS ports in app/orchestration/ports.py. Gizem's repositories are not
touched: students added here live in `TwinsWithAdded`, which wraps her twin repository.
Limitation (documented in the worklog): a student added in memory mode cannot run a Kiko
task, because evidence is written through her repository, which does not know the twin.

Sample data below (class, Ece's full name, outcome->topic rows) is synthetic and is replaced
by K-021 G-1/G-6 and the outcome_topic_map seed (GIZEM-DB-06/07).
"""

from __future__ import annotations

import threading

from app.models import StudentTwin, Topic
from app.orchestration.ports import (
    DuplicateStudentError,
    ExamImportItem,
    ExamRecord,
    RosterEntry,
    StoredQuestion,
    StudentTwinRepository,
)
from app.oyss.analysis import exam_id_for
from app.oyss.parser import tr_normalize

DEFAULT_CLASS_ID = "cls_8a"
DEFAULT_FULL_NAMES = {"stu_ece_8a": "Ece Yıldırım"}  # synthetic; G-6 sets the real sample names
DEFAULT_OUTCOME_TOPICS = {
    "Katı basıncını etkileyen değişkenleri deneyerek keşfeder.": Topic.kati_basinci,
    "Sıvı basıncını etkileyen değişkenleri deneyerek açıklar.": Topic.sivi_basinci,
    "Gaz basıncının günlük yaşamdaki uygulamalarına örnek verir.": Topic.gaz_basinci,
}


class MemoryClassDirectory:
    """Every seeded twin is in DEFAULT_CLASS_ID; added students live here."""

    def __init__(self, base: StudentTwinRepository) -> None:
        self._base = base
        self._lock = threading.Lock()
        self.added: dict[str, tuple[StudentTwin, str, str]] = {}  # id -> (twin, class, full name)

    def class_exists(self, class_id: str) -> bool:
        return class_id == DEFAULT_CLASS_ID

    def roster(self, class_id: str) -> list[RosterEntry]:
        if class_id != DEFAULT_CLASS_ID:
            return []
        seeded = [
            RosterEntry(t.student_id, DEFAULT_FULL_NAMES.get(t.student_id, t.name))
            for t in self._base.list_all()
        ]
        extra = [
            RosterEntry(sid, fn) for sid, (_, cid, fn) in self.added.items() if cid == class_id
        ]
        return seeded + extra

    def class_of(self, student_id: str) -> str | None:
        if student_id in self.added:
            return self.added[student_id][1]
        return DEFAULT_CLASS_ID if self._base.get(student_id) else None

    def add_student(self, twin: StudentTwin, class_id: str, full_name: str) -> None:
        key = tr_normalize(full_name)
        with self._lock:
            if any(tr_normalize(e.full_name) == key for e in self.roster(class_id)):
                raise DuplicateStudentError(full_name)
            self.added[twin.student_id] = (twin.model_copy(deep=True), class_id, full_name)

    def reset(self) -> None:
        with self._lock:
            self.added.clear()


class TwinsWithAdded:
    """StudentTwinRepository view: Gizem's twins plus students added via OYSS."""

    def __init__(self, base: StudentTwinRepository, directory: MemoryClassDirectory) -> None:
        self._base = base
        self._dir = directory

    def get(self, student_id: str) -> StudentTwin | None:
        if student_id in self._dir.added:
            return self._dir.added[student_id][0].model_copy(deep=True)
        return self._base.get(student_id)

    def list_all(self) -> list[StudentTwin]:
        extra = [t.model_copy(deep=True) for t, _, _ in self._dir.added.values()]
        return self._base.list_all() + extra


class MemoryExamRepository:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._exams: dict[str, ExamRecord] = {}
        self._order: list[str] = []
        self._imports: dict[str, str] = {}  # sha256 -> exam_id
        self._results: dict[tuple[str, str], tuple[StoredQuestion, ...]] = {}

    def find_exam(
        self, class_id: str, academic_year: str, course: str, exam_name: str
    ) -> ExamRecord | None:
        return self._exams.get(exam_id_for(class_id, academic_year, course, exam_name))

    def has_import(self, sha256: str) -> bool:
        return sha256 in self._imports

    def has_result(self, student_id: str, exam_id: str) -> bool:
        return (student_id, exam_id) in self._results

    def save_imports(self, exam: ExamRecord, items: list[ExamImportItem]) -> None:
        with self._lock:  # all-or-nothing: validate every item before writing any
            shas = [i.sha256 for i in items]
            keys = [(i.student_id, exam.exam_id) for i in items]
            if (
                len(set(shas)) != len(shas)
                or len(set(keys)) != len(keys)
                or any(s in self._imports for s in shas)
                or any(k in self._results for k in keys)
            ):
                raise ValueError("duplicate import or result")
            if exam.exam_id not in self._exams:
                self._exams[exam.exam_id] = exam
                self._order.append(exam.exam_id)
            for item in items:
                self._imports[item.sha256] = exam.exam_id
                self._results[(item.student_id, exam.exam_id)] = item.questions

    def latest_exam(self, class_id: str) -> ExamRecord | None:
        for eid in reversed(self._order):
            if self._exams[eid].class_id == class_id:
                return self._exams[eid]
        return None

    def get_exam(self, exam_id: str) -> ExamRecord | None:
        return self._exams.get(exam_id)

    def exams_for_student(self, student_id: str) -> list[ExamRecord]:
        return [self._exams[eid] for eid in self._order if (student_id, eid) in self._results]

    def questions(self, student_id: str, exam_id: str) -> list[StoredQuestion]:
        return list(self._results.get((student_id, exam_id), ()))

    def students_with_results(self, exam_id: str) -> list[str]:
        return sorted(sid for sid, eid in self._results if eid == exam_id)

    def reset_class(self, class_id: str) -> None:
        with self._lock:
            gone = {eid for eid, e in self._exams.items() if e.class_id == class_id}
            self._exams = {k: v for k, v in self._exams.items() if k not in gone}
            self._order = [e for e in self._order if e not in gone]
            self._imports = {k: v for k, v in self._imports.items() if v not in gone}
            self._results = {k: v for k, v in self._results.items() if k[1] not in gone}


class MemoryOutcomeTopicMap:
    def __init__(self, rows: dict[str, Topic] | None = None) -> None:
        source = DEFAULT_OUTCOME_TOPICS if rows is None else rows
        self._map = {tr_normalize(k): v for k, v in source.items()}

    def topic_of(self, outcome: str) -> Topic | None:
        return self._map.get(tr_normalize(outcome))
