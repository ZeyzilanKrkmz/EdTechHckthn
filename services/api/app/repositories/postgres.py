"""PostgreSQL repository'leri (GIZEM-DB-02). Port tanımları: app/orchestration/ports.py."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from decimal import Decimal

from sqlalchemy import Engine, create_engine, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.db import seed, tables
from app.db.config import database_url
from app.models import (
    ChatMessage,
    ComponentHealth,
    ContentTwin,
    KikoState,
    LearningEvidence,
    PerformanceType,
    SimulationState,
    StudentTwin,
    Topic,
    TopicMastery,
)
from app.orchestration.ports import (
    DuplicateStudentError,
    ExamImportItem,
    ExamRecord,
    RosterEntry,
    SimulationSession,
    StoredQuestion,
)
from app.oyss.analysis import exam_id_for
from app.oyss.parser import tr_normalize
from app.repositories import errors
from app.repositories.rules import checked_mastery, checked_performance_type


def make_engine(url: URL | str | None = None) -> Engine:
    # hide_parameters: öğrenci metni hata mesajı ve loglara düşmesin.
    return create_engine(
        url or database_url(),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )


@contextmanager
def _transaction(engine: Engine) -> Iterator[Session]:
    """Tek transaction; hata olursa tümü geri alınır."""
    try:
        with Session(engine) as session, session.begin():
            yield session
    except IntegrityError:
        # `from None`: PostgreSQL hata detayı satır içeriğini taşıyabilir.
        raise errors.conflict() from None
    except OperationalError:
        raise errors.unavailable() from None


def _twin(row: tables.StudentTwin, mastery: list[tables.TopicMastery]) -> StudentTwin:
    return StudentTwin(
        student_id=row.student_id,
        name=row.name,
        grade=row.grade,
        topic_mastery={
            m.topic: TopicMastery(
                assisted_score=m.assisted_score,
                independent_score=m.independent_score,
                status=m.status,
                active_misconceptions=m.active_misconceptions,
            )
            for m in mastery
        },
        kiko_state=KikoState(
            energy_level=row.energy_level, current_zone=row.current_zone, mood=row.mood
        ),
    )


def _from_row(model, row):
    """Satırdan yalnız kontratta bulunan alanları alır."""
    return model.model_validate({name: getattr(row, name) for name in model.model_fields})


class PostgresStudentTwinRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get(self, student_id: str) -> StudentTwin | None:
        found = self._load(tables.StudentTwin.student_id == student_id)
        return found[0] if found else None

    def list_all(self) -> list[StudentTwin]:
        return self._load()

    def _load(self, *where) -> list[StudentTwin]:
        # Tek sorgu: twin ve skorlar aynı anlık görüntüden okunur.
        query = (
            select(tables.StudentTwin, tables.TopicMastery)
            .outerjoin(
                tables.TopicMastery,
                tables.TopicMastery.student_id == tables.StudentTwin.student_id,
            )
            .where(*where)
            .order_by(tables.StudentTwin.student_id, tables.TopicMastery.topic)
        )
        with _transaction(self._engine) as db:
            grouped: dict[str, tuple[tables.StudentTwin, list[tables.TopicMastery]]] = {}
            for student, mastery in db.execute(query):
                entry = grouped.setdefault(student.student_id, (student, []))
                if mastery is not None:
                    entry[1].append(mastery)
            return [_twin(student, mastery) for student, mastery in grouped.values()]


class PostgresContentTwinRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_by_topic(self, topic: Topic) -> list[ContentTwin]:
        query = (
            select(tables.ContentTwin)
            .where(tables.ContentTwin.topic == topic.value)
            .order_by(tables.ContentTwin.content_id)
        )
        with _transaction(self._engine) as db:
            return [_from_row(ContentTwin, row) for row in db.scalars(query)]


class PostgresLearningEvidenceRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_for_student(self, student_id: str) -> list[LearningEvidence]:
        table = tables.LearningEvidence
        query = (
            select(table)
            .where(table.student_id == student_id)
            .order_by(table.created_at, table.evidence_id)
        )
        with _transaction(self._engine) as db:
            return [_from_row(LearningEvidence, row) for row in db.scalars(query)]

    def get_for_session(self, session_id: str) -> LearningEvidence | None:
        table = tables.LearningEvidence
        query = (
            select(table)
            .where(table.session_id == session_id)
            .order_by(table.created_at.desc(), table.evidence_id)
            .limit(1)
        )
        with _transaction(self._engine) as db:
            row = db.scalars(query).first()
            return _from_row(LearningEvidence, row) if row else None

    def record_with_twin(
        self,
        session_id: str,
        transcript_hash: str,
        evidence: LearningEvidence,
        updated_twin: StudentTwin,
    ) -> bool:
        if evidence.student_id != updated_twin.student_id:
            raise errors.conflict("Evidence ve twin farklı öğrencilere ait.")
        with _transaction(self._engine) as db:
            # Aynı öğrencinin yazımları sıraya girer.
            _lock_student(db, evidence.student_id)
            inserted = db.execute(
                insert(tables.LearningEvidence)
                .values(
                    session_id=session_id,
                    transcript_hash=transcript_hash,
                    **evidence.model_dump(mode="json"),
                )
                .on_conflict_do_nothing(index_elements=["session_id", "transcript_hash"])
                .returning(tables.LearningEvidence.evidence_id)
            ).first()
            if inserted is None:
                return False
            row = db.get(tables.TopicMastery, (evidence.student_id, evidence.topic.value))
            current = _from_row(TopicMastery, row) if row else None
            mastery = checked_mastery(current, updated_twin, evidence)
            _save_twin(db, updated_twin, evidence.topic, mastery)
            return True


def _lock_student(db: Session, student_id: str) -> None:
    query = (
        select(tables.StudentTwin.student_id)
        .where(tables.StudentTwin.student_id == student_id)
        .with_for_update()
    )
    if db.execute(query).first() is None:
        raise errors.twin_missing()


def _save_twin(db: Session, twin: StudentTwin, topic: Topic, mastery: TopicMastery) -> None:
    """Yalnız evidence'ın etkilediği alanları yazar: Kiko durumu ve ilgili konu."""
    db.execute(
        update(tables.StudentTwin)
        .where(tables.StudentTwin.student_id == twin.student_id)
        .values(**twin.kiko_state.model_dump(mode="json"), updated_at=func.now())
    )
    db.execute(
        update(tables.TopicMastery)
        .where(
            tables.TopicMastery.student_id == twin.student_id,
            tables.TopicMastery.topic == topic.value,
        )
        .values(**mastery.model_dump(mode="json"), updated_at=func.now())
    )


class PostgresSimulationSessionRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def create(self, session: SimulationSession) -> None:
        with _transaction(self._engine) as db:
            db.add(
                tables.SimulationSession(
                    session_id=session.session_id,
                    student_id=session.student_id,
                    scenario_id=session.scenario_id,
                    topic=session.topic.value,
                    performance_type=session.performance_type.value,
                    state=session.state.value,
                    transcript=[m.model_dump(mode="json") for m in session.transcript],
                )
            )

    def get(self, session_id: str) -> SimulationSession | None:
        with _transaction(self._engine) as db:
            row = db.get(tables.SimulationSession, session_id)
            if row is None:
                return None
            return SimulationSession(
                session_id=row.session_id,
                student_id=row.student_id,
                scenario_id=row.scenario_id,
                topic=Topic(row.topic),
                performance_type=PerformanceType(row.performance_type),
                state=SimulationState(row.state),
                transcript=[ChatMessage.model_validate(m) for m in row.transcript],
            )

    def save(self, session: SimulationSession) -> None:
        """state, transcript ve (yalnız independent -> assisted) performance_type yazılır.

        Başka yazarın mesajını ezen kayıt reddedilir.
        """
        transcript = [m.model_dump(mode="json") for m in session.transcript]
        with _transaction(self._engine) as db:
            row = db.get(tables.SimulationSession, session.session_id, with_for_update=True)
            if row is None:
                raise errors.session_missing()
            if transcript[: len(row.transcript)] != row.transcript:
                raise errors.conflict("Oturum başka bir istekle güncellendi.")
            row.performance_type = checked_performance_type(
                PerformanceType(row.performance_type), session.performance_type
            ).value
            row.state = session.state.value
            row.transcript = transcript
            row.updated_at = func.now()


