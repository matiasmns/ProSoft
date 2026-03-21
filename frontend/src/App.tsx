import { useEffect, useState } from "react";

import { StudyCard } from "./components/StudyCard";
import { StudyForm } from "./components/StudyForm";
import { createStudy, fetchHealth, fetchStudies } from "./lib/api";
import type { StudyCreateInput, StudyRecord } from "./types";

function App() {
  const [health, setHealth] = useState<string>("checking");
  const [studies, setStudies] = useState<StudyRecord[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadInitialState() {
      try {
        const [healthResponse, studyResponse] = await Promise.all([fetchHealth(), fetchStudies()]);
        setHealth(healthResponse.status);
        setStudies(studyResponse);
      } catch (loadError) {
        setHealth("error");
        setError(loadError instanceof Error ? loadError.message : "Error inesperado.");
      }
    }

    void loadInitialState();
  }, []);

  async function handleCreateStudy(payload: StudyCreateInput) {
    setError(null);
    setIsSubmitting(true);

    try {
      const study = await createStudy(payload);
      setStudies((current) => [study, ...current]);
    } catch (submitError) {
      const message = submitError instanceof Error ? submitError.message : "Error inesperado.";
      setError(message);
      throw submitError instanceof Error ? submitError : new Error(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-5 py-8 md:px-8 lg:px-10">
      <section className="overflow-hidden rounded-[36px] bg-card shadow-glow">
        <div className="grid gap-8 p-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div>
            <p className="text-sm uppercase tracking-[0.32em] text-title-h1">ProSoft</p>
            <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight text-title-h1 md:text-6xl">
              Flujo operativo con lectura real de imagen y curva, auditoria y persistencia en PostgreSQL.
            </h1>
            <p className="mt-5 max-w-2xl text-base text-input-text md:text-lg">
              Este corte ya extrae un perfil densitometrico real desde el archivo cargado, lo suaviza, delimita fracciones
              y conserva el resultado junto con sus artefactos para seguir iterando el pipeline clinico.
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
            <div className="rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-sm text-input-text">
              El backend ya interpreta imagenes y curvas reales, genera un densitograma procesado y mantiene trazabilidad
              completa de archivo fuente, auditoria y resultados cuantificados.
            </div>
          </div>
        </div>
      </section>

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
            <h2 className="mt-2 text-2xl font-semibold text-title-h2">Resultados generados</h2>
          </div>
        </div>

        {studies.length === 0 ? (
          <div className="rounded-[28px] border border-dashed border-input-border bg-card px-6 py-10 text-center text-input-text">
            Todavia no hay estudios. Crea el primero desde el formulario superior.
          </div>
        ) : (
          studies.map((study) => <StudyCard key={study.id} study={study} />)
        )}
      </section>
    </main>
  );
}

export default App;