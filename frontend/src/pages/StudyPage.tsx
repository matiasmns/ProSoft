import { useState } from "react";

import { StudyCalibrationPanel } from "../components/StudyCalibrationPanel";
import { StudyCard } from "../components/StudyCard";
import { StudyForm } from "../components/StudyForm";
import { ValidationSummaryPanel } from "../components/ValidationSummaryPanel";
import { createStudy } from "../lib/api";
import type { StudyCalibrationRecord, StudyCreateInput, StudyRecord, ValidationSummaryRecord } from "../types";

type Props = {
  study: StudyRecord;
  validationSummary: ValidationSummaryRecord | null;
  onCalibrationSaved: (studyId: string, calibration: StudyCalibrationRecord) => void | Promise<void>;
  onStudyCreated: (study: StudyRecord) => void;
  onBack: () => void;
};

export function StudyPage({ study, validationSummary, onCalibrationSaved, onStudyCreated, onBack }: Props) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleCreateStudy(payload: StudyCreateInput) {
    setError(null);
    setIsSubmitting(true);
    try {
      const newStudy = await createStudy(payload);
      onStudyCreated(newStudy);
    } catch (submitError) {
      const message = submitError instanceof Error ? submitError.message : "Error inesperado.";
      setError(message);
      throw submitError instanceof Error ? submitError : new Error(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="mx-auto w-full max-w-7xl px-5 py-8 md:px-8 lg:px-10">
      {/* Back nav + study header */}
      <div className="mb-6 flex flex-wrap items-center gap-4">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 rounded-full border border-input-border bg-card px-4 py-2 text-sm font-medium text-input-text transition hover:border-title-h1/40 hover:text-title-h1"
        >
          <svg viewBox="0 0 20 20" fill="none" className="h-4 w-4" aria-hidden="true">
            <path
              d="M12.5 15 7.5 10l5-5"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          Volver a estudios
        </button>
        <div>
          <p className="text-xs uppercase tracking-[0.24em] text-input-text">{study.sample_code}</p>
          <p className="font-semibold text-title-h2">{study.patient_name}</p>
        </div>
        {study.calibration ? (
          <span className="rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs uppercase tracking-[0.22em] text-emerald-700">
            Calibrado
          </span>
        ) : null}
      </div>

      {/* Row 1: StudyCard + CalibrationPanel */}
      <div className="grid gap-6 xl:grid-cols-[1fr_460px]">
        <StudyCard study={study} />
        <StudyCalibrationPanel study={study} onCalibrationSaved={onCalibrationSaved} />
      </div>

      {/* Row 2: ValidationSummaryPanel + StudyForm */}
      <div className="mt-6 grid gap-6 xl:grid-cols-2">
        <ValidationSummaryPanel summary={validationSummary} />

        <section className="rounded-[32px] bg-card p-6 shadow-glow md:p-8">
          <div className="mb-6">
            <p className="text-sm uppercase tracking-[0.28em] text-title-h1">Nuevo estudio</p>
            <h2 className="mt-2 text-2xl font-semibold text-title-h2">Carga y analisis inicial</h2>
          </div>
          <StudyForm onSubmit={handleCreateStudy} isSubmitting={isSubmitting} />
          {error ? (
            <div className="mt-4 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          ) : null}
        </section>
      </div>
    </main>
  );
}
