import { getStudyPdfUrl, getValidationSummaryCsvUrl, getValidationSummaryPdfUrl } from "../lib/api";
import type { StudyRecord, ValidationSummaryRecord } from "../types";

type Props = {
  summary: ValidationSummaryRecord | null;
  study?: StudyRecord | null;
};

export function ValidationSummaryPanel({ summary, study = null }: Props) {
  const csvUrl = getValidationSummaryCsvUrl();
  const pdfUrl = study ? getStudyPdfUrl(study.id) : getValidationSummaryPdfUrl();
  const allFractionErrorsZero =
    summary !== null &&
    summary.by_fraction.length > 0 &&
    summary.by_fraction.every(
      (item) =>
        item.mean_absolute_percentage_error === 0 &&
        item.max_absolute_percentage_error === 0 &&
        item.mean_absolute_concentration_error === 0,
    );

  if (!summary) {
    return (
      <section className="rounded-[32px] bg-card p-6 shadow-glow md:p-8">
        <div className="rounded-2xl border border-dashed border-input-border bg-input-bg px-4 py-6 text-sm text-input-text">
          No se pudo cargar el resumen de validacion.
        </div>
      </section>
    );
  }

  return (
    <section className="rounded-[32px] bg-card p-6 shadow-glow md:p-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.28em] text-title-h1">Validacion</p>
          <h2 className="mt-2 text-2xl font-semibold text-title-h2">Resumen agregado de calibracion</h2>
        </div>
        <div className="flex flex-wrap gap-3">
          <a
            href={csvUrl}
            className="inline-flex items-center justify-center rounded-full border border-input-border bg-input-bg px-4 py-2 text-sm font-medium text-title-h2 transition hover:border-title-h1"
          >
            {study ? "CSV resumen global" : "Exportar CSV"}
          </a>
          <a
            href={pdfUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center justify-center rounded-full px-4 py-2 text-sm font-medium text-btn-text shadow-glow transition hover:brightness-110"
            style={{ background: "linear-gradient(90deg, #2F7FD7 0%, #47B4F6 100%)" }}
          >
            {study ? "PDF del estudio" : "Exportar PDF"}
          </a>
        </div>
      </div>

      {study ? (
        <div className="mt-4 rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-sm text-input-text">
          En esta vista, el PDF exporta el estudio actual. El CSV sigue mostrando el resumen agregado de validacion.
        </div>
      ) : null}

      <div className="mt-6 grid gap-4 md:grid-cols-4">
        <MetricCard label="Estudios totales" value={String(summary.total_studies)} />
        <MetricCard label="Calibrados" value={String(summary.calibrated_studies)} />
        <MetricCard label="MAPE promedio" value={`${summary.mean_absolute_percentage_error}%`} />
        <MetricCard
          label="Lotes dentro +/-2 pts"
          value={`${summary.fully_within_two_percentage_points}/${summary.calibrated_studies}`}
        />
      </div>

      {summary.calibrated_studies === 0 ? (
        <div className="mt-6 rounded-2xl border border-dashed border-input-border bg-input-bg px-4 py-6 text-sm text-input-text">
          Todavia no hay estudios calibrados. Cuando cargues referencias expertas, este panel va a mostrar error medio por fraccion y por tipo de entrada.
        </div>
      ) : (
        <div className="mt-6 grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
          <div className="space-y-6">
            <div className="rounded-[24px] border border-input-border bg-input-bg p-4">
              <h3 className="text-sm font-semibold uppercase tracking-[0.22em] text-title-h1">Por tipo de entrada</h3>
              <div className="mt-4 grid gap-3">
                {summary.by_input_kind.map((item) => (
                  <div key={item.input_kind} className="rounded-2xl border border-input-border bg-card px-4 py-3">
                    <div className="flex items-center justify-between gap-3">
                      <p className="font-medium capitalize text-title-h2">{item.input_kind}</p>
                      <span className="text-sm text-input-text">{item.calibrated_studies} calibrados</span>
                    </div>
                    <div className="mt-3 grid gap-2 text-sm text-input-text md:grid-cols-3">
                      <span>MAPE {item.mean_absolute_percentage_error}%</span>
                      <span>Max {item.max_absolute_percentage_error}%</span>
                      <span>MAE conc {item.mean_absolute_concentration_error} g/dL</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-[24px] border border-input-border bg-input-bg p-4">
              <h3 className="text-sm font-semibold uppercase tracking-[0.22em] text-title-h1">Por categoria de perfil</h3>
              <div className="mt-4 grid gap-3">
                {summary.by_profile_category.filter((item) => item.calibrated_studies > 0).length === 0 ? (
                  <div className="rounded-2xl border border-input-border bg-card px-4 py-3 text-sm text-input-text">
                    Sin perfiles clasificados todavia.
                  </div>
                ) : (
                  summary.by_profile_category
                    .filter((item) => item.calibrated_studies > 0)
                    .map((item) => (
                      <div key={item.profile_category} className="rounded-2xl border border-input-border bg-card px-4 py-3">
                        <div className="flex items-center justify-between gap-3">
                          <p className="font-medium text-title-h2">{formatProfileCategory(item.profile_category)}</p>
                          <span className="text-sm text-input-text">{item.calibrated_studies} calibrados</span>
                        </div>
                        <div className="mt-3 grid gap-2 text-sm text-input-text md:grid-cols-3">
                          <span>MAPE {item.mean_absolute_percentage_error}%</span>
                          <span>Max {item.max_absolute_percentage_error}%</span>
                          <span>MAE conc {item.mean_absolute_concentration_error} g/dL</span>
                        </div>
                      </div>
                    ))
                )}
              </div>
            </div>

            <div className="rounded-[24px] border border-input-border bg-input-bg p-4">
              <h3 className="text-sm font-semibold uppercase tracking-[0.22em] text-title-h1">Calibraciones recientes</h3>
              <div className="mt-4 grid gap-3">
                {summary.recent_calibrations.length === 0 ? (
                  <div className="rounded-2xl border border-input-border bg-card px-4 py-3 text-sm text-input-text">
                    Sin calibraciones recientes.
                  </div>
                ) : (
                  summary.recent_calibrations.map((item) => (
                    <div key={item.study_id} className="rounded-2xl border border-input-border bg-card px-4 py-3">
                      <div className="flex items-center justify-between gap-3">
                        <p className="font-medium text-title-h2">{item.patient_name}</p>
                        <span className="text-xs uppercase tracking-[0.18em] text-input-text">{item.input_kind}</span>
                      </div>
                      <p className="mt-2 text-sm text-input-text">
                        {item.patient_id} | {item.sample_code} | {item.algorithm_version}
                      </p>
                      <p className="mt-1 text-sm text-input-text">
                        Caso {item.case_label ?? "n/d"} | Perfil {formatProfileCategory(item.profile_category ?? "unspecified")}
                      </p>
                      <p className="mt-1 text-sm text-input-text">
                        Metodo {item.reference_method ?? "n/d"} | Operador {item.calibrated_by}
                      </p>
                      <p className="mt-1 text-sm text-input-text">
                        MAPE {item.mean_absolute_percentage_error}% | Max {item.max_absolute_percentage_error}% | {formatDateTime(item.calibrated_at)}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="rounded-[24px] border border-input-border bg-input-bg p-4">
            <h3 className="text-sm font-semibold uppercase tracking-[0.22em] text-title-h1">Error por fraccion</h3>
            {allFractionErrorsZero ? (
              <div className="mt-4 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
                Valores en 0 pueden ser normales: suele indicar que la referencia guardada coincide con el resultado del algoritmo en las calibraciones almacenadas.
              </div>
            ) : null}
            <div className="mt-4 overflow-hidden rounded-2xl border border-input-border bg-card">
              <div className="grid grid-cols-[1fr_1fr_1fr_1fr] gap-3 border-b border-input-border px-4 py-3 text-xs uppercase tracking-[0.2em] text-input-text">
                <span>Fraccion</span>
                <span>MAPE</span>
                <span>Max</span>
                <span>Acierto</span>
              </div>
              {summary.by_fraction.map((item) => (
                <div key={item.code} className="grid grid-cols-[1fr_1fr_1fr_1fr] gap-3 px-4 py-3 text-sm text-title-h2 even:bg-input-bg/45">
                  <div>
                    <p className="font-medium">{item.label}</p>
                    <p className="text-xs text-input-text">{item.code}</p>
                  </div>
                  <div>
                    <p>{item.mean_absolute_percentage_error}%</p>
                    <p className="text-xs text-input-text">{item.mean_absolute_concentration_error} g/dL</p>
                  </div>
                  <div>
                    <p>{item.max_absolute_percentage_error}%</p>
                    <p className="text-xs text-input-text">{item.calibrated_studies} estudios</p>
                  </div>
                  <div>
                    <p>{item.within_two_percentage_points}/{item.calibrated_studies} en +/-2</p>
                    <p className="text-xs text-input-text">{item.within_five_percentage_points}/{item.calibrated_studies} en +/-5</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-input-border bg-input-bg px-4 py-4">
      <p className="text-xs uppercase tracking-[0.18em] text-input-text">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-title-h2">{value}</p>
    </div>
  );
}

function formatDateTime(value: string) {
  return new Date(value).toLocaleString();
}

function formatProfileCategory(value: string) {
  switch (value) {
    case "normal":
      return "Normal";
    case "monoclonal":
      return "Monoclonal";
    case "polyclonal":
      return "Policlonal";
    case "hypogammaglobulinemia":
      return "Hipogammaglobulinemia";
    case "inflammatory":
      return "Inflamatorio";
    case "other":
      return "Otro";
    default:
      return "Sin clasificar";
  }
}
