"use client";

import useSWR from "swr";
import { apiClient } from "@/lib/api-client";
import type { Report } from "@/types/report";

const fetcher = (path: string) => apiClient.get<Report>(path);

export function useReport(analysisId: string | null) {
  const { data, error, isLoading } = useSWR(
    analysisId ? `/v1/reports/${analysisId}` : null,
    fetcher,
    { revalidateOnFocus: false }
  );

  return { report: data, isLoading, error };
}
