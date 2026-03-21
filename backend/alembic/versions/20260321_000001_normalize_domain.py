"""normalize domain tables

Revision ID: 20260321_000001
Revises: None
Create Date: 2026-03-21 00:00:01
"""

from __future__ import annotations

from datetime import UTC
from datetime import datetime
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "20260321_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())

    legacy_rows: list[dict[str, object]] = []
    if "studies" in tables:
        columns = {column["name"] for column in inspector.get_columns("studies")}
        if "patient_name" in columns and "sample_id" not in columns:
            legacy_rows = [
                dict(row)
                for row in bind.execute(
                    sa.text(
                        """
                        select id, patient_name, patient_id, sample_code, total_proteins, input_kind,
                               source_filename, status, created_at, algorithm_version,
                               fractions, technical_alerts, densitogram
                        from studies
                        order by created_at asc
                        """
                    )
                ).mappings()
            ]
            op.drop_table("studies")

    op.create_table(
        "patients",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("patient_code", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_patients_patient_code", "patients", ["patient_code"], unique=True)

    op.create_table(
        "samples",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("patient_id", sa.String(length=36), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sample_code", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_samples_patient_id", "samples", ["patient_id"], unique=False)
    op.create_index("ix_samples_sample_code", "samples", ["sample_code"], unique=True)

    op.create_table(
        "studies",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("sample_id", sa.String(length=36), sa.ForeignKey("samples.id", ondelete="CASCADE"), nullable=False),
        sa.Column("total_proteins", sa.Float(), nullable=False),
        sa.Column("input_kind", sa.String(length=16), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("algorithm_version", sa.String(length=64), nullable=False),
        sa.Column("technical_alerts", sa.JSON(), nullable=False),
        sa.Column("densitogram", sa.JSON(), nullable=False),
    )
    op.create_index("ix_studies_created_at", "studies", ["created_at"], unique=False)
    op.create_index("ix_studies_sample_id", "studies", ["sample_id"], unique=False)
    op.create_index("ix_studies_status", "studies", ["status"], unique=False)

    op.create_table(
        "fraction_results",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("study_id", sa.String(length=36), sa.ForeignKey("studies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("label", sa.String(length=64), nullable=False),
        sa.Column("percentage", sa.Float(), nullable=False),
        sa.Column("concentration", sa.Float(), nullable=False),
    )
    op.create_index("ix_fraction_results_study_id", "fraction_results", ["study_id"], unique=False)

    if legacy_rows:
        patient_map: dict[str, str] = {}
        sample_map: dict[str, str] = {}

        for row in legacy_rows:
            patient_code = str(row["patient_id"])
            if patient_code not in patient_map:
                patient_id = str(uuid.uuid4())
                patient_map[patient_code] = patient_id
                bind.execute(
                    sa.text(
                        """
                        insert into patients (id, patient_code, full_name, created_at)
                        values (:id, :patient_code, :full_name, :created_at)
                        """
                    ),
                    {
                        "id": patient_id,
                        "patient_code": patient_code,
                        "full_name": row["patient_name"],
                        "created_at": row["created_at"] or datetime.now(UTC),
                    },
                )

            sample_code = str(row["sample_code"])
            if sample_code not in sample_map:
                sample_id = str(uuid.uuid4())
                sample_map[sample_code] = sample_id
                bind.execute(
                    sa.text(
                        """
                        insert into samples (id, patient_id, sample_code, created_at)
                        values (:id, :patient_id, :sample_code, :created_at)
                        """
                    ),
                    {
                        "id": sample_id,
                        "patient_id": patient_map[patient_code],
                        "sample_code": sample_code,
                        "created_at": row["created_at"] or datetime.now(UTC),
                    },
                )

            study_insert = sa.text(
                """
                insert into studies (
                    id, sample_id, total_proteins, input_kind, source_filename, status,
                    created_at, algorithm_version, technical_alerts, densitogram
                )
                values (
                    :id, :sample_id, :total_proteins, :input_kind, :source_filename, :status,
                    :created_at, :algorithm_version, :technical_alerts, :densitogram
                )
                """
            ).bindparams(
                sa.bindparam("technical_alerts", type_=sa.JSON()),
                sa.bindparam("densitogram", type_=sa.JSON()),
            )
            bind.execute(
                study_insert,
                {
                    "id": row["id"],
                    "sample_id": sample_map[sample_code],
                    "total_proteins": row["total_proteins"],
                    "input_kind": row["input_kind"],
                    "source_filename": row["source_filename"],
                    "status": row["status"],
                    "created_at": row["created_at"] or datetime.now(UTC),
                    "algorithm_version": row["algorithm_version"],
                    "technical_alerts": row["technical_alerts"] or [],
                    "densitogram": row["densitogram"] or [],
                },
            )

            for fraction in row["fractions"] or []:
                bind.execute(
                    sa.text(
                        """
                        insert into fraction_results (id, study_id, code, label, percentage, concentration)
                        values (:id, :study_id, :code, :label, :percentage, :concentration)
                        """
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "study_id": row["id"],
                        "code": fraction["code"],
                        "label": fraction["label"],
                        "percentage": fraction["percentage"],
                        "concentration": fraction["concentration"],
                    },
                )


def downgrade() -> None:
    op.drop_index("ix_fraction_results_study_id", table_name="fraction_results")
    op.drop_table("fraction_results")
    op.drop_index("ix_studies_status", table_name="studies")
    op.drop_index("ix_studies_sample_id", table_name="studies")
    op.drop_index("ix_studies_created_at", table_name="studies")
    op.drop_table("studies")
    op.drop_index("ix_samples_sample_code", table_name="samples")
    op.drop_index("ix_samples_patient_id", table_name="samples")
    op.drop_table("samples")
    op.drop_index("ix_patients_patient_code", table_name="patients")
    op.drop_table("patients")