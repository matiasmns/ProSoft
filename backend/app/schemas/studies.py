from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


InputKind = Literal["image", "curve"]
StudyStatus = Literal["processed", "review_required"]


class StudyCreateRequest(BaseModel):
    patient_name: str = Field(min_length=3, max_length=120)
    patient_id: str = Field(min_length=1, max_length=64)
    sample_code: str = Field(min_length=1, max_length=64)
    total_proteins: float = Field(gt=0, le=20)
    input_kind: InputKind
    source_filename: str = Field(min_length=1, max_length=255)
    sample_collected_at: datetime | None = None
    sample_operator_name: str | None = Field(default=None, max_length=120)
    sample_notes: str | None = Field(default=None, max_length=1000)
    audit_actor: str = Field(default="system", min_length=1, max_length=120)


class StudyArtifactCreate(BaseModel):
    artifact_type: str = Field(min_length=1, max_length=32)
    storage_kind: str = Field(min_length=1, max_length=32)
    content_type: str | None = Field(default=None, max_length=120)
    original_filename: str | None = Field(default=None, max_length=255)
    file_path: str | None = Field(default=None, max_length=512)
    size_bytes: int | None = Field(default=None, ge=0)
    payload: dict[str, Any] | list[dict[str, Any]] | None = None


class FractionResult(BaseModel):
    code: str
    label: str
    percentage: float
    concentration: float


class DensitogramPoint(BaseModel):
    x: float
    y: float


class StudyRecord(BaseModel):
    id: str
    patient_name: str
    patient_id: str
    sample_code: str
    sample_collected_at: datetime | None = None
    sample_operator_name: str | None = None
    sample_notes: str | None = None
    total_proteins: float
    input_kind: InputKind
    source_filename: str
    status: StudyStatus
    created_at: datetime
    algorithm_version: str
    fractions: list[FractionResult]
    technical_alerts: list[str]
    densitogram: list[DensitogramPoint]


class AuditEventRecord(BaseModel):
    id: str
    entity_type: str
    entity_id: str
    action: str
    actor: str
    event_at: datetime
    payload: dict[str, object]