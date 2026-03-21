"""add sample metadata and audit events

Revision ID: 20260321_000002
Revises: 20260321_000001
Create Date: 2026-03-21 00:00:02
"""

from alembic import op
import sqlalchemy as sa


revision = "20260321_000002"
down_revision = "20260321_000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("samples", sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("samples", sa.Column("operator_name", sa.String(length=120), nullable=True))
    op.add_column("samples", sa.Column("notes", sa.Text(), nullable=True))

    op.create_table(
        "audit_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("entity_type", sa.String(length=32), nullable=False),
        sa.Column("entity_id", sa.String(length=36), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor", sa.String(length=120), nullable=False),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_audit_events_entity_type", "audit_events", ["entity_type"], unique=False)
    op.create_index("ix_audit_events_entity_id", "audit_events", ["entity_id"], unique=False)
    op.create_index("ix_audit_events_event_at", "audit_events", ["event_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_events_event_at", table_name="audit_events")
    op.drop_index("ix_audit_events_entity_id", table_name="audit_events")
    op.drop_index("ix_audit_events_entity_type", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_column("samples", "notes")
    op.drop_column("samples", "operator_name")
    op.drop_column("samples", "collected_at")