class PostgresDemoResetService:
    """Öğrenciyi ve içerikleri seed haline döndürür (GIZEM-DB-05). Tek transaction."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def reset(self, student_id: str) -> None:
        twin = next((t for t in seed.load_students() if t.student_id == student_id), None)
        # Seed'i olmayan öğrencinin verisi silinmez.
        if twin is None:
            raise errors.twin_missing()
        contents = seed.load_contents()
        with _transaction(self._engine) as db:
            _lock_student(db, student_id)
            for table in (tables.LearningEvidence, tables.SimulationSession, tables.TopicMastery):
                db.execute(delete(table).where(table.student_id == student_id))
            db.execute(
                update(tables.StudentTwin)
                .where(tables.StudentTwin.student_id == student_id)
                .values(**seed.student_columns(twin), updated_at=func.now())
            )
            seed.insert_mastery(db, twin)
            seed.write_contents(db, contents)


class PostgresHealthProbe:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def health(self) -> ComponentHealth:
        try:
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:  # health asla hata fırlatmaz
            return ComponentHealth.unavailable
        return ComponentHealth.ok


# --------------------------------------------------------------------------- #
# OYSS (GIZEM-DB-06). Davranış referansı: app/orchestration/oyss_memory.py
# --------------------------------------------------------------------------- #

_FULL_NAME_UNIQUE = "uq_student_twins_class_id_full_name_key"


class PostgresClassDirectory:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def class_exists(self, class_id: str) -> bool:
        with _transaction(self._engine) as db:
            return db.get(tables.SchoolClass, class_id) is not None

    def roster(self, class_id: str) -> list[RosterEntry]:
        s = tables.StudentTwin
        query = (
            select(s.student_id, func.coalesce(s.full_name, s.name))
            .where(s.class_id == class_id)
            .order_by(s.student_id)
        )
        with _transaction(self._engine) as db:
            return [RosterEntry(student_id, name) for student_id, name in db.execute(query)]

    def class_of(self, student_id: str) -> str | None:
        s = tables.StudentTwin
        with _transaction(self._engine) as db:
            return db.scalar(select(s.class_id).where(s.student_id == student_id))

    def add_student(self, twin: StudentTwin, class_id: str, full_name: str) -> None:
        values = {
            **seed.student_columns(twin),
            "class_id": class_id,
            "full_name": full_name,
            "full_name_key": tr_normalize(full_name),
            "added_in_app": True,
        }
        try:
            with Session(self._engine) as db, db.begin():
                db.execute(insert(tables.StudentTwin).values(values))
                seed.insert_mastery(db, twin)
        except IntegrityError as exc:
            # Eşzamanlı iki ekleme de burada yakalanır: benzersizlik veritabanında.
            if getattr(exc.orig.diag, "constraint_name", None) == _FULL_NAME_UNIQUE:
                raise DuplicateStudentError("duplicate full name") from None
            raise errors.conflict() from None
        except OperationalError:
            raise errors.unavailable() from None


def _exam(row: tables.Exam) -> ExamRecord:
    return ExamRecord(
        exam_id=row.exam_id,
        class_id=row.class_id,
        academic_year=row.academic_year,
        course=row.course,
        exam_name=row.exam_name,
        grade=row.grade,
    )


class PostgresExamResultRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def _exams(self, query) -> list[ExamRecord]:
        with _transaction(self._engine) as db:
            return [_exam(row) for row in db.scalars(query)]

    def _exists(self, *where) -> bool:
        with _transaction(self._engine) as db:
            return db.scalar(select(tables.ExamImport.sha256).where(*where).limit(1)) is not None

    def find_exam(
        self, class_id: str, academic_year: str, course: str, exam_name: str
    ) -> ExamRecord | None:
        return self.get_exam(exam_id_for(class_id, academic_year, course, exam_name))

    def get_exam(self, exam_id: str) -> ExamRecord | None:
        found = self._exams(select(tables.Exam).where(tables.Exam.exam_id == exam_id))
        return found[0] if found else None

    def latest_exam(self, class_id: str) -> ExamRecord | None:
        e = tables.Exam
        found = self._exams(
            select(e).where(e.class_id == class_id).order_by(e.created_at.desc(), e.exam_id).limit(1)
        )
        return found[0] if found else None

    def exams_for_student(self, student_id: str) -> list[ExamRecord]:
        e, i = tables.Exam, tables.ExamImport
        return self._exams(
            select(e)
            .join(i, i.exam_id == e.exam_id)
            .where(i.student_id == student_id)
            .order_by(e.created_at, e.exam_id)
        )

    def has_import(self, sha256: str) -> bool:
        return self._exists(tables.ExamImport.sha256 == sha256)

    def has_result(self, student_id: str, exam_id: str) -> bool:
        i = tables.ExamImport
        return self._exists(i.student_id == student_id, i.exam_id == exam_id)

    def save_imports(self, exam: ExamRecord, items: list[ExamImportItem]) -> None:
        """Tek transaction: bir kayıt çakışırsa sınav dahil hiçbiri yazılmaz (409)."""
        with _transaction(self._engine) as db:
            db.execute(insert(tables.Exam).values(asdict(exam)).on_conflict_do_nothing())
            for item in items:
                db.execute(
                    insert(tables.ExamImport).values(
                        sha256=item.sha256,
                        exam_id=exam.exam_id,
                        student_id=item.student_id,
                        file_name=item.file_name,
                        sitting=item.sitting,
                    )
                )
                for q in item.questions:
                    db.execute(
                        insert(tables.ExamQuestionResult).values(
                            student_id=item.student_id,
                            exam_id=exam.exam_id,
                            question_no=q.number,
                            outcome=q.outcome,
                            max_score=Decimal(str(q.max_points)),
                            score=Decimal(str(q.points)),
                        )
                    )

    def questions(self, student_id: str, exam_id: str) -> list[StoredQuestion]:
        r = tables.ExamQuestionResult
        query = (
            select(r)
            .where(r.student_id == student_id, r.exam_id == exam_id)
            .order_by(r.question_no)
        )
        with _transaction(self._engine) as db:
            return [
                StoredQuestion(q.question_no, q.outcome, float(q.max_score), float(q.score))
                for q in db.scalars(query)
            ]

    def students_with_results(self, exam_id: str) -> list[str]:
        i = tables.ExamImport
        with _transaction(self._engine) as db:
            return list(
                db.scalars(
                    select(i.student_id).where(i.exam_id == exam_id).order_by(i.student_id)
                )
            )

    def reset_class(self, class_id: str) -> None:
        """Sınıfın sınav verisini ve uygulamadan eklenen öğrencilerini tek transaction'da siler.

        Seed öğrencileri ve örnek sınıf kalır.
        """
        s = tables.StudentTwin
        with _transaction(self._engine) as db:
            added = list(
                db.scalars(
                    select(s.student_id)
                    .where(s.class_id == class_id, s.added_in_app)
                    .with_for_update()
                )
            )
            # Sınav silinince yükleme ve soru sonuçları cascade ile silinir.
            db.execute(delete(tables.Exam).where(tables.Exam.class_id == class_id))
            if added:
                # Skorlar öğrenciyle cascade silinir; oturum ve evidence FK'ları cascade değil.
                for table in (tables.LearningEvidence, tables.SimulationSession, s):
                    db.execute(delete(table).where(table.student_id.in_(added)))


class PostgresOutcomeTopicMap:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def topic_of(self, outcome: str) -> Topic | None:
        m = tables.OutcomeTopic
        with _transaction(self._engine) as db:
            found = db.scalar(select(m.topic).where(m.outcome_key == tr_normalize(outcome)))
        return Topic(found) if found else None


@dataclass(frozen=True)
class PostgresRepositories:
    twins: PostgresStudentTwinRepository
    contents: PostgresContentTwinRepository
    evidence: PostgresLearningEvidenceRepository
    sessions: PostgresSimulationSessionRepository
    db_health: PostgresHealthProbe
    demo_reset: PostgresDemoResetService
    directory: PostgresClassDirectory
    exams: PostgresExamResultRepository
    outcome_topics: PostgresOutcomeTopicMap


def postgres_repositories(engine: Engine | None = None) -> PostgresRepositories:
    engine = engine or make_engine()
    return PostgresRepositories(
        twins=PostgresStudentTwinRepository(engine),
        contents=PostgresContentTwinRepository(engine),
        evidence=PostgresLearningEvidenceRepository(engine),
        sessions=PostgresSimulationSessionRepository(engine),
        db_health=PostgresHealthProbe(engine),
        demo_reset=PostgresDemoResetService(engine),
        directory=PostgresClassDirectory(engine),
        exams=PostgresExamResultRepository(engine),
        outcome_topics=PostgresOutcomeTopicMap(engine),
    )
