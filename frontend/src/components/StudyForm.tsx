import type { FormEvent } from "react";
import { useState } from "react";

import type { StudyCreateInput } from "../types";

type Props = {
  onSubmit: (payload: StudyCreateInput) => Promise<void>;
  isSubmitting: boolean;
};

const initialState: StudyCreateInput = {
  patient_name: "",
  patient_id: "",
  sample_code: "",
  sample_collected_at: null,
  sample_operator_name: "",
  sample_notes: "",
  total_proteins: 7.2,
  input_kind: "image",
  file: null,
  audit_actor: "operador-demo",
};

export function StudyForm({ onSubmit, isSubmitting }: Props) {
  const [form, setForm] = useState<StudyCreateInput>(initialState);
  const [fileInputKey, setFileInputKey] = useState(0);

  function updateField<K extends keyof StudyCreateInput>(key: K, value: StudyCreateInput[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      await onSubmit(form);
      setForm(initialState);
      setFileInputKey((current) => current + 1);
    } catch {
      return;
    }
  }

  const fieldClass = "rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-input-text outline-none transition focus:border-title-h1";
  const fileAccept = form.input_kind === "image" ? "image/*,.png,.jpg,.jpeg,.tif,.tiff,.bmp" : ".csv,.txt,.tsv,.json";

  return (
    <form onSubmit={handleSubmit} className="grid gap-4">
      <div className="grid gap-4 md:grid-cols-2">
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Paciente</span>
          <input required value={form.patient_name} onChange={(event) => updateField("patient_name", event.target.value)} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">ID paciente</span>
          <input required value={form.patient_id} onChange={(event) => updateField("patient_id", event.target.value)} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Codigo de muestra</span>
          <input required value={form.sample_code} onChange={(event) => updateField("sample_code", event.target.value)} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Proteinas totales (g/dL)</span>
          <input required type="number" min="0.1" max="20" step="0.1" value={form.total_proteins} onChange={(event) => updateField("total_proteins", Number(event.target.value))} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Tipo de entrada</span>
          <select value={form.input_kind} onChange={(event) => updateField("input_kind", event.target.value as "image" | "curve")} className={fieldClass}>
            <option value="image">Imagen</option>
            <option value="curve">Curva</option>
          </select>
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Archivo de entrada</span>
          <input
            key={fileInputKey}
            required
            type="file"
            accept={fileAccept}
            onChange={(event) => updateField("file", event.target.files?.[0] ?? null)}
            className={fieldClass}
          />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Fecha/hora muestra</span>
          <input type="datetime-local" value={form.sample_collected_at ? form.sample_collected_at.slice(0, 16) : ""} onChange={(event) => updateField("sample_collected_at", event.target.value ? new Date(event.target.value).toISOString() : null)} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Operador</span>
          <input value={form.sample_operator_name} onChange={(event) => updateField("sample_operator_name", event.target.value)} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm md:col-span-2">
          <span className="text-input-text">Notas de muestra</span>
          <textarea rows={3} value={form.sample_notes} onChange={(event) => updateField("sample_notes", event.target.value)} className={fieldClass} />
        </label>
        <label className="grid gap-2 text-sm">
          <span className="text-input-text">Actor auditoria</span>
          <input required value={form.audit_actor} onChange={(event) => updateField("audit_actor", event.target.value)} className={fieldClass} />
        </label>
      </div>
      <button
        type="submit"
        disabled={isSubmitting}
        className="inline-flex items-center justify-center rounded-full px-5 py-3 font-semibold text-btn-text shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
        style={{ background: "linear-gradient(90deg, #3A92EB 0%, #47B4F6 100%)" }}
      >
        {isSubmitting ? "Procesando..." : "Cargar y analizar estudio"}
      </button>
    </form>
  );
}