"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-05-28
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # pgvector extension (created by init.sql, but ensure idempotent)
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "analyses",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("stage", sa.String(50), nullable=True),
        sa.Column("stage_progress", sa.Integer, server_default="0"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_analyses_user_id", "analyses", ["user_id"])
    op.create_index("ix_analyses_status", "analyses", ["status"])

    op.create_table(
        "artifacts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("analysis_id", UUID(as_uuid=True), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_type", sa.String(50), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("file_size_bytes", sa.Integer, nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("upload_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_artifacts_analysis_id", "artifacts", ["analysis_id"])

    op.create_table(
        "pipeline_stage_logs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("analysis_id", UUID(as_uuid=True), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("stage_name", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="running"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("output_json", JSONB, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
    )
    op.create_index("ix_stage_logs_analysis_id", "pipeline_stage_logs", ["analysis_id"])

    op.create_table(
        "reports",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("analysis_id", UUID(as_uuid=True), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("strategy_classification", JSONB, nullable=True),
        sa.Column("risk_profile", JSONB, nullable=True),
        sa.Column("fraud_signals", JSONB, nullable=True),
        sa.Column("reconstructed_series", JSONB, nullable=True),
        sa.Column("feature_vector", JSONB, nullable=True),
        sa.Column("overall_confidence", sa.Float, nullable=True),
        sa.Column("ai_explanation", sa.Text, nullable=True),
        sa.Column("model_version", sa.String(50), nullable=False, server_default="0.1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_reports_analysis_id", "reports", ["analysis_id"])

    op.create_table(
        "strategy_fingerprints",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("report_id", UUID(as_uuid=True), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("strategy_type", sa.String(50), nullable=False),
        sa.Column("risk_tier", sa.String(20), nullable=False),
        sa.Column("is_verified", sa.Boolean, server_default="false"),
        sa.Column("embedding", sa.Text, nullable=True),  # Will be altered to VECTOR type below
        sa.Column("metadata_json", JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    # Alter embedding column to vector type (pgvector)
    op.execute("ALTER TABLE strategy_fingerprints DROP COLUMN embedding")
    op.execute("ALTER TABLE strategy_fingerprints ADD COLUMN embedding vector(1536)")

    op.create_index("ix_fingerprints_report_id", "strategy_fingerprints", ["report_id"])
    op.create_index("ix_fingerprints_strategy_type", "strategy_fingerprints", ["strategy_type"])

    # IVFFlat index is created by seed_db.py after initial data is loaded
    # (pgvector IVFFlat requires data to exist first)


def downgrade() -> None:
    op.drop_index("ix_fingerprints_embedding_ivfflat", table_name="strategy_fingerprints")
    op.drop_table("strategy_fingerprints")
    op.drop_table("reports")
    op.drop_table("pipeline_stage_logs")
    op.drop_table("artifacts")
    op.drop_table("analyses")
    op.drop_table("users")
