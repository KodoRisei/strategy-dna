"use client";

import useSWR from "swr";
import { apiClient } from "@/lib/api-client";
import type { AnalysisResponse } from "@/types/api";

interface AnalysisListResponse {
  analyses: AnalysisResponse[];
  total: number;
}

const fetcher = (path: string) => apiClient.get<AnalysisListResponse>(path);

export function useAnalysisList() {
  const { data, error, isLoading, mutate } = useSWR(
    "/v1/analyses",
    fetcher,
    { refreshInterval: 5000 } // poll while jobs may be in-flight
  );

  return {
    analyses: data?.analyses ?? [],
    total: data?.total ?? 0,
    isLoading,
    error,
    refresh: mutate,
  };
}
