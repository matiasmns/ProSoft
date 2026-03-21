import { DensitogramChart } from "./DensitogramChart";
import { StudyCalibrationPanel } from "./StudyCalibrationPanel";
import type { StudyCalibrationRecord, StudyRecord } from "../types";

type Props = {
  study: StudyRecord;
  onCalibrationSaved: (studyId: string, calibration: StudyCalibrationRecord) => void | Promise<void>;
};

export function StudyCard({ study, onCalibrationSaved }: Props) {
  return (
    <article className="overflow-hidden rounded-[28px] bg-card shadow-glow">
      <div className="grid gap-8 p-6 xl:grid-cols-[1.2fr_0.8fr]">
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="rounded-full border border-title-h1/30 bg-title-h1/10 px-3 py-1 text-xs uppercase tracking-[0.24em] text-title-h1">
              {study.status.replace("_", " ")}
            </span>
            <span className="text-sm text-input-text">{study.created_at}</span>
            <span className="rounded-full border border-input-border bg-input-bg px-3 py-1 text-xs uppercase tracking-[0.22em] text-input-text">
              {study.algorithm_version}
            </span>
          </div>
          <div>
            <h3 className="text-2xl font-semibold text-title-h2">{study.patient_name}</h3>
            <p className="mt-2 text-sm text-input-text">
              Paciente {study.patient_id} | Muestra {study.sample_code} | Proteinas totales {study.total_proteins} g/dL
            </p>
            <p className="mt-2 text-sm text-input-text">
              Archivo {study.source_filename} | Operador {study.sample_operator_name ?? "n/d"} | Toma {study.sample_collected_at ?? "n/d"}
            </p>
            {study.sample_notes ? <p className="mt-2 text-sm text-input-text">Notas: {study.sample_notes}</p> : null}
          </div>
          <div className="h-[320px] rounded-[24px] border border-input-border bg-input-bg p-3">
            <DensitogramChart data={study.densitogram} segments={study.fraction_segments} />
          </div>
          <StudyCalibrationPanel study={study} onCalibrationSaved={onCalibrationSaved} />
        </div>

        <div className="space-y-6">
          <div>
            <h4 className="text-sm font-semibold uppercase tracking-[0.24em] text-title-h1">Fracciones</h4>
            <div className="mt-4 grid gap-3">
              {study.fractions.map((fraction) => (
                <div key={fraction.code} className="flex items-center justify-between rounded-2xl border border-input-border bg-input-bg px-4 py-3">
                  <div>
                    <p className="font-medium text-title-h2">{fraction.label}</p>
                    <p className="text-sm text-input-text">{fraction.code}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-semibold text-title-h2">{fraction.percentage}%</p>
                    <p className="text-sm text-input-text">{fraction.concentration} g/dL</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div>
            <h4 className="text-sm font-semibold uppercase tracking-[0.24em] text-title-h1">Alertas tecnicas</h4>
            <div className="mt-4 grid gap-3">
              {study.technical_alerts.length === 0 ? (
                <div className="rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-sm text-input-text">Sin alertas tecnicas.</div>
              ) : (
                study.technical_alerts.map((alert) => (
                  <div key={alert} className="rounded-2xl border border-yellow-300 bg-yellow-50 px-4 py-3 text-sm text-title-h2">{alert}</div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}
