"""Initial 16-table schema and accessibility feature seed.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-24
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

UUID = sa.Uuid(as_uuid=True)
JSONB = sa.JSON().with_variant(postgresql.JSONB, "postgresql")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", UUID, primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("account_status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("email_verified", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint("account_status IN ('active', 'inactive', 'blocked')", name="ck_users_account_status"),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "user_profiles",
        sa.Column("profile_id", UUID, primary_key=True),
        sa.Column("user_id", UUID, sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("full_name", sa.String(150)),
        sa.Column("date_of_birth", sa.Date),
        sa.Column("phone_number", sa.String(20)),
        sa.Column("education_level", sa.String(100)),
        sa.Column("profile_image", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", name="uq_user_profiles_user"),
    )
    op.create_index("ix_user_profiles_user_id", "user_profiles", ["user_id"])

    op.create_table(
        "accessibility_features",
        sa.Column("feature_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("feature_name", sa.String(100), nullable=False),
        sa.Column("category", sa.String(100)),
        sa.Column("description", sa.Text),
        sa.Column("is_available", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("feature_name", name="uq_accessibility_features_name"),
    )
    op.create_index("ix_accessibility_features_feature_name", "accessibility_features", ["feature_name"])

    op.create_table(
        "user_feature_preferences",
        sa.Column("preference_id", UUID, primary_key=True),
        sa.Column("user_id", UUID, sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("feature_id", sa.Integer, sa.ForeignKey("accessibility_features.feature_id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_enabled", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("configuration", JSONB),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "feature_id", name="uq_user_feature_preference"),
    )
    op.create_index("ix_user_feature_preferences_user_id", "user_feature_preferences", ["user_id"])
    op.create_index("ix_user_feature_preferences_feature_id", "user_feature_preferences", ["feature_id"])

    op.create_table(
        "notebooks",
        sa.Column("notebook_id", UUID, primary_key=True),
        sa.Column("user_id", UUID, sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("notebook_title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("visibility", sa.String(20), nullable=False, server_default="private"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("visibility IN ('public', 'private')", name="ck_notebooks_visibility"),
        sa.CheckConstraint("status IN ('draft', 'processing', 'ready', 'failed')", name="ck_notebooks_status"),
    )
    op.create_index("ix_notebooks_user_id", "notebooks", ["user_id"])

    op.create_table(
        "notebook_sources",
        sa.Column("source_id", UUID, primary_key=True),
        sa.Column("notebook_id", UUID, sa.ForeignKey("notebooks.notebook_id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_type", sa.String(20), nullable=False),
        sa.Column("source_title", sa.String(255)),
        sa.Column("source_text", sa.Text),
        sa.Column("source_url", sa.Text),
        sa.Column("file_name", sa.String(255)),
        sa.Column("file_path", sa.Text),
        sa.Column("file_type", sa.String(50)),
        sa.Column("file_size", sa.BigInteger),
        sa.Column("processing_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("source_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("source_type IN ('text', 'url', 'document')", name="ck_sources_type"),
        sa.CheckConstraint(
            "processing_status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_sources_processing_status",
        ),
        sa.CheckConstraint(
            "(source_type = 'text' AND source_text IS NOT NULL AND length(trim(source_text)) > 0) OR "
            "(source_type = 'url' AND source_url IS NOT NULL AND length(trim(source_url)) > 0) OR "
            "(source_type = 'document' AND file_name IS NOT NULL AND file_path IS NOT NULL)",
            name="ck_sources_type_data",
        ),
    )
    op.create_index("ix_notebook_sources_notebook_id", "notebook_sources", ["notebook_id"])

    op.create_table(
        "source_processing_jobs",
        sa.Column("job_id", UUID, primary_key=True),
        sa.Column("source_id", UUID, sa.ForeignKey("notebook_sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("processing_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("processing_step", sa.String(100)),
        sa.Column("chunk_count", sa.Integer),
        sa.Column("embedding_model", sa.String(150)),
        sa.Column("vector_database", sa.String(50)),
        sa.Column("vector_collection", sa.String(255)),
        sa.Column("error_message", sa.Text),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "processing_status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_jobs_processing_status",
        ),
    )
    op.create_index("ix_source_processing_jobs_source_id", "source_processing_jobs", ["source_id"])

    op.create_table(
        "ai_conversations",
        sa.Column("conversation_id", UUID, primary_key=True),
        sa.Column("notebook_id", UUID, sa.ForeignKey("notebooks.notebook_id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", UUID, sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("conversation_title", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ai_conversations_notebook_id", "ai_conversations", ["notebook_id"])
    op.create_index("ix_ai_conversations_user_id", "ai_conversations", ["user_id"])

    op.create_table(
        "ai_messages",
        sa.Column("message_id", UUID, primary_key=True),
        sa.Column("conversation_id", UUID, sa.ForeignKey("ai_conversations.conversation_id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("message_type", sa.String(30), nullable=False, server_default="text"),
        sa.Column("message_content", sa.Text),
        sa.Column("message_metadata", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("role IN ('user', 'assistant', 'system')", name="ck_messages_role"),
        sa.CheckConstraint(
            "message_type IN ('text', 'chapter', 'summary', 'question')", name="ck_messages_type"
        ),
    )
    op.create_index("ix_ai_messages_conversation_id", "ai_messages", ["conversation_id"])

    op.create_table(
        "ai_message_sources",
        sa.Column("source_reference_id", UUID, primary_key=True),
        sa.Column("message_id", UUID, sa.ForeignKey("ai_messages.message_id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", UUID, sa.ForeignKey("notebook_sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_identifier", sa.String(255)),
        sa.Column("page_number", sa.Integer),
        sa.Column("relevance_score", sa.Numeric(8, 6)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ai_message_sources_message_id", "ai_message_sources", ["message_id"])
    op.create_index("ix_ai_message_sources_source_id", "ai_message_sources", ["source_id"])

    op.create_table(
        "activities",
        sa.Column("activity_id", UUID, primary_key=True),
        sa.Column("user_id", UUID, sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("notebook_id", UUID, sa.ForeignKey("notebooks.notebook_id", ondelete="SET NULL")),
        sa.Column("activity_title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("activity_type", sa.String(30), nullable=False, server_default="assignment"),
        sa.Column("visibility", sa.String(20), nullable=False, server_default="private"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("total_marks", sa.Numeric(8, 2)),
        sa.Column("duration_minutes", sa.Integer),
        sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("activity_type IN ('assignment', 'assessment')", name="ck_activities_type"),
        sa.CheckConstraint("visibility IN ('public', 'private')", name="ck_activities_visibility"),
        sa.CheckConstraint("status IN ('draft', 'published', 'archived')", name="ck_activities_status"),
    )
    op.create_index("ix_activities_user_id", "activities", ["user_id"])
    op.create_index("ix_activities_notebook_id", "activities", ["notebook_id"])

    op.create_table(
        "activity_questions",
        sa.Column("question_id", UUID, primary_key=True),
        sa.Column("activity_id", UUID, sa.ForeignKey("activities.activity_id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_text", sa.Text, nullable=False),
        sa.Column("question_type", sa.String(20), nullable=False),
        sa.Column("marks", sa.Numeric(8, 2), server_default="1.00"),
        sa.Column("sequence_order", sa.Integer),
        sa.Column("expected_answer", sa.Text),
        sa.Column("explanation", sa.Text),
        sa.CheckConstraint("question_type IN ('mcq', 'descriptive')", name="ck_questions_type"),
    )
    op.create_index("ix_activity_questions_activity_id", "activity_questions", ["activity_id"])

    op.create_table(
        "question_options",
        sa.Column("option_id", UUID, primary_key=True),
        sa.Column("question_id", UUID, sa.ForeignKey("activity_questions.question_id", ondelete="CASCADE"), nullable=False),
        sa.Column("option_text", sa.Text, nullable=False),
        sa.Column("is_correct", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("sequence_order", sa.Integer),
        sa.UniqueConstraint("question_id", "option_id", name="uq_option_question"),
    )
    op.create_index("ix_question_options_question_id", "question_options", ["question_id"])

    op.create_table(
        "activity_attempts",
        sa.Column("attempt_id", UUID, primary_key=True),
        sa.Column("activity_id", UUID, sa.ForeignKey("activities.activity_id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", UUID, sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("attempt_number", sa.Integer, nullable=False, server_default="1"),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.Column("attempt_status", sa.String(20), nullable=False, server_default="in_progress"),
        sa.Column("obtained_marks", sa.Numeric(8, 2)),
        sa.CheckConstraint(
            "attempt_status IN ('in_progress', 'submitted', 'evaluated')", name="ck_attempts_status"
        ),
        sa.UniqueConstraint("activity_id", "user_id", "attempt_number", name="uq_attempt_number"),
    )
    op.create_index("ix_activity_attempts_activity_id", "activity_attempts", ["activity_id"])
    op.create_index("ix_activity_attempts_user_id", "activity_attempts", ["user_id"])

    op.create_table(
        "question_responses",
        sa.Column("response_id", UUID, primary_key=True),
        sa.Column("attempt_id", UUID, sa.ForeignKey("activity_attempts.attempt_id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", UUID, sa.ForeignKey("activity_questions.question_id", ondelete="CASCADE"), nullable=False),
        sa.Column("answer_text", sa.Text),
        sa.Column("marks_awarded", sa.Numeric(8, 2)),
        sa.Column("feedback", sa.Text),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),
        sa.UniqueConstraint("response_id", "question_id", name="uq_response_question"),
    )
    op.create_index("ix_question_responses_attempt_id", "question_responses", ["attempt_id"])
    op.create_index("ix_question_responses_question_id", "question_responses", ["question_id"])

    op.create_table(
        "response_selected_options",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("response_id", UUID, nullable=False),
        sa.Column("question_id", UUID, nullable=False),
        sa.Column("option_id", UUID, nullable=False),
        sa.ForeignKeyConstraint(
            ["response_id", "question_id"],
            ["question_responses.response_id", "question_responses.question_id"],
            ondelete="CASCADE",
            name="fk_selected_response_question",
        ),
        sa.ForeignKeyConstraint(
            ["question_id", "option_id"],
            ["question_options.question_id", "question_options.option_id"],
            ondelete="CASCADE",
            name="fk_selected_question_option",
        ),
        sa.UniqueConstraint("response_id", "option_id", name="uq_response_option"),
    )
    op.create_index("ix_response_selected_options_response_id", "response_selected_options", ["response_id"])
    op.create_index("ix_response_selected_options_question_id", "response_selected_options", ["question_id"])
    op.create_index("ix_response_selected_options_option_id", "response_selected_options", ["option_id"])

    from backend.app.services.accessibility_catalog import seed_accessibility_features

    with Session(bind=op.get_bind()) as db:
        seed_accessibility_features(db)


def downgrade() -> None:
    for table in [
        "response_selected_options", "question_responses", "activity_attempts",
        "question_options", "activity_questions", "activities", "ai_message_sources",
        "ai_messages", "ai_conversations", "source_processing_jobs", "notebook_sources",
        "notebooks", "user_feature_preferences", "accessibility_features",
        "user_profiles", "users",
    ]:
        op.drop_table(table)
