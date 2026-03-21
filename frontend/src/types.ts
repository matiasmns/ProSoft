export type FractionResult = {
  code: string;
  label: string;
  percentage: number;
  concentration: number;
};

export type DensitogramPoint = {
  x: number;
  y: number;
};

export type AuditEventRecord = {
  id: string;
  entity_type: string;
  entity_id: string;
  action: string;
  actor: string;
  event_at: string;
  payload: Record<string, unknown>;
};

export type StudyRecord = {
  id: string;
  patient_name: string;
  patient_id: string;
  sample_code: string;
  sample_collected_at: string | null;
  sample_operator_name: string | null;
  sample_notes: string | null;
  total_proteins: number;
  input_kind: "image" | "curve";
  source_filename: string;
  status: "processed" | "review_required";
  created_at: string;
  algorithm_version: string;
  fractions: FractionResult[];
  technical_alerts: string[];
  densitogram: DensitogramPoint[];
};

export type StudyCreateInput = {
  patient_name: string;
  patient_id: string;
  sample_code: string;
  sample_collected_at: string | null;
  sample_operator_name: string;
  sample_notes: string;
  total_proteins: number;
  input_kind: "image" | "curve";
  file: File | null;
  audit_actor: string;
};