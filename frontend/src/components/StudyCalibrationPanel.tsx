import type { FormEvent, ReactNode } from "react";
import { useEffect, useState } from "react";

import { saveStudyCalibration } from "../lib/api";
import type {
  CalibrationComparison,
  FractionCode,
  FractionReference,
  ProfileCategory,
  StudyCalibrationRecord,
  StudyRecord,
} from "../types";

type Props = {
  study: StudyRecord;
  onCalibrationSaved: (studyId: string, calibration: StudyCalibrationRecord) => void | Promise<void>;
};

type CalibrationFormFraction = {
  code: FractionCode;
  label: string;
  percentage: string;
  concentration: string;
};

type CalibrationFormState = {
  actor: string;
  notes: string;
  caseLabel: string;
  referenceMethod: string;
  profileCategory: ProfileCategory | "";
  fractions: CalibrationFormFraction[];
};

const PROFILE_OPTIONS: { value: ProfileCategory; label: string }[] = [
  { value: "normal", label: "Normal" },
  { value: "monoclonal", label: "Pico monoclonal" },
  { value: "polyclonal", label: "Aumento policlonal" },
  { value: "hypogammaglobulinemia", label: "Hipogammaglobulinemia" },
  { value: "inflammatory", label: "Patron inflamatorio" },
  { value: "other", label: "Otro patron" },
];

