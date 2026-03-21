from datetime import UTC, datetime
from uuid import uuid4

from fastapi import Depends
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from sqlalchemy.orm import selectinload

from app.db.session import get_db_session
from app.models.audit_event import AuditEventModel
from app.models.fraction_result import FractionResultModel
from app.models.patient import PatientModel
from app.models.sample import SampleModel
from app.models.study import StudyModel
from app.models.study_artifact import StudyArtifactModel
from app.schemas.studies import AuditEventRecord
from app.schemas.studies import CalibrationComparison
from app.schemas.studies import CalibrationSummary
from app.schemas.studies import DensitogramPoint
from app.schemas.studies import FractionReference
from app.schemas.studies import FractionResult
from app.schemas.studies import StudyArtifactCreate
from app.schemas.studies import StudyCalibrationRecord
from app.schemas.studies import StudyCalibrationUpsertRequest
from app.schemas.studies import StudyRecord
from app.schemas.studies import ValidationFractionSummary
from app.schemas.studies import ValidationInputKindSummary
from app.schemas.studies import ValidationProfileCategorySummary
from app.schemas.studies import ValidationStudySummary
from app.schemas.studies import ValidationSummaryRecord
from app.services.analysis import build_fraction_segments_from_densitogram


FRACTION_ORDER = {"ALB": 0, "A1": 1, "A2": 2, "BET": 3, "GAM": 4}
INPUT_KIND_ORDER = ("image", "curve")
PROFILE_CATEGORY_ORDER = (
    "normal",
    "monoclonal",
    "polyclonal",
    "hypogammaglobulinemia",
    "inflammatory",
    "other",
    "unspecified",
)


class StudyRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> list[StudyRecord]:
        statement = (
            select(StudyModel)
            .options(
                joinedload(StudyModel.sample).joinedload(SampleModel.patient),
                selectinload(StudyModel.fraction_results),
                selectinload(StudyModel.artifacts),
            )
            .order_by(StudyModel.created_at.desc())
        )
        return [self._to_schema(model) for model in self.session.scalars(statement).unique().all()]

    def get(self, study_id: str) -> StudyRecord | None:
        model = self._get_model(study_id)
        if model is None:
            return None
        return self._to_schema(model)

    def get_calibration(self, study_id: str) -> StudyCalibrationRecord | None:
        model = self._get_model(study_id)
        if model is None:
            return None
        return self._build_calibration_schema(model)

    def get_validation_summary(self) -> ValidationSummaryRecord:
        statement = (
            select(StudyModel)
            .options(
                joinedload(StudyModel.sample).joinedload(SampleModel.patient),
                selectinload(StudyModel.fraction_results),
                selectinload(StudyModel.artifacts),
            )
            .order_by(StudyModel.created_at.desc())
        )
        models = self.session.scalars(statement).unique().all()
        total_studies = len(models)

        calibrated_entries: list[tuple[StudyModel, StudyCalibrationRecord]] = []
        for model in models:
            calibration = self._build_calibration_schema(model)
            if calibration is not None:
                calibrated_entries.append((model, calibration))

        if not calibrated_entries:
            return ValidationSummaryRecord(
                total_studies=total_studies,
                calibrated_studies=0,
                mean_absolute_percentage_error=0.0,
                max_absolute_percentage_error=0.0,
                mean_absolute_concentration_error=0.0,
                fully_within_two_percentage_points=0,
                fully_within_five_percentage_points=0,
                by_input_kind=[
                    ValidationInputKindSummary(
                        input_kind=input_kind,
                        calibrated_studies=0,
                        mean_absolute_percentage_error=0.0,
                        max_absolute_percentage_error=0.0,
                        mean_absolute_concentration_error=0.0,
                    )
                    for input_kind in INPUT_KIND_ORDER
                ],
                by_profile_category=[
                    ValidationProfileCategorySummary(
                        profile_category=profile_category,
                        calibrated_studies=0,
                        mean_absolute_percentage_error=0.0,
                        max_absolute_percentage_error=0.0,
                        mean_absolute_concentration_error=0.0,
                    )
                    for profile_category in PROFILE_CATEGORY_ORDER
                ],
                by_fraction=[],
                recent_calibrations=[],
            )

        overall_mean_pct = round(
            sum(item.summary.mean_absolute_percentage_error for _, item in calibrated_entries) / len(calibrated_entries),
            2,
        )
        overall_max_pct = round(
            max(item.summary.max_absolute_percentage_error for _, item in calibrated_entries),
            2,
        )
        overall_mean_conc = round(
            sum(item.summary.mean_absolute_concentration_error for _, item in calibrated_entries) / len(calibrated_entries),
            2,
        )
        fully_within_two = sum(
            1
            for _, item in calibrated_entries
            if item.summary.within_two_percentage_points == len(item.comparisons)
        )
        fully_within_five = sum(
            1
            for _, item in calibrated_entries
            if item.summary.within_five_percentage_points == len(item.comparisons)
        )

        input_kind_accumulator: dict[str, dict[str, float | int]] = {
            input_kind: {
                "count": 0,
                "sum_mean_pct": 0.0,
                "max_pct": 0.0,
                "sum_mean_conc": 0.0,
            }
            for input_kind in INPUT_KIND_ORDER
        }
        profile_category_accumulator: dict[str, dict[str, float | int]] = {
            profile_category: {
                "count": 0,
                "sum_mean_pct": 0.0,
                "max_pct": 0.0,
                "sum_mean_conc": 0.0,
            }
            for profile_category in PROFILE_CATEGORY_ORDER
        }
        fraction_accumulator: dict[str, dict[str, float | int | str]] = {}

        for model, calibration in calibrated_entries:
            input_kind_metrics = input_kind_accumulator[model.input_kind]
            input_kind_metrics["count"] = int(input_kind_metrics["count"]) + 1
            input_kind_metrics["sum_mean_pct"] = float(input_kind_metrics["sum_mean_pct"]) + calibration.summary.mean_absolute_percentage_error
            input_kind_metrics["sum_mean_conc"] = float(input_kind_metrics["sum_mean_conc"]) + calibration.summary.mean_absolute_concentration_error
            input_kind_metrics["max_pct"] = max(
                float(input_kind_metrics["max_pct"]),
                calibration.summary.max_absolute_percentage_error,
            )

            profile_category = calibration.profile_category or "unspecified"
            profile_metrics = profile_category_accumulator[profile_category]
            profile_metrics["count"] = int(profile_metrics["count"]) + 1
            profile_metrics["sum_mean_pct"] = float(profile_metrics["sum_mean_pct"]) + calibration.summary.mean_absolute_percentage_error
            profile_metrics["sum_mean_conc"] = float(profile_metrics["sum_mean_conc"]) + calibration.summary.mean_absolute_concentration_error
            profile_metrics["max_pct"] = max(
                float(profile_metrics["max_pct"]),
                calibration.summary.max_absolute_percentage_error,
            )

            for comparison in calibration.comparisons:
                fraction_metrics = fraction_accumulator.setdefault(
                    comparison.code,
                    {
                        "code": comparison.code,
                        "label": comparison.label,
                        "count": 0,
                        "sum_abs_pct": 0.0,
                        "max_abs_pct": 0.0,
                        "sum_abs_conc": 0.0,
                        "within_two": 0,
                        "within_five": 0,
                    },
                )
                absolute_pct = abs(comparison.delta_percentage)
                absolute_conc = abs(comparison.delta_concentration)
                fraction_metrics["count"] = int(fraction_metrics["count"]) + 1
                fraction_metrics["sum_abs_pct"] = float(fraction_metrics["sum_abs_pct"]) + absolute_pct
                fraction_metrics["sum_abs_conc"] = float(fraction_metrics["sum_abs_conc"]) + absolute_conc
                fraction_metrics["max_abs_pct"] = max(float(fraction_metrics["max_abs_pct"]), absolute_pct)
                if absolute_pct <= 2.0:
                    fraction_metrics["within_two"] = int(fraction_metrics["within_two"]) + 1
                if absolute_pct <= 5.0:
                    fraction_metrics["within_five"] = int(fraction_metrics["within_five"]) + 1

        by_input_kind = [
            ValidationInputKindSummary(
                input_kind=input_kind,
                calibrated_studies=int(metrics["count"]),
                mean_absolute_percentage_error=round(
                    float(metrics["sum_mean_pct"]) / int(metrics["count"]),
                    2,
                ) if int(metrics["count"]) else 0.0,
                max_absolute_percentage_error=round(float(metrics["max_pct"]), 2),
                mean_absolute_concentration_error=round(
                    float(metrics["sum_mean_conc"]) / int(metrics["count"]),
                    2,
                ) if int(metrics["count"]) else 0.0,
            )
            for input_kind, metrics in input_kind_accumulator.items()
        ]

        by_profile_category = [
            ValidationProfileCategorySummary(
                profile_category=profile_category,
                calibrated_studies=int(metrics["count"]),
                mean_absolute_percentage_error=round(
                    float(metrics["sum_mean_pct"]) / int(metrics["count"]),
                    2,
                ) if int(metrics["count"]) else 0.0,
                max_absolute_percentage_error=round(float(metrics["max_pct"]), 2),
                mean_absolute_concentration_error=round(
                    float(metrics["sum_mean_conc"]) / int(metrics["count"]),
                    2,
                ) if int(metrics["count"]) else 0.0,
            )
            for profile_category, metrics in profile_category_accumulator.items()
        ]

        by_fraction = [
            ValidationFractionSummary(
                code=code,
                label=str(metrics["label"]),
                calibrated_studies=int(metrics["count"]),
                mean_absolute_percentage_error=round(
                    float(metrics["sum_abs_pct"]) / int(metrics["count"]),
                    2,
                ),
                max_absolute_percentage_error=round(float(metrics["max_abs_pct"]), 2),
                mean_absolute_concentration_error=round(
                    float(metrics["sum_abs_conc"]) / int(metrics["count"]),
                    2,
                ),
                within_two_percentage_points=int(metrics["within_two"]),
                within_five_percentage_points=int(metrics["within_five"]),
            )
            for code, metrics in sorted(
                fraction_accumulator.items(),
                key=lambda item: FRACTION_ORDER.get(item[0], 999),
            )
        ]

        recent_calibrations = [
            ValidationStudySummary(
                study_id=model.id,
                patient_name=model.sample.patient.full_name,
                patient_id=model.sample.patient.patient_code,
                sample_code=model.sample.sample_code,
                input_kind=model.input_kind,
                algorithm_version=model.algorithm_version,
                calibrated_at=calibration.calibrated_at,
                calibrated_by=calibration.calibrated_by,
                case_label=calibration.case_label,
                reference_method=calibration.reference_method,
                profile_category=calibration.profile_category,
                mean_absolute_percentage_error=calibration.summary.mean_absolute_percentage_error,
                max_absolute_percentage_error=calibration.summary.max_absolute_percentage_error,
            )
            for model, calibration in sorted(
                calibrated_entries,
                key=lambda item: item[1].calibrated_at,
                reverse=True,
            )[:10]
        ]

        return ValidationSummaryRecord(
            total_studies=total_studies,
            calibrated_studies=len(calibrated_entries),
            mean_absolute_percentage_error=overall_mean_pct,
            max_absolute_percentage_error=overall_max_pct,
            mean_absolute_concentration_error=overall_mean_conc,
            fully_within_two_percentage_points=fully_within_two,
            fully_within_five_percentage_points=fully_within_five,
            by_input_kind=by_input_kind,
            by_profile_category=by_profile_category,
            by_fraction=by_fraction,
            recent_calibrations=recent_calibrations,
        )

    def list_audit_events(self, study_id: str) -> list[AuditEventRecord]:
        statement = (
            select(StudyModel)
            .where(StudyModel.id == study_id)
            .options(joinedload(StudyModel.sample).joinedload(SampleModel.patient))
        )
        study = self.session.scalars(statement).unique().first()
        if study is None:
            return []

        audit_statement = (
            select(AuditEventModel)
            .where(
                or_(
                    (AuditEventModel.entity_type == "study") & (AuditEventModel.entity_id == study.id),
                    (AuditEventModel.entity_type == "sample") & (AuditEventModel.entity_id == study.sample.id),
                    (AuditEventModel.entity_type == "patient") & (AuditEventModel.entity_id == study.sample.patient.id),
                )
            )
            .order_by(AuditEventModel.event_at.desc())
        )
        return [self._to_audit_schema(event) for event in self.session.scalars(audit_statement).all()]

    def save(
        self,
        study: StudyRecord,
        actor: str,
        artifacts: list[StudyArtifactCreate] | None = None,
    ) -> StudyRecord:
        patient, patient_created, patient_updated = self._get_or_create_patient(
            study.patient_id,
            study.patient_name,
            study.created_at,
        )
        sample, sample_created, sample_updates = self._get_or_create_sample(
            patient.id,
            study.sample_code,
            study.sample_collected_at,
            study.sample_operator_name,
            study.sample_notes,
            study.created_at,
        )

        model = StudyModel(
            id=study.id,
            sample_id=sample.id,
            total_proteins=study.total_proteins,
            input_kind=study.input_kind,
            source_filename=study.source_filename,
            status=study.status,
            created_at=study.created_at,
            algorithm_version=study.algorithm_version,
            technical_alerts=study.technical_alerts,
            calibration_payload=None,
            calibrated_at=None,
            calibrated_by=None,
            calibration_notes=None,
        )
        self.session.add(model)
        self.session.flush()

        for fraction in study.fractions:
            self.session.add(
                FractionResultModel(
                    id=str(uuid4()),
                    study_id=model.id,
                    code=fraction.code,
                    label=fraction.label,
                    percentage=fraction.percentage,
                    concentration=fraction.concentration,
                )
            )

        artifact_batch = artifacts or []
        for artifact in artifact_batch:
            self.session.add(
                StudyArtifactModel(
                    id=str(uuid4()),
                    study_id=model.id,
                    artifact_type=artifact.artifact_type,
                    storage_kind=artifact.storage_kind,
                    content_type=artifact.content_type,
                    original_filename=artifact.original_filename,
                    file_path=artifact.file_path,
                    size_bytes=artifact.size_bytes,
                    payload=artifact.payload,
                    created_at=study.created_at,
                )
            )

        if patient_created:
            self._add_audit_event(
                entity_type="patient",
                entity_id=patient.id,
                action="patient.created",
                actor=actor,
                event_at=study.created_at,
                payload={
                    "patient_code": patient.patient_code,
                    "full_name": patient.full_name,
                },
            )
        elif patient_updated:
            self._add_audit_event(
                entity_type="patient",
                entity_id=patient.id,
                action="patient.updated",
                actor=actor,
                event_at=study.created_at,
                payload=patient_updated,
            )

        if sample_created:
            self._add_audit_event(
                entity_type="sample",
                entity_id=sample.id,
                action="sample.created",
                actor=actor,
                event_at=study.created_at,
                payload={
                    "sample_code": sample.sample_code,
                    "collected_at": sample.collected_at.isoformat() if sample.collected_at else None,
                    "operator_name": sample.operator_name,
                    "notes": sample.notes,
                },
            )
        elif sample_updates:
            self._add_audit_event(
                entity_type="sample",
                entity_id=sample.id,
                action="sample.updated",
                actor=actor,
                event_at=study.created_at,
                payload=sample_updates,
            )

        self._add_audit_event(
            entity_type="study",
            entity_id=model.id,
            action="study.created",
            actor=actor,
            event_at=study.created_at,
            payload={
                "sample_code": sample.sample_code,
                "input_kind": model.input_kind,
                "source_filename": model.source_filename,
                "status": model.status,
                "total_proteins": model.total_proteins,
            },
        )

        if artifact_batch:
            self._add_audit_event(
                entity_type="study",
                entity_id=model.id,
                action="study.artifacts_registered",
                actor=actor,
                event_at=study.created_at,
                payload={
                    "artifact_types": [artifact.artifact_type for artifact in artifact_batch],
                    "stored_files": [artifact.file_path for artifact in artifact_batch if artifact.file_path],
                },
            )

        self.session.commit()
        saved = self.get(model.id)
        if saved is None:
            raise RuntimeError("Study was persisted but could not be reloaded.")
        return saved

    def save_calibration(
        self,
        study_id: str,
        payload: StudyCalibrationUpsertRequest,
    ) -> StudyCalibrationRecord | None:
        statement = (
            select(StudyModel)
            .where(StudyModel.id == study_id)
            .options(selectinload(StudyModel.fraction_results))
        )
        model = self.session.scalars(statement).unique().first()
        if model is None:
            return None

        fraction_models = sorted(model.fraction_results, key=lambda item: FRACTION_ORDER.get(item.code, 999))
        if len(fraction_models) < 5:
            raise RuntimeError("Study does not contain the full fraction set required for calibration.")

        reference_by_code = {fraction.code: fraction for fraction in payload.fractions}
        comparisons: list[CalibrationComparison] = []
        for fraction_model in fraction_models:
            reference = reference_by_code[fraction_model.code]
            reference_concentration = reference.concentration
            if reference_concentration is None:
                reference_concentration = round(model.total_proteins * reference.percentage / 100.0, 2)

            comparisons.append(
                CalibrationComparison(
                    code=fraction_model.code,
                    label=fraction_model.label,
                    algorithm_percentage=round(fraction_model.percentage, 2),
                    reference_percentage=round(reference.percentage, 2),
                    delta_percentage=round(fraction_model.percentage - reference.percentage, 2),
                    algorithm_concentration=round(fraction_model.concentration, 2),
                    reference_concentration=round(reference_concentration, 2),
                    delta_concentration=round(fraction_model.concentration - reference_concentration, 2),
                )
            )

        summary = CalibrationSummary(
            mean_absolute_percentage_error=round(
                sum(abs(item.delta_percentage) for item in comparisons) / len(comparisons),
                2,
            ),
            max_absolute_percentage_error=round(max(abs(item.delta_percentage) for item in comparisons), 2),
            mean_absolute_concentration_error=round(
                sum(abs(item.delta_concentration) for item in comparisons) / len(comparisons),
                2,
            ),
            within_two_percentage_points=sum(1 for item in comparisons if abs(item.delta_percentage) <= 2.0),
            within_five_percentage_points=sum(1 for item in comparisons if abs(item.delta_percentage) <= 5.0),
            reference_total_percentage=round(sum(item.reference_percentage for item in comparisons), 2),
        )

        calibrated_at = datetime.now(UTC)
        calibration_record = StudyCalibrationRecord(
            calibrated_at=calibrated_at,
            calibrated_by=payload.actor,
            notes=payload.notes,
            case_label=payload.case_label,
            reference_method=payload.reference_method,
            profile_category=payload.profile_category,
            fractions=[
                FractionReference(
                    code=item.code,
                    percentage=round(item.percentage, 2),
                    concentration=round(item.concentration, 2) if item.concentration is not None else None,
                )
                for item in sorted(payload.fractions, key=lambda item: FRACTION_ORDER.get(item.code, 999))
            ],
            comparisons=comparisons,
            summary=summary,
        )

        was_previously_calibrated = model.calibration_payload is not None
        model.calibrated_at = calibrated_at
        model.calibrated_by = payload.actor
        model.calibration_notes = payload.notes
        model.calibration_payload = {
            "case_label": payload.case_label,
            "reference_method": payload.reference_method,
            "profile_category": payload.profile_category,
            "fractions": [item.model_dump(mode="json") for item in calibration_record.fractions],
            "comparisons": [item.model_dump(mode="json") for item in calibration_record.comparisons],
            "summary": calibration_record.summary.model_dump(mode="json"),
        }
        self.session.flush()

        self._add_audit_event(
            entity_type="study",
            entity_id=model.id,
            action="study.calibration_updated" if was_previously_calibrated else "study.calibration_created",
            actor=payload.actor,
            event_at=calibrated_at,
            payload={
                "reference_total_percentage": summary.reference_total_percentage,
                "mean_absolute_percentage_error": summary.mean_absolute_percentage_error,
                "max_absolute_percentage_error": summary.max_absolute_percentage_error,
                "within_two_percentage_points": summary.within_two_percentage_points,
                "within_five_percentage_points": summary.within_five_percentage_points,
                "notes": payload.notes,
                "case_label": payload.case_label,
                "reference_method": payload.reference_method,
                "profile_category": payload.profile_category,
            },
        )

        self.session.commit()
        reloaded_calibration = self.get_calibration(study_id)
        if reloaded_calibration is None:
            raise RuntimeError("Calibration was persisted but could not be reloaded.")
        return reloaded_calibration

    def _get_or_create_patient(
        self,
        patient_code: str,
        full_name: str,
        created_at: datetime,
    ) -> tuple[PatientModel, bool, dict[str, object] | None]:
        statement = select(PatientModel).where(PatientModel.patient_code == patient_code)
        patient = self.session.scalars(statement).first()
        if patient is not None:
            updates: dict[str, object] | None = None
            if patient.full_name != full_name:
                updates = {
                    "full_name_previous": patient.full_name,
                    "full_name_new": full_name,
                }
                patient.full_name = full_name
                self.session.flush()
            return patient, False, updates

        patient = PatientModel(
            id=str(uuid4()),
            patient_code=patient_code,
            full_name=full_name,
            created_at=created_at,
        )
        self.session.add(patient)
        self.session.flush()
        return patient, True, None

    def _get_or_create_sample(
        self,
        patient_id: str,
        sample_code: str,
        collected_at: datetime | None,
        operator_name: str | None,
        notes: str | None,
        created_at: datetime,
    ) -> tuple[SampleModel, bool, dict[str, object] | None]:
        statement = select(SampleModel).where(SampleModel.sample_code == sample_code)
        sample = self.session.scalars(statement).first()
        if sample is not None:
            if sample.patient_id != patient_id:
                raise RuntimeError("Sample code already linked to a different patient.")

            updates: dict[str, object] = {}
            if collected_at is not None and sample.collected_at != collected_at:
                updates["collected_at_previous"] = sample.collected_at.isoformat() if sample.collected_at else None
                updates["collected_at_new"] = collected_at.isoformat()
                sample.collected_at = collected_at
            if operator_name is not None and sample.operator_name != operator_name:
                updates["operator_name_previous"] = sample.operator_name
                updates["operator_name_new"] = operator_name
                sample.operator_name = operator_name
            if notes is not None and sample.notes != notes:
                updates["notes_previous"] = sample.notes
                updates["notes_new"] = notes
                sample.notes = notes
            if updates:
                self.session.flush()
                return sample, False, updates
            return sample, False, None

        sample = SampleModel(
            id=str(uuid4()),
            patient_id=patient_id,
            sample_code=sample_code,
            collected_at=collected_at,
            operator_name=operator_name,
            notes=notes,
            created_at=created_at,
        )
        self.session.add(sample)
        self.session.flush()
        return sample, True, None

    def _add_audit_event(
        self,
        entity_type: str,
        entity_id: str,
        action: str,
        actor: str,
        event_at: datetime,
        payload: dict[str, object],
    ) -> None:
        self.session.add(
            AuditEventModel(
                id=str(uuid4()),
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                actor=actor,
                event_at=event_at,
                payload=payload,
            )
        )

    def _get_model(self, study_id: str) -> StudyModel | None:
        statement = (
            select(StudyModel)
            .where(StudyModel.id == study_id)
            .options(
                joinedload(StudyModel.sample).joinedload(SampleModel.patient),
                selectinload(StudyModel.fraction_results),
                selectinload(StudyModel.artifacts),
            )
        )
        return self.session.scalars(statement).unique().first()

    def _to_schema(self, model: StudyModel) -> StudyRecord:
        fractions = sorted(model.fraction_results, key=lambda item: FRACTION_ORDER.get(item.code, 999))
        densitogram_payload = self._extract_densitogram_payload(model)
        fraction_schemas = [
            FractionResult(
                code=item.code,
                label=item.label,
                percentage=item.percentage,
                concentration=item.concentration,
            )
            for item in fractions
        ]
        densitogram = [DensitogramPoint.model_validate(item) for item in densitogram_payload]
        return StudyRecord(
            id=model.id,
            patient_name=model.sample.patient.full_name,
            patient_id=model.sample.patient.patient_code,
            sample_code=model.sample.sample_code,
            sample_collected_at=model.sample.collected_at.astimezone(UTC) if model.sample.collected_at else None,
            sample_operator_name=model.sample.operator_name,
            sample_notes=model.sample.notes,
            total_proteins=model.total_proteins,
            input_kind=model.input_kind,
            source_filename=model.source_filename,
            status=model.status,
            created_at=model.created_at.astimezone(UTC),
            algorithm_version=model.algorithm_version,
            fractions=fraction_schemas,
            fraction_segments=build_fraction_segments_from_densitogram(densitogram, fraction_schemas),
            technical_alerts=list(model.technical_alerts),
            densitogram=densitogram,
            calibration=self._build_calibration_schema(model),
        )

    def _build_calibration_schema(self, model: StudyModel) -> StudyCalibrationRecord | None:
        if model.calibration_payload is None or model.calibrated_at is None or model.calibrated_by is None:
            return None

        payload = dict(model.calibration_payload)
        return StudyCalibrationRecord.model_validate(
            {
                "calibrated_at": model.calibrated_at.astimezone(UTC),
                "calibrated_by": model.calibrated_by,
                "notes": model.calibration_notes,
                "case_label": payload.get("case_label"),
                "reference_method": payload.get("reference_method"),
                "profile_category": payload.get("profile_category"),
                "fractions": payload.get("fractions") or [],
                "comparisons": payload.get("comparisons") or [],
                "summary": payload.get("summary") or {},
            }
        )

    def _extract_densitogram_payload(self, model: StudyModel) -> list[dict[str, object]]:
        for artifact in model.artifacts:
            if artifact.artifact_type != "densitogram":
                continue
            if isinstance(artifact.payload, list):
                return [item for item in artifact.payload if isinstance(item, dict)]
        return []

    def _to_audit_schema(self, event: AuditEventModel) -> AuditEventRecord:
        return AuditEventRecord(
            id=event.id,
            entity_type=event.entity_type,
            entity_id=event.entity_id,
            action=event.action,
            actor=event.actor,
            event_at=event.event_at.astimezone(UTC),
            payload=dict(event.payload or {}),
        )


def get_study_repository(session: Session = Depends(get_db_session)) -> StudyRepository:
    return StudyRepository(session)
