import type {
  AuditEventRecord,
  StudyCalibrationInput,
  StudyCalibrationRecord,
  StudyCreateInput,
  StudyRecord,
  ValidationSummaryRecord,
} from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function fetchHealth(): Promise<{ status: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/health`);
  if (!response.ok) {
    throw new Error("No se pudo consultar el estado del backend.");
  }
  return response.json();
}

export async function fetchStudies(): Promise<StudyRecord[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/studies`);
  if (!response.ok) {
    throw new Error("No se pudieron cargar los estudios.");
  }
  return response.json();
}

export async function fetchValidationSummary(): Promise<ValidationSummaryRecord> {
  const response = await fetch(`${API_BASE_URL}/api/v1/studies/validation/summary`);
  if (!response.ok) {
    throw new Error("No se pudo cargar el resumen de validacion.");
  }
  return response.json();
}

export function getValidationSummaryCsvUrl(): string {
  return `${API_BASE_URL}/api/v1/studies/validation/summary/export.csv`;
}

export function getValidationSummaryPdfUrl(): string {
  return `${API_BASE_URL}/api/v1/studies/validation/summary/export.pdf`;
}

export function getStudyPdfUrl(studyId: string): string {
  return `${API_BASE_URL}/api/v1/studies/${studyId}/report.pdf`;
}

export async function fetchStudyAudit(studyId: string): Promise<AuditEventRecord[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/studies/${studyId}/audit`);
  if (!response.ok) {
    throw new Error("No se pudo cargar la auditoria del estudio.");
  }
  return response.json();
}

export async function saveStudyCalibration(
  studyId: string,
  payload: StudyCalibrationInput,
): Promise<StudyCalibrationRecord> {
  const response = await fetch(`${API_BASE_URL}/api/v1/studies/${studyId}/calibration`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await buildErrorMessage(response, "No se pudo guardar la calibracion."));
  }

  return response.json();
}

export async function createStudy(payload: StudyCreateInput): Promise<StudyRecord> {
  if (!payload.file) {
    throw new Error("Debes seleccionar un archivo de entrada.");
  }

  const formData = new FormData();
  formData.append("patient_name", payload.patient_name);
  formData.append("patient_id", payload.patient_id);
  formData.append("sample_code", payload.sample_code);
  formData.append("total_proteins", String(payload.total_proteins));
  formData.append("input_kind", payload.input_kind);
  formData.append("audit_actor", payload.audit_actor);
  formData.append("source_file", payload.file);

  if (payload.sample_collected_at) {
    formData.append("sample_collected_at", payload.sample_collected_at);
  }
  if (payload.sample_operator_name.trim()) {
    formData.append("sample_operator_name", payload.sample_operator_name.trim());
  }
  if (payload.sample_notes.trim()) {
    formData.append("sample_notes", payload.sample_notes.trim());
  }

  const response = await fetch(`${API_BASE_URL}/api/v1/studies/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await buildErrorMessage(response, "No se pudo generar el analisis."));
  }

  return response.json();
}

async function buildErrorMessage(response: Response, fallback: string): Promise<string> {
  const rawBody = await response.text();
  if (!rawBody) {
    return fallback;
  }

  try {
    const payload = JSON.parse(rawBody) as { detail?: string | { msg?: string }[] };
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
    if (Array.isArray(payload.detail) && payload.detail[0]?.msg) {
      return payload.detail[0].msg;
    }
  } catch {
    return rawBody;
  }

  return fallback;
}
