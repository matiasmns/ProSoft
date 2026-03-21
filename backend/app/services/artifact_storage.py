from pathlib import Path
from uuid import uuid4

from fastapi import Depends

from app.core.config import Settings
from app.core.config import get_settings
from app.schemas.studies import StudyArtifactCreate
from app.schemas.studies import StudyRecord


class ArtifactStorageService:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir.resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def save_source_file(
        self,
        study_id: str,
        original_filename: str,
        content_type: str | None,
        file_bytes: bytes,
    ) -> StudyArtifactCreate:
        safe_filename = Path(original_filename).name or "uploaded-file.bin"
        destination_dir = self.root_dir / "studies" / study_id / "source"
        destination_dir.mkdir(parents=True, exist_ok=True)

        stored_filename = f"{uuid4().hex}_{safe_filename}"
        destination = destination_dir / stored_filename
        destination.write_bytes(file_bytes)

        return StudyArtifactCreate(
            artifact_type="source_file",
            storage_kind="file",
            content_type=content_type,
            original_filename=safe_filename,
            file_path=destination.relative_to(self.root_dir).as_posix(),
            size_bytes=len(file_bytes),
            payload={
                "uploaded": True,
            },
        )

    def build_densitogram_artifact(self, study: StudyRecord) -> StudyArtifactCreate:
        return StudyArtifactCreate(
            artifact_type="densitogram",
            storage_kind="json",
            content_type="application/json",
            original_filename=f"{study.id}-densitogram.json",
            payload=[point.model_dump(mode="json") for point in study.densitogram],
        )

    def delete_file(self, file_path: str | None) -> None:
        if not file_path:
            return

        candidate = (self.root_dir / file_path).resolve()
        try:
            candidate.relative_to(self.root_dir)
        except ValueError:
            return

        if candidate.exists():
            candidate.unlink()


def get_artifact_storage_service(
    settings: Settings = Depends(get_settings),
) -> ArtifactStorageService:
    return ArtifactStorageService(Path(settings.storage_dir))