"""classes and OYSS exam results (GIZEM-DB-06, K-021 G-1)

Revision ID: 0003
Revises: 0002

Yalnız ekleme yapar; mevcut satırlar değişmez. Downgrade yeni tabloları ve
sütunları (içlerindeki sınıf ve sınav verisiyle birlikte) siler.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def _check(table: str, name: str, condition: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(condition, name=op.f(f'ck_{table}_{name}'))


def _not_blank(table: str, column: str) -> sa.CheckConstraint:
    return _check(table, f'{column}_not_blank', f"btrim({column}) <> ''")


def _created_at() -> sa.Column:
    return sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False)


def upgrade() -> None:
    op.create_table(
        'classes',
        sa.Column('class_id', sa.Text(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('grade', sa.SmallInteger(), nullable=False),
        _not_blank('classes', 'class_id'),
        _not_blank('classes', 'name'),
        _check('classes', 'grade_range', 'grade BETWEEN 1 AND 12'),
        sa.PrimaryKeyConstraint('class_id', name=op.f('pk_classes')),
    )

    op.add_column('student_twins', sa.Column('class_id', sa.Text(), nullable=True))
    op.add_column('student_twins', sa.Column('full_name', sa.Text(), nullable=True))
    op.add_column('student_twins', sa.Column('full_name_key', sa.Text(), nullable=True))
    for column in ('is_sample', 'added_in_app'):
        op.add_column('student_twins', sa.Column(column, sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.create_foreign_key(
        op.f('fk_student_twins_class_id_classes'), 'student_twins', 'classes', ['class_id'], ['class_id'],
    )
    op.create_check_constraint(
        op.f('ck_student_twins_full_name_with_key'), 'student_twins',
        '(full_name IS NULL) = (full_name_key IS NULL)',
    )
    for column in ('full_name', 'full_name_key'):
        op.create_check_constraint(op.f(f'ck_student_twins_{column}_not_blank'), 'student_twins', f"btrim({column}) <> ''")
    # Aynı sınıfta aynı ad iki kez olamaz; class_id aynı zamanda sınıf sorgularının indeksi.
    op.create_unique_constraint(
        op.f('uq_student_twins_class_id_full_name_key'), 'student_twins', ['class_id', 'full_name_key'],
    )

    op.create_table(
        'exams',
        sa.Column('exam_id', sa.Text(), nullable=False),
        sa.Column('class_id', sa.Text(), nullable=False),
        sa.Column('academic_year', sa.Text(), nullable=False),
        sa.Column('course', sa.Text(), nullable=False),
        sa.Column('exam_name', sa.Text(), nullable=False),
        sa.Column('grade', sa.SmallInteger(), nullable=False),
        _created_at(),
        _not_blank('exams', 'exam_id'),
        _not_blank('exams', 'course'),
        _not_blank('exams', 'exam_name'),
        _check('exams', 'academic_year_format', "academic_year ~ '^[0-9]{4}-[0-9]{4}$'"),
        _check('exams', 'grade_range', 'grade BETWEEN 1 AND 12'),
        sa.ForeignKeyConstraint(['class_id'], ['classes.class_id'], name=op.f('fk_exams_class_id_classes')),
        sa.PrimaryKeyConstraint('exam_id', name=op.f('pk_exams')),
        sa.UniqueConstraint('class_id', 'academic_year', 'course', 'exam_name', name=op.f('uq_exams_class_id_academic_year_course_exam_name')),
    )

    op.create_table(
        'exam_imports',
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('exam_id', sa.Text(), nullable=False),
        sa.Column('student_id', sa.Text(), nullable=False),
        sa.Column('file_name', sa.Text(), nullable=False),
        sa.Column('sitting', sa.Text(), nullable=False),
        _created_at(),
        _check('exam_imports', 'sha256_format', "sha256 ~ '^[0-9a-f]{64}$'"),
        _check('exam_imports', 'sitting_allowed', "sitting IN ('asil', 'mazeret')"),
        _not_blank('exam_imports', 'file_name'),
        sa.ForeignKeyConstraint(['exam_id'], ['exams.exam_id'], name=op.f('fk_exam_imports_exam_id_exams'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['student_id'], ['student_twins.student_id'], name=op.f('fk_exam_imports_student_id_student_twins'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('sha256', name=op.f('pk_exam_imports')),
        # Bir öğrencinin bir sınavda tek sonucu olur (Asıl ya da Mazeret).
        sa.UniqueConstraint('student_id', 'exam_id', name=op.f('uq_exam_imports_student_id_exam_id')),
    )
    op.create_index(op.f('ix_exam_imports_exam_id'), 'exam_imports', ['exam_id'])

    op.create_table(
        'exam_question_results',
        sa.Column('student_id', sa.Text(), nullable=False),
        sa.Column('exam_id', sa.Text(), nullable=False),
        sa.Column('question_no', sa.Integer(), nullable=False),
        sa.Column('outcome', sa.Text(), nullable=False),
        sa.Column('max_score', sa.Numeric(), nullable=False),
        sa.Column('score', sa.Numeric(), nullable=False),
        _check('exam_question_results', 'question_no_positive', 'question_no > 0'),
        _not_blank('exam_question_results', 'outcome'),
        # Üst sınır NaN'ı da reddeder (PostgreSQL'de NaN her sayıdan büyük sayılır).
        _check('exam_question_results', 'max_score_range', 'max_score > 0 AND max_score <= 1000'),
        _check('exam_question_results', 'score_range', 'score >= 0 AND score <= max_score'),
        sa.ForeignKeyConstraint(
            ['student_id', 'exam_id'], ['exam_imports.student_id', 'exam_imports.exam_id'],
            name=op.f('fk_exam_question_results_student_id_exam_imports'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('student_id', 'exam_id', 'question_no', name=op.f('pk_exam_question_results')),
    )

    op.create_table(
        'outcome_topic_map',
        sa.Column('outcome_key', sa.Text(), nullable=False),
        sa.Column('outcome', sa.Text(), nullable=False),
        sa.Column('topic', sa.Text(), nullable=False),
        _not_blank('outcome_topic_map', 'outcome_key'),
        _not_blank('outcome_topic_map', 'outcome'),
        _check('outcome_topic_map', 'topic_allowed', "topic IN ('kati_basinci', 'sivi_basinci', 'gaz_basinci')"),
        sa.PrimaryKeyConstraint('outcome_key', name=op.f('pk_outcome_topic_map')),
    )


def downgrade() -> None:
    for table in ('outcome_topic_map', 'exam_question_results', 'exam_imports', 'exams'):
        op.drop_table(table)
    # Sütuna bağlı constraint'leri PostgreSQL sütunla birlikte kaldırır.
    for column in ('class_id', 'full_name', 'full_name_key', 'is_sample', 'added_in_app'):
        op.drop_column('student_twins', column)
    op.drop_table('classes')
