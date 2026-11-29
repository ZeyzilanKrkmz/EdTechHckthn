"""Migration 0003 kısıtları: sınıf, ad benzersizliği ve sınav sonuçları."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError

SHA = "a" * 64


def run(conn, sql, **params):
    return conn.execute(text(sql), params)


def rejected(conn, sql, **params):
    """Hatalı yazım reddedilir ve dış transaction kullanılabilir kalır."""
    savepoint = conn.begin_nested()
    with pytest.raises((IntegrityError, DataError)):
        run(conn, sql, **params)
    savepoint.rollback()


STUDENT = (
    "INSERT INTO student_twins (student_id, name, grade, energy_level, current_zone, mood,"
    " class_id, full_name, full_name_key)"
    " VALUES (:id, 'X', 8, 50, 'derin_deniz_ussu', 'curious', :class_id, :full_name, :key)"
)
EXAM = (
    "INSERT INTO exams (exam_id, class_id, academic_year, course, exam_name, grade)"
    " VALUES (:id, 'cls_t', :year, 'Fen Bilimleri', :name, 8)"
)
IMPORT = (
    "INSERT INTO exam_imports (sha256, exam_id, student_id, file_name, sitting)"
    " VALUES (:sha, :exam, :student, 'a.xlsx', :sitting)"
)
RESULT = (
    "INSERT INTO exam_question_results"
    " (student_id, exam_id, question_no, outcome, max_score, score)"
    " VALUES ('stu_a', 'exm_a', :no, 'Kazanım', :max, :score)"
)


@pytest.fixture
def school(conn):
    run(conn, "INSERT INTO classes (class_id, name, grade) VALUES ('cls_t', '8-T', 8)")
    run(conn, STUDENT, id="stu_a", class_id="cls_t", full_name="Ayşe Test", key="ayşe test")
    run(conn, EXAM, id="exm_a", year="2026-2027", name="1. Ortak Sınav")
    run(conn, IMPORT, sha=SHA, exam="exm_a", student="stu_a", sitting="asil")
    return conn


def test_valid_results_including_boundaries(school):
    run(school, RESULT, no=1, max=15, score=0)
    run(school, RESULT, no=2, max="12.5", score="12.5")
    assert run(school, "SELECT count(*) FROM exam_question_results").scalar() == 2


@pytest.mark.parametrize(
    ("max_score", "score"),
    [(0, 0), (10, -1), (10, 11), (1001, 1), ("NaN", 1), (10, "NaN")],
)
def test_invalid_scores_are_rejected(school, max_score, score):
    rejected(school, RESULT, no=1, max=max_score, score=score)


def test_duplicate_question_and_zero_question_number(school):
    run(school, RESULT, no=1, max=10, score=5)
    rejected(school, RESULT, no=1, max=10, score=7)
    rejected(school, RESULT, no=0, max=10, score=5)


def test_same_file_or_second_result_is_rejected(school):
    run(school, STUDENT, id="stu_b", class_id="cls_t", full_name="Can Test", key="can test")
    rejected(school, IMPORT, sha=SHA, exam="exm_a", student="stu_b", sitting="asil")
    rejected(school, IMPORT, sha="b" * 64, exam="exm_a", student="stu_a", sitting="mazeret")
    rejected(school, IMPORT, sha="kısa", exam="exm_a", student="stu_b", sitting="asil")
    rejected(school, IMPORT, sha="c" * 64, exam="exm_a", student="stu_b", sitting="başka")


def test_same_exam_twice_and_bad_year_are_rejected(school):
    rejected(school, EXAM, id="exm_b", year="2026-2027", name="1. Ortak Sınav")
    rejected(school, EXAM, id="exm_c", year="2026", name="2. Ortak Sınav")


def test_full_name_is_unique_inside_a_class(school):
    add = {"id": "stu_b", "class_id": "cls_t"}
    rejected(school, STUDENT, **add, full_name="AYŞE TEST", key="ayşe test")
    rejected(school, STUDENT, **add, full_name="Yalnız Ad", key=None)
    rejected(school, STUDENT, **add, full_name="   ", key="x")
    rejected(school, STUDENT, id="stu_b", class_id="cls_yok", full_name="Can", key="can")
    # Sınıfsız eski satırlar kısıta takılmaz.
    for student_id in ("stu_c", "stu_d"):
        run(school, STUDENT, id=student_id, class_id=None, full_name=None, key=None)


def test_deleting_a_student_removes_their_results(school):
    run(school, RESULT, no=1, max=10, score=5)
    run(school, "DELETE FROM student_twins WHERE student_id = 'stu_a'")
    assert run(school, "SELECT count(*) FROM exam_imports").scalar() == 0
    assert run(school, "SELECT count(*) FROM exam_question_results").scalar() == 0
