"""drop teacher-entered learning profile and content duration (contract v2)

Revision ID: 0002
Revises: 0001

Upgrade bu sütunlardaki veriyi siler. Downgrade sütunları geri açar ama eski
değerleri getiremez: listeler boş, süre alanları yer tutucu değerle dolar.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None

_FORMATS = "'short_video', 'interactive_sim', 'reading', 'quiz', 'experiment'"


def upgrade() -> None:
    # Sütuna bağlı CHECK constraint'leri PostgreSQL sütunla birlikte kaldırır.
    for column in ('preferred_formats', 'attention_span_min', 'strengths', 'challenges'):
        op.drop_column('student_twins', column)
    for column in ('duration_min', 'duration_verified'):
        op.drop_column('content_twins', column)


def _text_list(name: str) -> sa.Column:
    return sa.Column(name, postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False)


def _required_number(table: str, name: str, placeholder: int) -> None:
    # Dolu tabloya NOT NULL sütun: önce varsayılanla eklenir, sonra varsayılan kaldırılır.
    op.add_column(table, sa.Column(name, sa.SmallInteger(), server_default=sa.text(str(placeholder)), nullable=False))
    op.alter_column(table, name, server_default=None)
    op.create_check_constraint(op.f(f'ck_{table}_{name}_positive'), table, f'{name} > 0')


def downgrade() -> None:
    for name in ('preferred_formats', 'strengths', 'challenges'):
        op.add_column('student_twins', _text_list(name))
    op.create_check_constraint(
        op.f('ck_student_twins_preferred_formats_allowed'), 'student_twins',
        f'preferred_formats <@ ARRAY[{_FORMATS}]::text[]',
    )
    _required_number('student_twins', 'attention_span_min', 6)
    _required_number('content_twins', 'duration_min', 5)
    op.add_column('content_twins', sa.Column('duration_verified', sa.Boolean(), server_default=sa.text('false'), nullable=False))
