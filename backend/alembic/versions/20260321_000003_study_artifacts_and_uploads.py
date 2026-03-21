"""add study artifacts and migrate densitograms

Revision ID: 20260321_000003
Revises: 20260321_000002
Create Date: 2026-03-21 00:00:03
"""

from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision = "20260321_000003"
down_revision = "20260321_000002"
branch_labels = None
depends_on = None


study_table = sa.table(
    "studies",
    sa.column("id", sa.String(length=36)),
    sa.column("created_at", sa.DateTime(timezone=True)),
    sa.column("source_filename", sa.String(length=255)),
    sa.column("densitogram", sa.JSON()),
)

study_artifact_table = sa.table(
    "study_artifacts",
    sa.column("id", sa.String(length=36)),
    sa.column("study_id", sa.String(length=36)),
    sa.column("artifact_type", sa.String(length=32)),
    sa.column("storage_kind", sa.String(length=32)),
    sa.column("content_type", sa.String(length=120)),
    sa.column("original_filename", sa.String(length=255)),
    sa.column("file_path", sa.String(length=512)),
    sa.column("size_bytes", sa.BigInteger()),
    sa.column("payload", sa.JSON()),
    sa.column("created_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    op.create_table(
        "study_artifacts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("study_id", sa.String(length=36), sa.ForeignKey("studies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artifact_type", sa.String(length=32), nullable=False),
        sa.Column("storage_kind", sa.String(length=32), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=True),
        sa.Column("file_path", sa.String(length=512), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_study_artifacts_study_id", "study_artifacts", ["study_id"], unique=False)
    op.create_index("ix_study_artifacts_artifact_type", "study_artifacts", ["artifact_type"], unique=False)
    op.create_index("ix_study_artifacts_created_at", "study_artifacts", ["created_at"], unique=False)

    connection = op.get_bind()
    study_rows = connection.execute(
        sa.select(
            study_table.c.id,
            study_table.c.created_at,
            study_table.c.source_filename,
            study_table.c.densitogram,
        )
    ).mappings()

    artifact_rows: list[dict[str, object]] = []
    for row in study_rows:
        artifact_rows.append(
            {
                "id": str(uuid4()),
                "study_id": row["id"],
                "artifact_type": "densitogram",
                "storage_kind": "json",
                "content_type": "application/json",
                "original_filename": f"{row['id']}-densitogram.json",
                "file_path": None,
                "size_bytes": None,
                "payload": row["densitogram"] or [],
                "created_at": row["created_at"],
            }
        )
        artifact_rows.append(
            {
                "id": str(uuid4()),
                "study_id": row["id"],
                "artifact_type": "source_file",
                "storage_kind": "json",
                "content_type": "application/json",
                "original_filename": row["source_filename"],
                "file_path": None,
                "size_bytes": None,
                "payload": {
                    "filename": row["source_filename"],
                    "migrated_without_binary": True,
                },
                "created_at": row["created_at"],
            }
        )

    if artifact_rows:
        op.bulk_insert(study_artifact_table, artifact_rows)

    op.drop_column("studies", "densitogram")


def downgrade() -> None:
    op.add_column("studies", sa.Column("densitogram", sa.JSON(), nullable=True))

    connection = op.get_bind()
    densitogram_rows = connection.execute(
        sa.select(
            study_artifact_table.c.study_id,
            study_artifact_table.c.payload,
        ).where(study_artifact_table.c.artifact_type == "densitogram")
    ).mappings()

    studies_with_densitogram = sa.table(
        "studies",
        sa.column("id", sa.String(length=36)),
        sa.column("densitogram", sa.JSON()),
    )

    for row in densitogram_rows:
        connection.execute(
            studies_with_densitogram.update()
            .where(studies_with_densitogram.c.id == row["study_id"])
            .values(densitogram=row["payload"] or [])
        )

    connection.execute(
        studies_with_densitogram.update()
        .where(studies_with_densitogram.c.densitogram.is_(None))
        .values(densitogram=[])
    )

    op.drop_index("ix_study_artifacts_created_at", table_name="study_artifacts")
    op.drop_index("ix_study_artifacts_artifact_type", table_name="study_artifacts")
    op.drop_index("ix_study_artifacts_study_id", table_name="study_artifacts")
    op.drop_table("study_artifacts")