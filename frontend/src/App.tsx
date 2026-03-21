import { useEffect, useState } from "react";

import { StudyCard } from "./components/StudyCard";
import { StudyForm } from "./components/StudyForm";
import { ValidationSummaryPanel } from "./components/ValidationSummaryPanel";
import { createStudy, fetchHealth, fetchStudies, fetchValidationSummary } from "./lib/api";
import type {
  StudyCalibrationRecord,
  StudyCreateInput,
  StudyRecord,
  ValidationSummaryRecord,
} from "./types";

function App() {
  const [health, setHealth] = useState<string>("checking");
  const [studies, setStudies] = useState<StudyRecord[]>([]);
  const [validationSummary, setValidationSummary] = useState<ValidationSummaryRecord | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadInitialState() {
      try {
        const [healthResponse, studyResponse, validationResponse] = await Promise.all([
          fetchHealth(),
          fetchStudies(),
          fetchValidationSummary(),
        ]);
        setHealth(healthResponse.status);
        setStudies(studyResponse);
        setValidationSummary(validationResponse);
      } catch (loadError) {
        setHealth("error");
        setError(loadError instanceof Error ? loadError.message : "Error inesperado.");
      }
    }

    void loadInitialState();
  }, []);

  async function refreshValidationSummary() {
    try {
      const summary = await fetchValidationSummary();
      setValidationSummary(summary);
    } catch {
      return;
    }
  }

  async function handleCreateStudy(payload: StudyCreateInput) {
    setError(null);
    setIsSubmitting(true);

    try {
      const study = await createStudy(payload);
      setStudies((current) => [study, ...current]);
      await refreshValidationSummary();
    } catch (submitError) {
      const message = submitError instanceof Error ? submitError.message : "Error inesperado.";
      setError(message);
      throw submitError instanceof Error ? submitError : new Error(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleCalibrationSaved(studyId: string, calibration: StudyCalibrationRecord) {
    setStudies((current) =>
      current.map((study) => (study.id === studyId ? { ...study, calibration } : study)),
    );
    await refreshValidationSummary();
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-5 py-8 md:px-8 lg:px-10">
      <section className="overflow-hidden rounded-[36px] bg-card shadow-glow">
        <div className="grid gap-8 p-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div>
            <p className="text-sm uppercase tracking-[0.32em] text-title-h1">ProSoft</p>
            <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight text-title-h1 md:text-6xl">
              Flujo operativo con lectura real, calibracion por referencia y trazabilidad completa.
            </h1>
            <p className="mt-5 max-w-2xl text-base text-input-text md:text-lg">
              Este corte ya extrae perfiles reales desde imagen o curva, conserva artefactos, guarda referencia experta,
              calcula desvio por fraccion y resume el desempeno agregado del algoritmo a medida que se cargan casos reales.
            </p>
          </div>
          <div className="grid gap-4 rounded-[28px] bg-input-bg p-6 shadow-glow">
            <div className="flex items-center justify-between rounded-2xl border border-input-border bg-input-bg px-4 py-3">
              <span className="text-sm text-input-text">Backend</span>
              <span className="font-semibold text-title-h1">{health}</span>
            </div>
            <div className="flex items-center justify-between rounded-2xl border border-input-border bg-input-bg px-4 py-3">
              <span className="text-sm text-input-text">Estudios cargados</span>
              <span className="font-semibold text-title-h2">{studies.length}</span>
            </div>
            <div className="flex items-center justify-between rounded-2xl border border-input-border bg-input-bg px-4 py-3">
              <span className="text-sm text-input-text">Con calibracion</span>
              <span className="font-semibold text-title-h2">{validationSummary?.calibrated_studies ?? studies.filter((study) => study.calibration !== null).length}</span>
            </div>
            <div className="rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-sm text-input-text">
              La app ya permite comparar resultado del algoritmo contra referencia experta por estudio y consolidar metricas de validacion en lote.
            </div>
          </div>
        </div>
      </section>

      <ValidationSummaryPanel summary={validationSummary} />

      <section className="rounded-[32px] bg-card p-6 shadow-glow md:p-8">
        <div className="mb-6 flex items-center justify-between gap-4">
          <div>
            <p className="text-sm uppercase tracking-[0.28em] text-title-h1">Nuevo estudio</p>
            <h2 className="mt-2 text-2xl font-semibold text-title-h2">Carga y analisis inicial</h2>
          </div>
        </div>
        <StudyForm onSubmit={handleCreateStudy} isSubmitting={isSubmitting} />
        {error ? (
          <div className="mt-4 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        ) : null}
      </section>

      <section className="grid gap-6">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-sm uppercase tracking-[0.28em] text-title-h1">Estudios</p>
            <h2 className="mt-2 text-2xl font-semibold text-title-h2">Resultados y calibracion</h2>
          </div>
        </div>

        {studies.length === 0 ? (
          <div className="rounded-[28px] border border-dashed border-input-border bg-card px-6 py-10 text-center text-input-text">
            Todavia no hay estudios. Crea el primero desde el formulario superior.
          </div>
        ) : (
          studies.map((study) => (
            <StudyCard key={study.id} study={study} onCalibrationSaved={handleCalibrationSaved} />
          ))
        )}
      </section>
    </main>
  );
}

export default App;