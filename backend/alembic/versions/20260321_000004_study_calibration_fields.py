"""add calibration fields to studies

Revision ID: 20260321_000004
Revises: 20260321_000003
Create Date: 2026-03-21 00:00:04
"""

from alembic import op
import sqlalchemy as sa


revision = "20260321_000004"
down_revision = "20260321_000003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("studies", sa.Column("calibration_payload", sa.JSON(), nullable=True))
    op.add_column("studies", sa.Column("calibrated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("studies", sa.Column("calibrated_by", sa.String(length=120), nullable=True))
    op.add_column("studies", sa.Column("calibration_notes", sa.String(length=1000), nullable=True))


def downgrade() -> None:
    op.drop_column("studies", "calibration_notes")
    op.drop_column("studies", "calibrated_by")
    op.drop_column("studies", "calibrated_at")
    op.drop_column("studies", "calibration_payload")