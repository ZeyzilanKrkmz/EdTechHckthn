"""initial schema

Revision ID: 0001
Revises: -
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Embedding kolonu, model/boyut netleşince ayrı migration ile eklenecek.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('content_twins',
    sa.Column('content_id', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('source_platform', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('topic', sa.Text(), nullable=False),
    sa.Column('target_misconception', sa.Text(), nullable=True),
    sa.Column('format', sa.Text(), nullable=False),
    sa.Column('duration_min', sa.SmallInteger(), nullable=False),
    sa.Column('difficulty', sa.Text(), nullable=False),
    sa.Column('why_template', sa.Text(), nullable=False),
    sa.Column('url_verified_on', sa.Date(), nullable=True),
    sa.Column('duration_verified', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('needs_human_review', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.CheckConstraint("btrim(content_id) <> ''", name=op.f('ck_content_twins_content_id_not_blank')),
    sa.CheckConstraint("btrim(source_platform) <> ''", name=op.f('ck_content_twins_source_platform_not_blank')),
    sa.CheckConstraint("btrim(target_misconception) <> ''", name=op.f('ck_content_twins_target_misconception_not_blank')),
    sa.CheckConstraint("btrim(title) <> ''", name=op.f('ck_content_twins_title_not_blank')),
    sa.CheckConstraint("btrim(why_template) <> ''", name=op.f('ck_content_twins_why_template_not_blank')),
    sa.CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name=op.f('ck_content_twins_difficulty_allowed')),
    sa.CheckConstraint("format IN ('short_video', 'interactive_sim', 'reading', 'quiz', 'experiment')", name=op.f('ck_content_twins_format_allowed')),
    sa.CheckConstraint("topic IN ('kati_basinci', 'sivi_basinci', 'gaz_basinci')", name=op.f('ck_content_twins_topic_allowed')),
    sa.CheckConstraint("url ~ '^https?://[^[:space:]]+$'", name=op.f('ck_content_twins_url_http')),
    sa.CheckConstraint('duration_min > 0', name=op.f('ck_content_twins_duration_min_positive')),
    sa.PrimaryKeyConstraint('content_id', name=op.f('pk_content_twins'))
    )
    op.create_index(op.f('ix_content_twins_topic_target_misconception'), 'content_twins', ['topic', 'target_misconception'], unique=False)
    op.create_table('student_twins',
    sa.Column('student_id', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('preferred_formats', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('attention_span_min', sa.SmallInteger(), nullable=False),
    sa.Column('strengths', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('challenges', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('energy_level', sa.SmallInteger(), nullable=False),
    sa.Column('current_zone', sa.Text(), nullable=False),
    sa.Column('mood', sa.Text(), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("btrim(name) <> ''", name=op.f('ck_student_twins_name_not_blank')),
    sa.CheckConstraint("btrim(student_id) <> ''", name=op.f('ck_student_twins_student_id_not_blank')),
    sa.CheckConstraint("current_zone IN ('bataklik_gecidi', 'derin_deniz_ussu', 'zirve_kampi')", name=op.f('ck_student_twins_current_zone_allowed')),
    sa.CheckConstraint("mood IN ('curious', 'thinking', 'happy', 'concerned')", name=op.f('ck_student_twins_mood_allowed')),
    sa.CheckConstraint("preferred_formats <@ ARRAY['short_video', 'interactive_sim', 'reading', 'quiz', 'experiment']::text[]", name=op.f('ck_student_twins_preferred_formats_allowed')),
    sa.CheckConstraint('attention_span_min > 0', name=op.f('ck_student_twins_attention_span_min_positive')),
    sa.CheckConstraint('energy_level BETWEEN 0 AND 100', name=op.f('ck_student_twins_energy_level_range')),
    sa.CheckConstraint('grade BETWEEN 1 AND 12', name=op.f('ck_student_twins_grade_range')),
    sa.PrimaryKeyConstraint('student_id', name=op.f('pk_student_twins'))
    )
    op.create_table('simulation_sessions',
    sa.Column('session_id', sa.Text(), nullable=False),
    sa.Column('student_id', sa.Text(), nullable=False),
    sa.Column('topic', sa.Text(), nullable=False),
    sa.Column('scenario_id', sa.Text(), nullable=False),
    sa.Column('performance_type', sa.Text(), nullable=False),
    sa.Column('state', sa.Text(), server_default=sa.text("'misconception_present'"), nullable=False),
    sa.Column('transcript', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'"), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("btrim(scenario_id) <> ''", name=op.f('ck_simulation_sessions_scenario_id_not_blank')),
    sa.CheckConstraint("btrim(session_id) <> ''", name=op.f('ck_simulation_sessions_session_id_not_blank')),
    sa.CheckConstraint("jsonb_typeof(transcript) = 'array'", name=op.f('ck_simulation_sessions_transcript_array')),
    sa.CheckConstraint("performance_type IN ('assisted', 'independent')", name=op.f('ck_simulation_sessions_performance_type_allowed')),
    sa.CheckConstraint("state IN ('misconception_present', 'depth_probe', 'density_transfer', 'ready_to_evaluate', 'completed')", name=op.f('ck_simulation_sessions_state_allowed')),
    sa.CheckConstraint("topic IN ('kati_basinci', 'sivi_basinci', 'gaz_basinci')", name=op.f('ck_simulation_sessions_topic_allowed')),
    sa.ForeignKeyConstraint(['student_id'], ['student_twins.student_id'], name=op.f('fk_simulation_sessions_student_id_student_twins')),
    sa.PrimaryKeyConstraint('session_id', name=op.f('pk_simulation_sessions')),
    sa.UniqueConstraint('session_id', 'student_id', name=op.f('uq_simulation_sessions_session_id_student_id'))
    )
    op.create_index(op.f('ix_simulation_sessions_student_id'), 'simulation_sessions', ['student_id'], unique=False)
    op.create_table('topic_mastery',
    sa.Column('student_id', sa.Text(), nullable=False),
    sa.Column('topic', sa.Text(), nullable=False),
    sa.Column('assisted_score', sa.SmallInteger(), nullable=False),
    sa.Column('independent_score', sa.SmallInteger(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('active_misconceptions', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('foggy', 'needs_simulation', 'in_progress', 'mastered')", name=op.f('ck_topic_mastery_status_allowed')),
    sa.CheckConstraint("topic IN ('kati_basinci', 'sivi_basinci', 'gaz_basinci')", name=op.f('ck_topic_mastery_topic_allowed')),
    sa.CheckConstraint('assisted_score BETWEEN 0 AND 100', name=op.f('ck_topic_mastery_assisted_score_range')),
    sa.CheckConstraint('independent_score BETWEEN 0 AND 100', name=op.f('ck_topic_mastery_independent_score_range')),
    sa.ForeignKeyConstraint(['student_id'], ['student_twins.student_id'], name=op.f('fk_topic_mastery_student_id_student_twins'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('student_id', 'topic', name=op.f('pk_topic_mastery'))
    )
    op.create_table('learning_evidences',
    sa.Column('evidence_id', sa.Text(), nullable=False),
    sa.Column('student_id', sa.Text(), nullable=False),
    sa.Column('session_id', sa.Text(), nullable=False),
    sa.Column('transcript_hash', sa.String(length=64), nullable=False),
    sa.Column('topic', sa.Text(), nullable=False),
    sa.Column('scenario_id', sa.Text(), nullable=False),
    sa.Column('performance_type', sa.Text(), nullable=False),
    sa.Column('misconception_resolved', sa.Boolean(), nullable=False),
    sa.Column('resolved_tag', sa.Text(), nullable=True),
    sa.Column('confidence_delta', sa.SmallInteger(), nullable=False),
    sa.Column('student_quote', sa.Text(), nullable=False),
    sa.Column('ai_reasoning', sa.Text(), nullable=False),
    sa.Column('teacher_flag', sa.Text(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("btrim(ai_reasoning) <> ''", name=op.f('ck_learning_evidences_ai_reasoning_not_blank')),
    sa.CheckConstraint("btrim(evidence_id) <> ''", name=op.f('ck_learning_evidences_evidence_id_not_blank')),
    sa.CheckConstraint("btrim(scenario_id) <> ''", name=op.f('ck_learning_evidences_scenario_id_not_blank')),
    sa.CheckConstraint("btrim(student_quote) <> ''", name=op.f('ck_learning_evidences_student_quote_not_blank')),
    sa.CheckConstraint("performance_type IN ('assisted', 'independent')", name=op.f('ck_learning_evidences_performance_type_allowed')),
    sa.CheckConstraint("teacher_flag IN ('ready_for_gaz_basinci', 'needs_more_practice', 'needs_teacher_review')", name=op.f('ck_learning_evidences_teacher_flag_allowed')),
    sa.CheckConstraint("topic IN ('kati_basinci', 'sivi_basinci', 'gaz_basinci')", name=op.f('ck_learning_evidences_topic_allowed')),
    sa.CheckConstraint("transcript_hash ~ '^[0-9a-f]{64}$'", name=op.f('ck_learning_evidences_transcript_hash_sha256')),
    sa.CheckConstraint('confidence_delta BETWEEN 0 AND 50', name=op.f('ck_learning_evidences_confidence_delta_range')),
    sa.CheckConstraint('misconception_resolved = (resolved_tag IS NOT NULL)', name=op.f('ck_learning_evidences_resolved_tag_consistent')),
    sa.ForeignKeyConstraint(['session_id', 'student_id'], ['simulation_sessions.session_id', 'simulation_sessions.student_id'], name=op.f('fk_learning_evidences_session_id_simulation_sessions')),
    sa.ForeignKeyConstraint(['student_id'], ['student_twins.student_id'], name=op.f('fk_learning_evidences_student_id_student_twins')),
    sa.PrimaryKeyConstraint('evidence_id', name=op.f('pk_learning_evidences')),
    sa.UniqueConstraint('session_id', 'transcript_hash', name=op.f('uq_learning_evidences_session_id_transcript_hash'))
    )
    op.create_index(op.f('ix_learning_evidences_student_id_created_at'), 'learning_evidences', ['student_id', 'created_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_learning_evidences_student_id_created_at'), table_name='learning_evidences')
    op.drop_table('learning_evidences')
    op.drop_table('topic_mastery')
    op.drop_index(op.f('ix_simulation_sessions_student_id'), table_name='simulation_sessions')
    op.drop_table('simulation_sessions')
    op.drop_table('student_twins')
    op.drop_index(op.f('ix_content_twins_topic_target_misconception'), table_name='content_twins')
    op.drop_table('content_twins')
    op.execute("DROP EXTENSION IF EXISTS vector")