export function StudyCalibrationPanel({ study, onCalibrationSaved }: Props) {
  const [form, setForm] = useState<CalibrationFormState>(() => buildFormState(study));
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setForm(buildFormState(study));
  }, [study]);

  const totalPercentage = form.fractions.reduce((sum, fraction) => sum + (Number(fraction.percentage) || 0), 0);
  const hasCalibration = study.calibration !== null;

  function updateFraction(index: number, field: "percentage" | "concentration", value: string) {
    setForm((current) => ({
      ...current,
      fractions: current.fractions.map((fraction, fractionIndex) =>
        fractionIndex === index ? { ...fraction, [field]: value } : fraction,
      ),
    }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!form.actor.trim()) {
      setError("Debes informar el actor de calibracion.");
      return;
    }
    if (totalPercentage < 99 || totalPercentage > 101) {
      setError("La suma de porcentajes de referencia debe quedar entre 99 y 101.");
      return;
    }

    try {
      setIsSubmitting(true);
      const calibration = await saveStudyCalibration(study.id, {
        actor: form.actor.trim(),
        notes: form.notes.trim() || null,
        case_label: form.caseLabel.trim() || null,
        reference_method: form.referenceMethod.trim() || null,
        profile_category: form.profileCategory || null,
        fractions: form.fractions.map<FractionReference>((fraction) => ({
          code: fraction.code,
          percentage: Number(fraction.percentage),
          concentration: fraction.concentration.trim() ? Number(fraction.concentration) : null,
        })),
      });
      await onCalibrationSaved(study.id, calibration);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "No se pudo guardar la calibracion.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="rounded-[28px] border border-input-border bg-white p-5 shadow-glow md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h4 className="text-sm font-semibold uppercase tracking-[0.24em] text-title-h1">Calibracion</h4>
          <p className="mt-1 text-sm text-input-text">
            Carga una referencia experta para medir desvio del algoritmo por fraccion.
          </p>
        </div>
        <div className="rounded-full border border-input-border bg-card px-3 py-1 text-xs font-medium text-input-text">
          Suma referencia {totalPercentage.toFixed(2)}%
        </div>
      </div>

      {hasCalibration ? (
        <div className="mt-4 grid gap-3 md:grid-cols-3 xl:grid-cols-6">
          <SummaryCard label="Calibrado por" value={study.calibration?.calibrated_by ?? "n/d"} />
          <SummaryCard label="Fecha" value={formatDateTime(study.calibration?.calibrated_at)} />
          <SummaryCard label="Caso" value={study.calibration?.case_label ?? "n/d"} />
          <SummaryCard label="Metodo" value={study.calibration?.reference_method ?? "n/d"} />
          <SummaryCard label="Perfil" value={formatProfileCategory(study.calibration?.profile_category)} />
          <SummaryCard label="MAPE %" value={String(study.calibration?.summary.mean_absolute_percentage_error ?? "n/d")} />
        </div>
      ) : null}

      {study.calibration ? (
        <div className="mt-4 overflow-hidden rounded-2xl border border-input-border bg-card">
          <div className="grid grid-cols-[1.2fr_1fr_1fr_1fr] gap-3 border-b border-input-border px-4 py-3 text-xs uppercase tracking-[0.22em] text-input-text">
            <span>Fraccion</span>
            <span>Algoritmo</span>
            <span>Referencia</span>
            <span>Delta</span>
          </div>
          {study.calibration.comparisons.map((comparison) => (
            <ComparisonRow key={comparison.code} comparison={comparison} />
          ))}
        </div>
      ) : (
        <div className="mt-4 rounded-2xl border border-dashed border-input-border bg-card px-4 py-3 text-sm text-input-text">
          Este estudio todavia no tiene una referencia experta cargada.
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-6 grid gap-5">
        <div className="grid gap-5 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)]">
          <FormSection
            title="Datos de referencia"
            description="Identifica quien calibra el estudio y con que referencia se toma la decision."
          >
            <div className="grid gap-3 md:grid-cols-2">
              <label className="grid gap-2 text-sm md:col-span-2">
                <span className="text-input-text">Actor de calibracion</span>
                <input
                  value={form.actor}
                  onChange={(event) => setForm((current) => ({ ...current, actor: event.target.value }))}
                  className={FIELD_CLASS}
                />
              </label>
              <label className="grid gap-2 text-sm">
                <span className="text-input-text">Caso / etiqueta</span>
                <input
                  value={form.caseLabel}
                  onChange={(event) => setForm((current) => ({ ...current, caseLabel: event.target.value }))}
                  className={FIELD_CLASS}
                  placeholder="VAL-001 normal"
                />
              </label>
              <label className="grid gap-2 text-sm">
                <span className="text-input-text">Metodo de referencia</span>
                <input
                  value={form.referenceMethod}
                  onChange={(event) => setForm((current) => ({ ...current, referenceMethod: event.target.value }))}
                  className={FIELD_CLASS}
                  placeholder="manual experto / software comparador"
                />
              </label>
            </div>
          </FormSection>

          <FormSection
            title="Clasificacion y notas"
            description="Define el patron del perfil y agrega contexto util para auditoria o validacion."
          >
            <div className="grid gap-3">
              <label className="grid gap-2 text-sm">
                <span className="text-input-text">Categoria de perfil</span>
                <div className="relative">
                  <select
                    value={form.profileCategory}
                    onChange={(event) =>
                      setForm((current) => ({
                        ...current,
                        profileCategory: event.target.value as ProfileCategory | "",
                      }))
                    }
                    className={SELECT_FIELD_CLASS}
                  >
                    <option value="">Sin clasificar</option>
                    {PROFILE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                  <span className="pointer-events-none absolute inset-y-0 right-4 flex items-center text-title-h1">
                    <svg viewBox="0 0 20 20" fill="none" className="h-4 w-4" aria-hidden="true">
                      <path d="M5 7.5 10 12.5 15 7.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </span>
                </div>
              </label>

              <label className="grid gap-2 text-sm">
                <span className="text-input-text">Notas</span>
                <textarea
                  rows={4}
                  value={form.notes}
                  onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))}
                  className={TEXTAREA_CLASS}
                  placeholder="Observaciones del experto, criterios usados o comentarios del caso."
                />
              </label>

              <div className="rounded-2xl border border-white/80 bg-white px-4 py-3 text-sm text-input-text shadow-sm">
                La referencia debe sumar entre 99% y 101%. Total actual: <span className="font-semibold text-title-h2">{totalPercentage.toFixed(2)}%</span>
              </div>
            </div>
          </FormSection>
        </div>

        <FormSection
          title="Valores por fraccion"
          description="Carga la referencia experta de porcentaje y concentracion para cada fraccion."
        >
          <div className="overflow-hidden rounded-2xl border border-input-border bg-white">
            <div className="hidden grid-cols-[1.2fr_1fr_1fr] gap-3 border-b border-input-border bg-input-bg px-4 py-3 text-xs uppercase tracking-[0.22em] text-input-text md:grid">
              <span>Fraccion</span>
              <span>Referencia %</span>
              <span>Referencia g/dL</span>
            </div>
            {form.fractions.map((fraction, index) => (
              <div
                key={fraction.code}
                className="grid gap-3 border-b border-input-border/70 px-4 py-4 last:border-b-0 md:grid-cols-[1.2fr_1fr_1fr] md:items-center"
              >
                <div>
                  <p className="font-medium text-title-h2">{fraction.label}</p>
                  <p className="text-sm text-input-text">{fraction.code}</p>
                </div>
                <label className="grid gap-2 text-sm md:contents">
                  <span className="text-input-text md:hidden">Referencia %</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="100"
                    value={fraction.percentage}
                    onChange={(event) => updateFraction(index, "percentage", event.target.value)}
                    className={FIELD_CLASS}
                  />
                </label>
                <label className="grid gap-2 text-sm md:contents">
                  <span className="text-input-text md:hidden">Referencia g/dL</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={fraction.concentration}
                    onChange={(event) => updateFraction(index, "concentration", event.target.value)}
                    className={FIELD_CLASS}
                  />
                </label>
              </div>
            ))}
          </div>
        </FormSection>

        {error ? (
          <div className="rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
        ) : null}

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex items-center justify-center rounded-full px-5 py-3 font-semibold text-btn-text shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
          style={{ background: "linear-gradient(90deg, #2F7FD7 0%, #47B4F6 100%)" }}
        >
          {isSubmitting ? "Guardando calibracion..." : hasCalibration ? "Actualizar referencia" : "Guardar referencia"}
        </button>
      </form>
    </section>
  );
}

function buildFormState(study: StudyRecord): CalibrationFormState {
  const referenceFractions = study.calibration?.fractions ?? study.fractions.map((fraction) => ({
    code: fraction.code,
    percentage: fraction.percentage,
    concentration: fraction.concentration,
  }));

  return {
    actor: study.calibration?.calibrated_by ?? study.sample_operator_name ?? "operador-demo",
    notes: study.calibration?.notes ?? "",
    caseLabel: study.calibration?.case_label ?? `${study.sample_code}`,
    referenceMethod: study.calibration?.reference_method ?? "manual experto",
    profileCategory: study.calibration?.profile_category ?? "",
    fractions: study.fractions.map((fraction) => {
      const reference = referenceFractions.find((item) => item.code === fraction.code);
      return {
        code: fraction.code,
        label: fraction.label,
        percentage: reference ? String(reference.percentage) : String(fraction.percentage),
        concentration:
          reference?.concentration !== null && reference?.concentration !== undefined
            ? String(reference.concentration)
            : String(fraction.concentration),
      };
    }),
  };
}

function FormSection({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <div className="rounded-[24px] border border-input-border bg-card p-4 md:p-5">
      <div className="mb-4">
        <h5 className="text-sm font-semibold uppercase tracking-[0.2em] text-title-h1">{title}</h5>
        <p className="mt-2 text-sm text-input-text">{description}</p>
      </div>
      {children}
    </div>
  );
}

function SummaryCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-input-border bg-card px-4 py-3">
      <p className="text-xs uppercase tracking-[0.18em] text-input-text">{label}</p>
      <p className="mt-2 font-semibold text-title-h2">{value}</p>
    </div>
  );
}

