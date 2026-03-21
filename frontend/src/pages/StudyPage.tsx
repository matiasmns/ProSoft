import type { ReactNode } from "react";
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
    <main className="mx-auto w-full max-w-7xl px-5 py-8 md:px-8 lg:px-10 bg-white">
      {/* Back nav */}
      <div className="mb-4">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 rounded-full border border-input-border bg-card px-4 py-2 text-sm font-medium text-input-text transition hover:border-title-h1/40 hover:text-title-h1"
        >
          <svg viewBox="0 0 24 24" fill="none" className="h-4 w-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M19 12H5M12 19l-7-7 7-7" />
          </svg>
          Volver a estudios
        </button>
      </div>

      {/* Study header card */}
      <div className="mb-6 overflow-hidden rounded-[28px] border border-input-border bg-card px-6 py-5 shadow-glow">
        <div className="flex flex-wrap items-start justify-between gap-4">
          {/* Identity */}
          <div className="grid gap-1">
            <p className="text-xs uppercase tracking-[0.28em] text-input-text">Estudio</p>
            <h2 className="text-2xl font-semibold text-title-h1">{study.patient_name}</h2>
          </div>
          {/* Badges */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-title-h1/30 bg-title-h1/10 px-3 py-1 text-xs font-medium uppercase tracking-[0.22em] text-title-h1">
              {study.status.replace("_", " ")}
            </span>
            {study.calibration ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-medium uppercase tracking-[0.22em] text-emerald-700">
                <svg viewBox="0 0 24 24" fill="none" className="h-3.5 w-3.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z" />
                </svg>
                Calibrado
              </span>
            ) : (
              <span className="rounded-full border border-input-border bg-input-bg px-3 py-1 text-xs font-medium uppercase tracking-[0.22em] text-input-text">
                Sin calibrar
              </span>
            )}
          </div>
        </div>

        {/* Metadata row */}
        <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2">
          <MetaItem icon={<IconUser />} label="Paciente" value={study.patient_id} />
          <MetaItem icon={<IconFlask />} label="Muestra" value={study.sample_code} />
          <MetaItem icon={<IconDroplets />} label="Proteinas" value={`${study.total_proteins} g/dL`} />
          <MetaItem icon={<IconCalendar />} label="Toma" value={study.sample_collected_at ?? "n/d"} />
          <MetaItem icon={<IconCpu />} label="Algoritmo" value={study.algorithm_version} />
        </div>
      </div>

      {/* Row 1: StudyCard + CalibrationPanel */}
      <div className="grid gap-6 ">
        <StudyCard study={study} />
        
      </div>

            <div className="grid gap-6 mt-3">
      <StudyCalibrationPanel study={study} onCalibrationSaved={onCalibrationSaved} />
        
      </div>

      

      {/* Row 2: ValidationSummaryPanel + StudyForm */}
      <div className="mt-6 grid gap-6 xl:grid-cols-1">
        <ValidationSummaryPanel summary={validationSummary} study={study} />

        <section className="rounded-[32px] bg-card p-6 shadow-glow md:p-8 hidden">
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

function MetaItem({ icon, label, value }: { icon: ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center gap-1.5 text-sm">
      <span className="text-input-text">{icon}</span>
      <span className="text-input-text">{label}:</span>
      <span className="font-medium text-title-h2">{value}</span>
    </div>
  );
}

const SVG_PROPS = {
  viewBox: "0 0 24 24",
  fill: "none" as const,
  className: "h-3.5 w-3.5",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
};

function IconUser() {
  return (
    <svg {...SVG_PROPS}>
      <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  );
}

function IconFlask() {
  return (
    <svg {...SVG_PROPS}>
      <path d="M9 3h6M9 3v8l-4 9h14l-4-9V3" />
    </svg>
  );
}

function IconDroplets() {
  return (
    <svg {...SVG_PROPS}>
      <path d="M12 2C6 9 4 13 4 16a8 8 0 0016 0c0-3-2-7-8-14z" />
    </svg>
  );
}

function IconCalendar() {
  return (
    <svg {...SVG_PROPS}>
      <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
      <line x1="16" y1="2" x2="16" y2="6" />
      <line x1="8" y1="2" x2="8" y2="6" />
      <line x1="3" y1="10" x2="21" y2="10" />
    </svg>
  );
}

function IconCpu() {
  return (
    <svg {...SVG_PROPS}>
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <rect x="9" y="9" width="6" height="6" />
      <path d="M9 1v3M15 1v3M9 20v3M15 20v3M1 9h3M1 15h3M20 9h3M20 15h3" />
    </svg>
  );
}
