"use client";

import useSWR from "swr";
import { apiClient } from "@/lib/api-client";
import type { Analysis } from "@/types/analysis";

const fetcher = (path: string) => apiClient.get<Analysis>(path);

export function useAnalysis(analysisId: string | null) {
  const { data, error, isLoading } = useSWR(
    analysisId ? `/v1/analyses/${analysisId}` : null,
    fetcher,
    {
      refreshInterval: (data) => {
        if (!data) return 2000;
        return data.status === "processing" || data.status === "pending" ? 2000 : 0;
      },
      revalidateOnFocus: false,
    }
  );

  return {
    analysis: data,
    isLoading,
    error,
    isComplete: data?.status === "completed",
    isFailed: data?.status === "failed",
  };
}
