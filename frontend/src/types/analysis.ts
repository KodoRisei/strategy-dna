export type AnalysisStatus = "pending" | "processing" | "completed" | "failed";

export interface Analysis {
  analysis_id: string;
  status: AnalysisStatus;
  stage: string | null;
  stage_progress: number;
  created_at: string;
}

export const PIPELINE_STAGES = [
  { id: "s1_ingest", label: "File Ingestion" },
  { id: "s2_cv_extract", label: "CV Extraction" },
  { id: "s3_ts_reconstruct", label: "Time Series Reconstruction" },
  { id: "s4_feature_eng", label: "Feature Engineering" },
  { id: "s5_classify", label: "Strategy Classification" },
  { id: "s6_anomaly", label: "Anomaly Detection" },
  { id: "s7_embed", label: "Embedding Generation" },
  { id: "s8_explain", label: "AI Explanation" },
  { id: "s9_report", label: "Report Assembly" },
] as const;

export type PipelineStageId = (typeof PIPELINE_STAGES)[number]["id"];
