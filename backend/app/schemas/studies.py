from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


InputKind = Literal["image", "curve"]
StudyStatus = Literal["processed", "review_required"]
FractionCode = Literal["ALB", "A1", "A2", "BET", "GAM"]
ProfileCategory = Literal[
    "normal",
    "monoclonal",
    "polyclonal",
    "hypogammaglobulinemia",
    "inflammatory",
    "other",
]
EXPECTED_FRACTION_CODES = ("ALB", "A1", "A2", "BET", "GAM")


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
    code: FractionCode
    label: str
    percentage: float
    concentration: float


class FractionSegmentation(BaseModel):
    code: FractionCode
    label: str
    start_x: float
    end_x: float
    peak_x: float
    peak_y: float
    percentage: float


class FractionReference(BaseModel):
    code: FractionCode
    percentage: float = Field(ge=0, le=100)
    concentration: float | None = Field(default=None, ge=0)


class CalibrationComparison(BaseModel):
    code: FractionCode
    label: str
    algorithm_percentage: float
    reference_percentage: float
    delta_percentage: float
    algorithm_concentration: float
    reference_concentration: float
    delta_concentration: float


class CalibrationSummary(BaseModel):
    mean_absolute_percentage_error: float
    max_absolute_percentage_error: float
    mean_absolute_concentration_error: float
    within_two_percentage_points: int
    within_five_percentage_points: int
    reference_total_percentage: float


class StudyCalibrationUpsertRequest(BaseModel):
    actor: str = Field(default="system", min_length=1, max_length=120)
    notes: str | None = Field(default=None, max_length=1000)
    case_label: str | None = Field(default=None, max_length=120)
    reference_method: str | None = Field(default=None, max_length=120)
    profile_category: ProfileCategory | None = None
    fractions: list[FractionReference] = Field(min_length=5, max_length=5)

    @model_validator(mode="after")
    def validate_reference(self) -> "StudyCalibrationUpsertRequest":
        codes = [fraction.code for fraction in self.fractions]
        if sorted(codes) != sorted(EXPECTED_FRACTION_CODES):
            raise ValueError("Calibration fractions must include ALB, A1, A2, BET and GAM exactly once.")

        total_percentage = sum(fraction.percentage for fraction in self.fractions)
        if not 99.0 <= total_percentage <= 101.0:
            raise ValueError("Calibration percentages must sum approximately 100.")
        return self


class StudyCalibrationRecord(BaseModel):
    calibrated_at: datetime
    calibrated_by: str
    notes: str | None = None
    case_label: str | None = None
    reference_method: str | None = None
    profile_category: ProfileCategory | None = None
    fractions: list[FractionReference]
    comparisons: list[CalibrationComparison]
    summary: CalibrationSummary


class ValidationInputKindSummary(BaseModel):
    input_kind: InputKind
    calibrated_studies: int
    mean_absolute_percentage_error: float
    max_absolute_percentage_error: float
    mean_absolute_concentration_error: float


class ValidationProfileCategorySummary(BaseModel):
    profile_category: str
    calibrated_studies: int
    mean_absolute_percentage_error: float
    max_absolute_percentage_error: float
    mean_absolute_concentration_error: float


class ValidationFractionSummary(BaseModel):
    code: FractionCode
    label: str
    calibrated_studies: int
    mean_absolute_percentage_error: float
    max_absolute_percentage_error: float
    mean_absolute_concentration_error: float
    within_two_percentage_points: int
    within_five_percentage_points: int


class ValidationStudySummary(BaseModel):
    study_id: str
    patient_name: str
    patient_id: str
    sample_code: str
    input_kind: InputKind
    algorithm_version: str
    calibrated_at: datetime
    calibrated_by: str
    case_label: str | None = None
    reference_method: str | None = None
    profile_category: ProfileCategory | None = None
    mean_absolute_percentage_error: float
    max_absolute_percentage_error: float


class ValidationSummaryRecord(BaseModel):
    total_studies: int
    calibrated_studies: int
    mean_absolute_percentage_error: float
    max_absolute_percentage_error: float
    mean_absolute_concentration_error: float
    fully_within_two_percentage_points: int
    fully_within_five_percentage_points: int
    by_input_kind: list[ValidationInputKindSummary]
    by_profile_category: list[ValidationProfileCategorySummary]
    by_fraction: list[ValidationFractionSummary]
    recent_calibrations: list[ValidationStudySummary]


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
    fraction_segments: list[FractionSegmentation]
    technical_alerts: list[str]
    densitogram: list[DensitogramPoint]
    calibration: StudyCalibrationRecord | None = None


class AuditEventRecord(BaseModel):
    id: str
    entity_type: str
    entity_id: str
    action: str
    actor: str
    event_at: datetime
    payload: dict[str, object]
