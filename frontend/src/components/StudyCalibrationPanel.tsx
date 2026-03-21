import type { FormEvent } from "react";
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
  { value: "monoclonal", label: "Monoclonal" },
  { value: "polyclonal", label: "Policlonal" },
  { value: "hypogammaglobulinemia", label: "Hipogammaglobulinemia" },
  { value: "inflammatory", label: "Inflamatorio" },
  { value: "other", label: "Otro" },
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
    <section className="rounded-[24px] border border-input-border bg-input-bg p-4">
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

      <form onSubmit={handleSubmit} className="mt-4 grid gap-4">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <label className="grid gap-2 text-sm">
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
          <label className="grid gap-2 text-sm">
            <span className="text-input-text">Categoria de perfil</span>
            <select
              value={form.profileCategory}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  profileCategory: event.target.value as ProfileCategory | "",
                }))
              }
              className={FIELD_CLASS}
            >
              <option value="">Sin clasificar</option>
              {PROFILE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Notas</span>
          <input
            value={form.notes}
            onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))}
            className={FIELD_CLASS}
          />
        </label>

        <div className="overflow-hidden rounded-2xl border border-input-border bg-card">
          <div className="grid grid-cols-[1.2fr_1fr_1fr] gap-3 border-b border-input-border px-4 py-3 text-xs uppercase tracking-[0.22em] text-input-text">
            <span>Fraccion</span>
            <span>Referencia %</span>
            <span>Referencia g/dL</span>
          </div>
          {form.fractions.map((fraction, index) => (
            <div key={fraction.code} className="grid grid-cols-[1.2fr_1fr_1fr] gap-3 border-b border-input-border/70 px-4 py-3 last:border-b-0">
              <div>
                <p className="font-medium text-title-h2">{fraction.label}</p>
                <p className="text-sm text-input-text">{fraction.code}</p>
              </div>
              <input
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={fraction.percentage}
                onChange={(event) => updateFraction(index, "percentage", event.target.value)}
                className={FIELD_CLASS}
              />
              <input
                type="number"
                step="0.01"
                min="0"
                value={fraction.concentration}
                onChange={(event) => updateFraction(index, "concentration", event.target.value)}
                className={FIELD_CLASS}
              />
            </div>
          ))}
        </div>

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
      return "n/d";
  }
}

const FIELD_CLASS =
  "rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-input-text outline-none transition focus:border-title-h1";