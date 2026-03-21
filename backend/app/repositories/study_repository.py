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
from app.schemas.studies import DensitogramPoint
from app.schemas.studies import FractionResult
from app.schemas.studies import StudyArtifactCreate
from app.schemas.studies import StudyRecord


FRACTION_ORDER = {"ALB": 0, "A1": 1, "A2": 2, "BET": 3, "GAM": 4}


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
        statement = (
            select(StudyModel)
            .where(StudyModel.id == study_id)
            .options(
                joinedload(StudyModel.sample).joinedload(SampleModel.patient),
                selectinload(StudyModel.fraction_results),
                selectinload(StudyModel.artifacts),
            )
        )
        model = self.session.scalars(statement).unique().first()
        if model is None:
            return None
        return self._to_schema(model)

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

    def _to_schema(self, model: StudyModel) -> StudyRecord:
        fractions = sorted(model.fraction_results, key=lambda item: FRACTION_ORDER.get(item.code, 999))
        densitogram_payload = self._extract_densitogram_payload(model)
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
            fractions=[
                FractionResult(
                    code=item.code,
                    label=item.label,
                    percentage=item.percentage,
                    concentration=item.concentration,
                )
                for item in fractions
            ],
            technical_alerts=list(model.technical_alerts),
            densitogram=[DensitogramPoint.model_validate(item) for item in densitogram_payload],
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