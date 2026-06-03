export interface ApiError {
  detail: string;
  status: number;
}

export interface UploadArtifactResponse {
  artifact_id: string;
  file_type: string;
  file_size_bytes: number;
}

export interface CreateAnalysisRequest {
  artifact_ids: string[];
}

export interface AnalysisResponse {
  analysis_id: string;
  status: "pending" | "processing" | "completed" | "failed";
  stage: string | null;
  stage_progress: number;
  created_at: string;
}

export interface StagePipelineEvent {
  stage_name: string;
  status: "running" | "completed" | "failed" | "skipped";
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
}

export interface SimilarStrategyItem {
  fingerprint_id: string;
  strategy_type: string;
  risk_tier: string;
  is_verified: boolean;
  similarity: number;
  top_strategy: string | null;
  overall_confidence: number | null;
}
