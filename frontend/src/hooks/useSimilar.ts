"use client";

import useSWR from "swr";
import { apiClient } from "@/lib/api-client";
import type { SimilarStrategyItem } from "@/types/api";

interface SimilarResponse {
  analysis_id: string;
  similar: SimilarStrategyItem[];
}

const fetcher = (path: string) => apiClient.get<SimilarResponse>(path);

export function useSimilar(analysisId: string | null) {
  const { data, error, isLoading } = useSWR(
    analysisId ? `/v1/similar/${analysisId}` : null,
    fetcher,
    { revalidateOnFocus: false }
  );

  return { similar: data?.similar ?? [], isLoading, error };
}
