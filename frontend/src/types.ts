export type FractionCode = "ALB" | "A1" | "A2" | "BET" | "GAM";
export type ProfileCategory =
  | "normal"
  | "monoclonal"
  | "polyclonal"
  | "hypogammaglobulinemia"
  | "inflammatory"
  | "other";

export type FractionResult = {
  code: FractionCode;
  label: string;
  percentage: number;
  concentration: number;
};

export type FractionSegment = {
  code: FractionCode;
  label: string;
  start_x: number;
  end_x: number;
  peak_x: number;
  peak_y: number;
  percentage: number;
};

export type FractionReference = {
  code: FractionCode;
  percentage: number;
  concentration: number | null;
};

export type CalibrationComparison = {
  code: FractionCode;
  label: string;
  algorithm_percentage: number;
  reference_percentage: number;
  delta_percentage: number;
  algorithm_concentration: number;
  reference_concentration: number;
  delta_concentration: number;
};

export type CalibrationSummary = {
  mean_absolute_percentage_error: number;
  max_absolute_percentage_error: number;
  mean_absolute_concentration_error: number;
  within_two_percentage_points: number;
  within_five_percentage_points: number;
  reference_total_percentage: number;
};

export type StudyCalibrationRecord = {
  calibrated_at: string;
  calibrated_by: string;
  notes: string | null;
  case_label: string | null;
  reference_method: string | null;
  profile_category: ProfileCategory | null;
  fractions: FractionReference[];
  comparisons: CalibrationComparison[];
  summary: CalibrationSummary;
};

export type ValidationInputKindSummary = {
  input_kind: "image" | "curve";
  calibrated_studies: number;
  mean_absolute_percentage_error: number;
  max_absolute_percentage_error: number;
  mean_absolute_concentration_error: number;
};

export type ValidationProfileCategorySummary = {
  profile_category: string;
  calibrated_studies: number;
  mean_absolute_percentage_error: number;
  max_absolute_percentage_error: number;
  mean_absolute_concentration_error: number;
};

export type ValidationFractionSummary = {
  code: FractionCode;
  label: string;
  calibrated_studies: number;
  mean_absolute_percentage_error: number;
  max_absolute_percentage_error: number;
  mean_absolute_concentration_error: number;
  within_two_percentage_points: number;
  within_five_percentage_points: number;
};

export type ValidationStudySummary = {
  study_id: string;
  patient_name: string;
  patient_id: string;
  sample_code: string;
  input_kind: "image" | "curve";
  algorithm_version: string;
  calibrated_at: string;
  calibrated_by: string;
  case_label: string | null;
  reference_method: string | null;
  profile_category: ProfileCategory | null;
  mean_absolute_percentage_error: number;
  max_absolute_percentage_error: number;
};

export type ValidationSummaryRecord = {
  total_studies: number;
  calibrated_studies: number;
  mean_absolute_percentage_error: number;
  max_absolute_percentage_error: number;
  mean_absolute_concentration_error: number;
  fully_within_two_percentage_points: number;
  fully_within_five_percentage_points: number;
  by_input_kind: ValidationInputKindSummary[];
  by_profile_category: ValidationProfileCategorySummary[];
  by_fraction: ValidationFractionSummary[];
  recent_calibrations: ValidationStudySummary[];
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

export type DensitogramPoint = {
  x: number;
  y: number;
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
  fraction_segments: FractionSegment[];
  technical_alerts: string[];
  densitogram: DensitogramPoint[];
  calibration: StudyCalibrationRecord | null;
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

export type StudyCalibrationInput = {
  actor: string;
  notes: string | null;
  case_label: string | null;
  reference_method: string | null;
  profile_category: ProfileCategory | null;
  fractions: FractionReference[];
};
