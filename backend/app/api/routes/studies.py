from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from pydantic import ValidationError

from app.repositories.study_repository import StudyRepository
from app.repositories.study_repository import get_study_repository
from app.schemas.studies import AuditEventRecord
from app.schemas.studies import InputKind
from app.schemas.studies import StudyCalibrationRecord
from app.schemas.studies import StudyCalibrationUpsertRequest
from app.schemas.studies import StudyCreateRequest
from app.schemas.studies import StudyRecord
from app.schemas.studies import ValidationSummaryRecord
from app.services.analysis import AnalysisInputError
from app.services.analysis import build_study_record
from app.services.artifact_storage import ArtifactStorageService
from app.services.artifact_storage import get_artifact_storage_service
from app.services.validation_reports import build_validation_summary_csv
from app.services.validation_reports import build_validation_summary_pdf
from app.services.validation_reports import build_study_report_pdf

router = APIRouter()


@router.get("", response_model=list[StudyRecord])
def list_studies(
    repository: StudyRepository = Depends(get_study_repository),
) -> list[StudyRecord]:
    return repository.list_all()


@router.get("/validation/summary", response_model=ValidationSummaryRecord)
def get_validation_summary(
    repository: StudyRepository = Depends(get_study_repository),
) -> ValidationSummaryRecord:
    return repository.get_validation_summary()


@router.get("/validation/summary/export.csv")
def export_validation_summary_csv(
    repository: StudyRepository = Depends(get_study_repository),
) -> Response:
    summary = repository.get_validation_summary()
    filename = f"prosoft-validation-summary-{datetime.now().strftime('%Y%m%d-%H%M%S')}.csv"
    return Response(
        content=build_validation_summary_csv(summary),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/validation/summary/export.pdf")
def export_validation_summary_pdf(
    repository: StudyRepository = Depends(get_study_repository),
) -> Response:
    summary = repository.get_validation_summary()
    filename = f"prosoft-validation-summary-{datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"
    return Response(
        content=build_validation_summary_pdf(summary),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{study_id}/report.pdf")
def export_study_report_pdf(
    study_id: str,
    repository: StudyRepository = Depends(get_study_repository),
) -> Response:
    study = repository.get(study_id)
    if study is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found",
        )

    filename = f"prosoft-study-{study.sample_code}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"
    return Response(
        content=build_study_report_pdf(study),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{study_id}/audit", response_model=list[AuditEventRecord])
def get_study_audit(
    study_id: str,
    repository: StudyRepository = Depends(get_study_repository),
) -> list[AuditEventRecord]:
    study = repository.get(study_id)
    if study is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found",
        )
    return repository.list_audit_events(study_id)


@router.get("/{study_id}/calibration", response_model=StudyCalibrationRecord)
def get_study_calibration(
    study_id: str,
    repository: StudyRepository = Depends(get_study_repository),
) -> StudyCalibrationRecord:
    study = repository.get(study_id)
    if study is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found",
        )

    calibration = repository.get_calibration(study_id)
    if calibration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calibration not found",
        )
    return calibration


@router.post("/{study_id}/calibration", response_model=StudyCalibrationRecord)
def save_study_calibration(
    study_id: str,
    payload: StudyCalibrationUpsertRequest,
    repository: StudyRepository = Depends(get_study_repository),
) -> StudyCalibrationRecord:
    calibration = repository.save_calibration(study_id, payload)
    if calibration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found",
        )
    return calibration


@router.get("/{study_id}", response_model=StudyRecord)
def get_study(
    study_id: str,
    repository: StudyRepository = Depends(get_study_repository),
) -> StudyRecord:
    study = repository.get(study_id)
    if study is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found",
        )
    return study


@router.post("/analyze", response_model=StudyRecord, status_code=status.HTTP_201_CREATED)
async def analyze_study(
    patient_name: Annotated[str, Form(...)],
    patient_id: Annotated[str, Form(...)],
    sample_code: Annotated[str, Form(...)],
    total_proteins: Annotated[float, Form(...)],
    input_kind: Annotated[InputKind, Form(...)],
    source_file: UploadFile = File(...),
    sample_collected_at: Annotated[datetime | None, Form()] = None,
    sample_operator_name: Annotated[str | None, Form()] = None,
    sample_notes: Annotated[str | None, Form()] = None,
    audit_actor: Annotated[str, Form()] = "system",
    repository: StudyRepository = Depends(get_study_repository),
    storage: ArtifactStorageService = Depends(get_artifact_storage_service),
) -> StudyRecord:
    try:
        file_bytes = await source_file.read()
        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty.",
            )

        source_filename = _resolve_upload_filename(source_file, input_kind)
        source_content_type = source_file.content_type
        payload = StudyCreateRequest(
            patient_name=patient_name,
            patient_id=patient_id,
            sample_code=sample_code,
            total_proteins=total_proteins,
            input_kind=input_kind,
            source_filename=source_filename,
            sample_collected_at=sample_collected_at,
            sample_operator_name=_optional_text(sample_operator_name),
            sample_notes=_optional_text(sample_notes),
            audit_actor=audit_actor.strip() or "system",
        )
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors()) from exc
    finally:
        await source_file.close()

    try:
        study = build_study_record(
            payload,
            file_bytes=file_bytes,
            source_content_type=source_content_type,
        )
    except AnalysisInputError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    source_artifact = storage.save_source_file(
        study.id,
        original_filename=source_filename,
        content_type=source_content_type,
        file_bytes=file_bytes,
    )
    densitogram_artifact = storage.build_densitogram_artifact(study)

    try:
        return repository.save(
            study,
            actor=payload.audit_actor,
            artifacts=[source_artifact, densitogram_artifact],
        )
    except Exception:
        storage.delete_file(source_artifact.file_path)
        raise


def _resolve_upload_filename(source_file: UploadFile, input_kind: InputKind) -> str:
    filename = Path(source_file.filename or "").name.strip()
    if filename:
        return filename
    return "uploaded-profile.png" if input_kind == "image" else "uploaded-profile.csv"


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None
