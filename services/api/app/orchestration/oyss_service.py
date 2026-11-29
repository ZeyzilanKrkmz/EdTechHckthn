"""OYSS orchestration (ZEYNEP-BE-07/08/09/11). Routers call this; this calls ports.

Rules (docs/specs/oyss-kazanim-spec.md):
- Preview stores nothing. Confirm re-sends the files; the server re-reads them and compares
  sha256 with the preview's. Scores from the client are never accepted.
- Same file twice -> no new rows. A student who already has a result for the exam -> row rejected.
- Exam results never touch `topic_mastery` or misconception tags.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.errors import DomainError, NotFoundError
from app.models import (
    ClassOutcomesResponse,
    CreateStudentRequest,
    CreateStudentResponse,
    ErrorCode,
    ExamConfirmResponse,
    ExamConfirmRow,
    ExamFileStatus,
    ExamInfo,
    ExamPreviewResponse,
    ExamPreviewRow,
    ExamSitting,
    ExamWarning,
    ExamWarningCode,
    KikoMood,
    KikoState,
    MasteryStatus,
    StudentExamOutcomes,
    StudentOutcomesResponse,
    StudentTwin,
    Topic,
    TopicMastery,
    Zone,
)
from app.orchestration.ports import (
    ClassDirectory,
    DuplicateStudentError,
    ExamImportItem,
    ExamRecord,
    ExamResultRepository,
    OutcomeTopicMap,
    StoredQuestion,
    StudentTwinRepository,
)
from app.oyss import analysis
from app.oyss.parser import Question, Report, ReportError, parse_report, sha256_of, tr_normalize

MAX_FILES = 60
NEW_STUDENT_ENERGY = 50

UploadedFile = tuple[str, bytes]


@dataclass
class _Assessed:
    row: ExamPreviewRow
    report: Report | None = None
    exam: ExamRecord | None = None


class OyssService:
    def __init__(
        self,
        twins: StudentTwinRepository,
        directory: ClassDirectory,
        exams: ExamResultRepository,
        topics: OutcomeTopicMap,
    ) -> None:
        self.twins = twins
        self.directory = directory
        self.exams = exams
        self.topics = topics

    # ----------------------------------------------------------------- helpers
    def _require_class(self, class_id: str) -> None:
        if not self.directory.class_exists(class_id):
            raise NotFoundError("Sınıf bulunamadı.")

    @staticmethod
    def _check_files(files: list[UploadedFile]) -> None:
        if not files:
            raise DomainError(ErrorCode.validation_error, "En az bir Excel dosyası yükleyin.")
        if len(files) > MAX_FILES:
            raise DomainError(
                ErrorCode.validation_error, f"En fazla {MAX_FILES} dosya yüklenebilir."
            )

    def _assess(
        self,
        class_id: str,
        name: str,
        data: bytes,
        seen_sha: set[str],
        seen_result: set[tuple[str, str]],
    ) -> _Assessed:
        sha = sha256_of(data)
        try:
            report = parse_report(data)
        except ReportError as exc:
            return _Assessed(
                ExamPreviewRow(
                    file_name=name, sha256=sha, status=ExamFileStatus.unreadable, message=str(exc)
                )
            )

        exam_id = analysis.exam_id_for(
            class_id, report.academic_year, report.course, report.exam_name
        )
        exam = self.exams.find_exam(
            class_id, report.academic_year, report.course, report.exam_name
        ) or ExamRecord(
            exam_id=exam_id,
            class_id=class_id,
            academic_year=report.academic_year,
            course=report.course,
            exam_name=report.exam_name,
            grade=report.grade,
        )
        warnings = []
        if report.skipped_questions:
            nums = ", ".join(str(n) for n in report.skipped_questions)
            warnings.append(
                ExamWarning(
                    code=ExamWarningCode.blank_score_skipped,
                    message=f"Puanı boş ya da geçersiz soru atlandı: {nums}.",
                )
            )
        if report.total_mismatch:
            warnings.append(
                ExamWarning(
                    code=ExamWarningCode.total_mismatch,
                    message="Soru puanlarının toplamı dosyadaki toplam puanla uyuşmuyor.",
                )
            )

        key = tr_normalize(report.full_name)
        matches = [e for e in self.directory.roster(class_id) if tr_normalize(e.full_name) == key]
        student_id = matches[0].student_id if len(matches) == 1 else None

        if student_id is None:
            status, message = (
                ExamFileStatus.unmatched,
                (
                    "Bu ad sınıfta yok; dosya atlanacak."
                    if not matches
                    else "Bu ad sınıfta birden çok öğrenciye uyuyor; dosya atlanacak."
                ),
            )
        elif sha in seen_sha or self.exams.has_import(sha):
            status, message = (
                ExamFileStatus.already_imported,
                "Bu dosya daha önce yüklendi, yeni sonuç eklenmedi.",
            )
        elif (student_id, exam.exam_id) in seen_result or self.exams.has_result(
            student_id, exam.exam_id
        ):
            status, message = (
                ExamFileStatus.already_has_result,
                "Bu öğrencinin bu sınav sonucu zaten var; eski kayıt değişmedi.",
            )
        else:
            status, message = ExamFileStatus.ready, None
        seen_sha.add(sha)
        if student_id:
            seen_result.add((student_id, exam.exam_id))

        row = ExamPreviewRow(
            file_name=name,
            sha256=sha,
            status=status,
            message=message,
            full_name=report.full_name,
            student_id=student_id,
            exam=ExamInfo(
                academic_year=report.academic_year,
                course=report.course,
                exam_name=report.exam_name,
                grade=report.grade,
            ),
            sitting=ExamSitting(report.sitting),
            total_points=float(sum((q.points for q in report.questions), Decimal(0))),
            skipped_questions=report.skipped_questions,
            warnings=warnings,
            outcomes=analysis.student_outcomes(report.questions, self.topics.topic_of),
        )
        return _Assessed(row, report, exam)

    # ----------------------------------------------------------------- preview
    def preview(self, class_id: str, files: list[UploadedFile]) -> ExamPreviewResponse:
        self._require_class(class_id)
        self._check_files(files)
        seen_sha: set[str] = set()
        seen_result: set[tuple[str, str]] = set()
        rows = [self._assess(class_id, n, d, seen_sha, seen_result).row for n, d in files]
        return ExamPreviewResponse(
            class_id=class_id,
            rows=rows,
            ready_count=sum(1 for r in rows if r.status is ExamFileStatus.ready),
        )

    # ----------------------------------------------------------------- confirm
    def confirm(
        self, class_id: str, files: list[UploadedFile], sha256s: list[str]
    ) -> ExamConfirmResponse:
        self._require_class(class_id)
        self._check_files(files)
        if len(sha256s) != len(files):
            raise DomainError(
                ErrorCode.validation_error, "Her dosya için önizlemedeki sha256 gönderilmeli."
            )
        seen_sha: set[str] = set()
        seen_result: set[tuple[str, str]] = set()
        out: list[ExamConfirmRow] = []
        batches: dict[str, tuple[ExamRecord, list[ExamImportItem], list[int]]] = {}
        for (name, data), expected in zip(files, sha256s, strict=True):
            if sha256_of(data) != expected:
                out.append(
                    ExamConfirmRow(
                        file_name=name,
                        status=ExamFileStatus.changed_since_preview,
                        message="Dosya önizlemeden sonra değişti; yeniden önizleyin.",
                    )
                )
                continue
            a = self._assess(class_id, name, data, seen_sha, seen_result)
            if a.row.status is not ExamFileStatus.ready or a.report is None or a.exam is None:
                out.append(
                    ExamConfirmRow(
                        file_name=name,
                        status=a.row.status,
                        message=a.row.message,
                        student_id=a.row.student_id,
                    )
                )
                continue
            item = ExamImportItem(
                sha256=a.row.sha256,
                file_name=name,
                student_id=a.row.student_id or "",
                sitting=a.report.sitting,
                questions=tuple(_stored(q) for q in a.report.questions),
            )
            exam, items, idx = batches.setdefault(a.exam.exam_id, (a.exam, [], []))
            items.append(item)
            idx.append(len(out))
            out.append(
                ExamConfirmRow(
                    file_name=name,
                    status=ExamFileStatus.saved,
                    student_id=item.student_id,
                    exam_id=exam.exam_id,
                )
            )
        for exam, items, _ in batches.values():
            self.exams.save_imports(exam, items)  # one transaction per exam
        return ExamConfirmResponse(
            class_id=class_id,
            rows=out,
            saved_count=sum(1 for r in out if r.status is ExamFileStatus.saved),
        )

    # ------------------------------------------------------- student outcomes
    def student_outcomes(self, student_id: str) -> StudentOutcomesResponse:
        if self.twins.get(student_id) is None:
            raise NotFoundError("Öğrenci bulunamadı.")
        exams = []
        for e in self.exams.exams_for_student(student_id):
            qs = [_question(q) for q in self.exams.questions(student_id, e.exam_id)]
            exams.append(
                StudentExamOutcomes(
                    exam_id=e.exam_id,
                    exam=_info(e),
                    total_points=float(sum((q.points for q in qs), Decimal(0))),
                    max_total=float(sum((q.max_points for q in qs), Decimal(0))),
                    outcomes=analysis.student_outcomes(qs, self.topics.topic_of),
                )
            )
        return StudentOutcomesResponse(student_id=student_id, exams=exams)

    # --------------------------------------------------------- class outcomes
    def class_outcomes(
        self, class_id: str, exam_id: str | None, threshold: int
    ) -> ClassOutcomesResponse:
        self._require_class(class_id)
        exam = self.exams.get_exam(exam_id) if exam_id else self.exams.latest_exam(class_id)
        if exam is None or exam.class_id != class_id:
            raise NotFoundError("Bu sınıf için sınav sonucu yok.")
        roster = self.directory.roster(class_id)
        results = [
            analysis.StudentResult(
                sid,
                analysis.student_outcomes(
                    [_question(q) for q in self.exams.questions(sid, exam.exam_id)],
                    self.topics.topic_of,
                ),
            )
            for sid in self.exams.students_with_results(exam.exam_id)
        ]
        stats = analysis.class_outcomes(results, threshold, self.topics.topic_of)
        return ClassOutcomesResponse(
            class_id=class_id,
            exam_id=exam.exam_id,
            exam=_info(exam),
            threshold=threshold,
            roster_size=len(roster),
            students_with_results=len(results),
            coverage_text=analysis.coverage_text(len(roster), len(results)),
            top_struggles=analysis.top_struggles(stats),
            outcomes=stats,
            generated_at=datetime.now(UTC),
        )

    # --------------------------------------------------------- create student
    def create_student(self, req: CreateStudentRequest) -> CreateStudentResponse:
        self._require_class(req.class_id)
        full_name = " ".join(req.full_name.split())
        words = full_name.split(" ")
        twin = StudentTwin(
            student_id=f"stu_{secrets.token_hex(4)}",
            name=" ".join(words[:-1]) if len(words) > 1 else full_name,
            grade=req.grade,
            topic_mastery={
                t: TopicMastery(
                    assisted_score=0,
                    independent_score=0,
                    status=MasteryStatus.foggy,
                    active_misconceptions=[],
                )
                for t in Topic
            },
            kiko_state=KikoState(
                energy_level=NEW_STUDENT_ENERGY,
                current_zone=Zone.bataklik_gecidi,
                mood=KikoMood.curious,
            ),
        )
        try:
            self.directory.add_student(twin, req.class_id, full_name)
        except DuplicateStudentError as exc:
            raise DomainError(
                ErrorCode.conflict, "Bu sınıfta aynı ad soyadla bir öğrenci var."
            ) from exc
        return CreateStudentResponse(class_id=req.class_id, full_name=full_name, student=twin)

    # ------------------------------------------------------------------- reset
    def reset_class(self, class_id: str) -> None:
        self.exams.reset_class(class_id)
        reset = getattr(self.directory, "reset", None)
        if callable(reset):
            reset()


def _stored(q: Question) -> StoredQuestion:
    return StoredQuestion(q.number, q.outcome, float(q.max_points), float(q.points))


def _question(q: StoredQuestion) -> Question:
    return Question(q.number, q.outcome, Decimal(str(q.max_points)), Decimal(str(q.points)))


def _info(e: ExamRecord) -> ExamInfo:
    return ExamInfo(
        academic_year=e.academic_year, course=e.course, exam_name=e.exam_name, grade=e.grade
    )
