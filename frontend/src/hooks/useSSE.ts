"use client";

import { useEffect, useRef, useState } from "react";
import type { StagePipelineEvent } from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface SSEState {
  stages: StagePipelineEvent[];
  isComplete: boolean;
  isFailed: boolean;
  error: string | null;
}

export function useSSE(analysisId: string | null): SSEState {
  const [state, setState] = useState<SSEState>({
    stages: [],
    isComplete: false,
    isFailed: false,
    error: null,
  });
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!analysisId) return;
    if (state.isComplete || state.isFailed) return;

    const url = `${API_BASE}/v1/analyses/${analysisId}/stream`;
    const es = new EventSource(url);
    esRef.current = es;

    es.addEventListener("stage_update", (e) => {
      const event: StagePipelineEvent = JSON.parse(e.data);
      setState((prev) => {
        const existing = prev.stages.findIndex((s) => s.stage_name === event.stage_name);
        const stages =
          existing >= 0
            ? prev.stages.map((s, i) => (i === existing ? event : s))
            : [...prev.stages, event];
        return { ...prev, stages };
      });
    });

    es.addEventListener("analysis:completed", () => {
      setState((prev) => ({ ...prev, isComplete: true }));
      es.close();
    });

    es.addEventListener("analysis:failed", (e) => {
      const data = JSON.parse(e.data);
      setState((prev) => ({
        ...prev,
        isFailed: true,
        error: data.message || "Analysis failed",
      }));
      es.close();
    });

    es.onerror = () => {
      // EventSource auto-reconnects on error; no cleanup needed
    };

    return () => {
      es.close();
    };
  }, [analysisId]);

  return state;
}
