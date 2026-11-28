import pytest
from sqlalchemy import delete, func, insert, select
from sqlalchemy.exc import IntegrityError

from app.db.tables import (
    ContentTwin,
    LearningEvidence,
    SimulationSession,
    StudentTwin,
    TopicMastery,
)

STUDENT = dict(
    student_id="stu_ece_8a", name="Ece", grade=8, preferred_formats=["short_video"],
    attention_span_min=6, energy_level=62, current_zone="derin_deniz_ussu", mood="curious",
)
OTHER_STUDENT = {**STUDENT, "student_id": "stu_diger", "name": "Deniz"}
MASTERY = dict(
    student_id="stu_ece_8a", topic="sivi_basinci", assisted_score=70,
    independent_score=35, status="needs_simulation",
)
CONTENT = dict(
    content_id="cnt_sivi_04", title="Aynı Yükseklik, Farklı Kap", source_platform="Fenigma",
    url="https://example.org/resource", topic="sivi_basinci",
    target_misconception="sivi_basinci_kap_sekline_baglidir", format="interactive_sim",
    duration_min=4, difficulty="medium", why_template="Yanılgıyı deneyle görünür kılar.",
)
SESSION = dict(
    session_id="ses_1", student_id="stu_ece_8a", topic="sivi_basinci",
    scenario_id="derin_deniz_baraj_01", performance_type="independent",
)
EVIDENCE = dict(
    evidence_id="ev_9021", student_id="stu_ece_8a", session_id="ses_1",
    transcript_hash="a" * 64, topic="sivi_basinci", scenario_id="derin_deniz_baraj_01",
    performance_type="independent", misconception_resolved=True,
    resolved_tag="sivi_basinci_kap_sekline_baglidir", confidence_delta=35,
    student_quote="Derinlik önemlidir.", ai_reasoning="Derinliği ayırdı.",
    teacher_flag="ready_for_gaz_basinci",
)


@pytest.fixture
def seeded(conn):
    conn.execute(insert(StudentTwin), [STUDENT, OTHER_STUDENT])
    conn.execute(insert(SimulationSession), SESSION)
    return conn


def _rejects(conn, model, row, constraint):
    with pytest.raises(IntegrityError) as error, conn.begin_nested():
        conn.execute(insert(model), row)
    assert error.value.orig.diag.constraint_name == constraint


def test_valid_rows_are_accepted_with_defaults(seeded):
    seeded.execute(insert(TopicMastery), MASTERY)
    seeded.execute(insert(ContentTwin), CONTENT)
    seeded.execute(insert(LearningEvidence), EVIDENCE)

    assert seeded.execute(select(SimulationSession.state, SimulationSession.transcript)).one() == (
        "misconception_present", [],
    )
    assert seeded.execute(
        select(ContentTwin.duration_verified, ContentTwin.needs_human_review)
    ).one() == (False, True)


@pytest.mark.parametrize(
    ("model", "base", "change", "constraint"),
    [
        (StudentTwin, STUDENT, {"name": "   "}, "ck_student_twins_name_not_blank"),
        (StudentTwin, STUDENT, {"grade": 13}, "ck_student_twins_grade_range"),
        (StudentTwin, STUDENT, {"energy_level": 101}, "ck_student_twins_energy_level_range"),
        (StudentTwin, STUDENT, {"attention_span_min": 0}, "ck_student_twins_attention_span_min_positive"),
        (StudentTwin, STUDENT, {"mood": "angry"}, "ck_student_twins_mood_allowed"),
        (StudentTwin, STUDENT, {"current_zone": "x"}, "ck_student_twins_current_zone_allowed"),
        (StudentTwin, STUDENT, {"preferred_formats": ["podcast"]}, "ck_student_twins_preferred_formats_allowed"),
        (TopicMastery, MASTERY, {"assisted_score": -1}, "ck_topic_mastery_assisted_score_range"),
        (TopicMastery, MASTERY, {"independent_score": 101}, "ck_topic_mastery_independent_score_range"),
        (TopicMastery, MASTERY, {"status": "done"}, "ck_topic_mastery_status_allowed"),
        (TopicMastery, MASTERY, {"topic": "isik"}, "ck_topic_mastery_topic_allowed"),
        (TopicMastery, MASTERY, {"student_id": "stu_yok"}, "fk_topic_mastery_student_id_student_twins"),
        (ContentTwin, CONTENT, {"url": "ftp://x"}, "ck_content_twins_url_http"),
        (ContentTwin, CONTENT, {"duration_min": 0}, "ck_content_twins_duration_min_positive"),
        (ContentTwin, CONTENT, {"format": "podcast"}, "ck_content_twins_format_allowed"),
        (ContentTwin, CONTENT, {"difficulty": "extreme"}, "ck_content_twins_difficulty_allowed"),
        (SimulationSession, SESSION, {"session_id": "ses_2", "state": "paused"}, "ck_simulation_sessions_state_allowed"),
        (SimulationSession, SESSION, {"session_id": "ses_2", "transcript": {}}, "ck_simulation_sessions_transcript_array"),
        (LearningEvidence, EVIDENCE, {"performance_type": "guided"}, "ck_learning_evidences_performance_type_allowed"),
        (LearningEvidence, EVIDENCE, {"confidence_delta": 51}, "ck_learning_evidences_confidence_delta_range"),
        (LearningEvidence, EVIDENCE, {"student_quote": " "}, "ck_learning_evidences_student_quote_not_blank"),
        (LearningEvidence, EVIDENCE, {"transcript_hash": "abc"}, "ck_learning_evidences_transcript_hash_sha256"),
        (LearningEvidence, EVIDENCE, {"resolved_tag": None}, "ck_learning_evidences_resolved_tag_consistent"),
        (LearningEvidence, EVIDENCE, {"misconception_resolved": False}, "ck_learning_evidences_resolved_tag_consistent"),
        (LearningEvidence, EVIDENCE, {"teacher_flag": "ok"}, "ck_learning_evidences_teacher_flag_allowed"),
        # Başka öğrencinin oturumuna evidence bağlanamaz.
        (LearningEvidence, EVIDENCE, {"student_id": "stu_diger"}, "fk_learning_evidences_session_id_simulation_sessions"),
    ],
)
def test_invalid_rows_are_rejected(seeded, model, base, change, constraint):
    if model is StudentTwin:
        change = {"student_id": "stu_yeni", **change}
    _rejects(seeded, model, {**base, **change}, constraint)


def test_same_transcript_cannot_create_second_evidence(seeded):
    seeded.execute(insert(LearningEvidence), EVIDENCE)
    _rejects(
        seeded, LearningEvidence, {**EVIDENCE, "evidence_id": "ev_2"},
        "uq_learning_evidences_session_id_transcript_hash",
    )


def test_one_mastery_row_per_student_topic(seeded):
    seeded.execute(insert(TopicMastery), MASTERY)
    _rejects(seeded, TopicMastery, MASTERY, "pk_topic_mastery")


def test_deleting_student_cascades_mastery_only(seeded):
    seeded.execute(insert(TopicMastery), MASTERY)
    # Oturumu olan öğrenci silinemez.
    with pytest.raises(IntegrityError), seeded.begin_nested():
        seeded.execute(delete(StudentTwin).where(StudentTwin.student_id == "stu_ece_8a"))

    seeded.execute(delete(SimulationSession))
    seeded.execute(delete(StudentTwin).where(StudentTwin.student_id == "stu_ece_8a"))
    assert seeded.scalar(select(func.count()).select_from(TopicMastery)) == 0
