from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import ForeignKey
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.db.base import Base


class StudyModel(Base):
    __tablename__ = "studies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    sample_id: Mapped[str] = mapped_column(ForeignKey("samples.id", ondelete="CASCADE"), nullable=False, index=True)
    total_proteins: Mapped[float] = mapped_column(Float, nullable=False)
    input_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    technical_alerts: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    calibration_payload: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    calibrated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    calibrated_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    calibration_notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    sample = relationship("SampleModel", back_populates="studies")
    fraction_results = relationship(
        "FractionResultModel",
        back_populates="study",
        cascade="all, delete-orphan",
    )
    artifacts = relationship(
        "StudyArtifactModel",
        back_populates="study",
        cascade="all, delete-orphan",
    )