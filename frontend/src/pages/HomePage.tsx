import { useState } from "react";

import { StudyForm } from "../components/StudyForm";
import { ValidationSummaryPanel } from "../components/ValidationSummaryPanel";
import { createStudy } from "../lib/api";
import type { StudyCreateInput, StudyRecord, ValidationSummaryRecord } from "../types";

type Props = {
  health: string;
  studies: StudyRecord[];
  validationSummary: ValidationSummaryRecord | null;
  onStudyCreated: (study: StudyRecord) => void;
  onSelectStudy: (studyId: string) => void;
};

export function HomePage({ health, studies, validationSummary, onStudyCreated, onSelectStudy }: Props) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleCreateStudy(payload: StudyCreateInput) {
    setError(null);
    setIsSubmitting(true);
    try {
      const study = await createStudy(payload);
      onStudyCreated(study);
    } catch (submitError) {
      const message = submitError instanceof Error ? submitError.message : "Error inesperado.";
      setError(message);
      throw submitError instanceof Error ? submitError : new Error(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  const calibratedCount =
    validationSummary?.calibrated_studies ?? studies.filter((s) => s.calibration !== null).length;

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-5 py-8 md:px-8 lg:px-10">
      {/* Hero */}
      <section className="overflow-hidden rounded-[36px] bg-card shadow-glow">
        <div className="grid gap-8 p-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div>
            <p className="text-sm uppercase tracking-[0.32em] text-title-h1">ProSoft</p>
            <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight text-title-h1 md:text-6xl">
              Flujo operativo con lectura real, calibracion por referencia y trazabilidad completa.
            </h1>
            <p className="mt-5 max-w-2xl text-base text-input-text md:text-lg">
              Extrae perfiles reales desde imagen o curva, conserva artefactos, guarda referencia experta y calcula
              desvio por fraccion.
            </p>
          </div>
          <div className="grid content-start gap-4 rounded-[28px] bg-input-bg p-6 shadow-glow">
            <StatRow label="Backend" value={health} />
            <StatRow label="Estudios cargados" value={String(studies.length)} />
            <StatRow label="Con calibracion" value={String(calibratedCount)} />
            <div className="rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-sm text-input-text">
              Compara resultado del algoritmo contra referencia experta y consolida metricas de validacion en lote.
            </div>
          </div>
        </div>
      </section>

      <ValidationSummaryPanel summary={validationSummary} />

      {/* New study form */}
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

      {/* Studies list */}
      <section className="grid gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.28em] text-title-h1">Estudios</p>
          <h2 className="mt-2 text-2xl font-semibold text-title-h2">Resultados y calibracion</h2>
        </div>
        {studies.length === 0 ? (
          <div className="rounded-[28px] border border-dashed border-input-border bg-card px-6 py-10 text-center text-input-text">
            Todavia no hay estudios. Crea el primero desde el formulario superior.
          </div>
        ) : (
          <div className="grid gap-3">
            {studies.map((study) => (
              <button
                key={study.id}
                onClick={() => onSelectStudy(study.id)}
                className="w-full overflow-hidden rounded-[24px] border border-input-border bg-card text-left shadow-glow transition hover:border-title-h1/40 hover:shadow-lg focus:outline-none"
              >
                <StudyListItem study={study} />
              </button>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}

function StudyListItem({ study }: { study: StudyRecord }) {
  return (
    <div className="grid gap-4 p-5 sm:grid-cols-[1fr_auto] sm:items-center">
      <div className="grid gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-title-h1/30 bg-title-h1/10 px-3 py-1 text-xs uppercase tracking-[0.22em] text-title-h1">
            {study.status.replace("_", " ")}
          </span>
          {study.calibration ? (
            <span className="rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs uppercase tracking-[0.22em] text-emerald-700">
              Calibrado
            </span>
          ) : null}
          <span className="text-xs text-input-text">{study.created_at}</span>
        </div>
        <p className="font-semibold text-title-h2">{study.patient_name}</p>
        <p className="text-sm text-input-text">
          Paciente {study.patient_id} · Muestra {study.sample_code} · {study.total_proteins} g/dL
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        {study.fractions.map((fraction) => (
          <div key={fraction.code} className="rounded-2xl border border-input-border bg-input-bg px-3 py-2 text-center">
            <p className="text-xs text-input-text">{fraction.code}</p>
            <p className="text-sm font-semibold text-title-h2">{fraction.percentage}%</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function StatRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between rounded-2xl border border-input-border bg-input-bg px-4 py-3">
      <span className="text-sm text-input-text">{label}</span>
      <span className="font-semibold text-title-h1">{value}</span>
    </div>
  );
}