function ComparisonRow({ comparison }: { comparison: CalibrationComparison }) {
  const deltaClass =
    Math.abs(comparison.delta_percentage) <= 2
      ? "text-emerald-700"
      : comparison.delta_percentage > 0
        ? "text-amber-700"
        : "text-rose-700";

  return (
    <div className="grid grid-cols-[1.2fr_1fr_1fr_1fr] gap-3 px-4 py-3 text-sm text-title-h2 even:bg-input-bg/45">
      <div>
        <p className="font-medium">{comparison.label}</p>
        <p className="text-xs text-input-text">{comparison.code}</p>
      </div>
      <div>
        <p>{comparison.algorithm_percentage}%</p>
        <p className="text-xs text-input-text">{comparison.algorithm_concentration} g/dL</p>
      </div>
      <div>
        <p>{comparison.reference_percentage}%</p>
        <p className="text-xs text-input-text">{comparison.reference_concentration} g/dL</p>
      </div>
      <div className={deltaClass}>
        <p>{formatSigned(comparison.delta_percentage)} pts</p>
        <p className="text-xs">{formatSigned(comparison.delta_concentration)} g/dL</p>
      </div>
    </div>
  );
}

function formatSigned(value: number) {
  return value > 0 ? `+${value.toFixed(2)}` : value.toFixed(2);
}

function formatDateTime(value: string | null | undefined) {
  if (!value) {
    return "n/d";
  }
  return new Date(value).toLocaleString();
}

function formatProfileCategory(value: ProfileCategory | null | undefined) {
  switch (value) {
    case "normal":
      return "Normal";
    case "monoclonal":
      return "Pico monoclonal";
    case "polyclonal":
      return "Aumento policlonal";
    case "hypogammaglobulinemia":
      return "Hipogammaglobulinemia";
    case "inflammatory":
      return "Patron inflamatorio";
    case "other":
      return "Otro patron";
    default:
      return "n/d";
  }
}

const FIELD_CLASS =
  "min-w-0 w-full rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-input-text outline-none transition focus:border-title-h1";
const SELECT_FIELD_CLASS = `${FIELD_CLASS} appearance-none pr-11`;
const TEXTAREA_CLASS = `${FIELD_CLASS} min-h-[120px] resize-y`;
