"use client";

import { use, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAnalysis } from "@/hooks/useAnalysis";
import { useSSE } from "@/hooks/useSSE";
import { PIPELINE_STAGES } from "@/types/analysis";
import { cn } from "@/lib/utils";

export default function AnalysisTrackerPage({
  params,
}: {
  params: Promise<{ analysisId: string }>;
}) {
  const { analysisId } = use(params);
  const router = useRouter();
  const { analysis, isComplete, isFailed } = useAnalysis(analysisId);
  const { stages, isComplete: sseComplete } = useSSE(analysisId);

  useEffect(() => {
    if (isComplete || sseComplete) {
      setTimeout(() => router.push(`/analyze/${analysisId}/report`), 800);
    }
  }, [isComplete, sseComplete, analysisId, router]);

  const stageStatus = (stageId: string) => {
    const log = stages.find((s) => s.stage_name === stageId);
    if (!log) return "pending";
    return log.status;
  };

  return (
    <main className="min-h-screen">
      <nav className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <Link href="/" className="font-mono font-bold text-lg text-brand-500 tracking-tight">
          StrategyDNA
        </Link>
        <span className="text-xs text-gray-500 font-mono">
          {analysisId.slice(0, 8)}…
        </span>
      </nav>

      <div className="max-w-2xl mx-auto px-6 py-12">
        <h1 className="text-2xl font-bold text-white mb-2">Analysis in Progress</h1>
        <p className="text-gray-400 text-sm mb-8">
          Running 9-stage forensic pipeline…
        </p>

        {/* Progress bar */}
        <div className="w-full bg-gray-800 rounded-full h-1.5 mb-8">
          <div
            className="bg-brand-500 h-1.5 rounded-full transition-all duration-500"
            style={{ width: `${analysis?.stage_progress ?? 0}%` }}
          />
        </div>

        {/* Stage timeline */}
        <div className="space-y-3">
          {PIPELINE_STAGES.map((stage) => {
            const status = stageStatus(stage.id);
            return (
              <div key={stage.id} className="panel px-4 py-3 flex items-center gap-4">
                <StageIcon status={status} />
                <div className="flex-1">
                  <div
                    className={cn(
                      "text-sm font-medium",
                      status === "completed" ? "text-white" : "text-gray-500"
                    )}
                  >
                    {stage.label}
                  </div>
                  <div className="text-xs text-gray-600 font-mono">{stage.id}</div>
                </div>
                {status === "running" && (
                  <span className="text-xs text-brand-500 animate-pulse">running…</span>
                )}
                {status === "failed" && (
                  <span className="text-xs text-red-400">failed</span>
                )}
              </div>
            );
          })}
        </div>

        {isFailed && (
          <div className="mt-6 bg-red-900/30 border border-red-700 rounded-lg px-4 py-3 text-red-300 text-sm">
            Analysis failed. Check logs for details.
          </div>
        )}

        {(isComplete || sseComplete) && (
          <div className="mt-6 bg-green-900/30 border border-green-700 rounded-lg px-4 py-3 text-green-300 text-sm text-center">
            ✓ Analysis complete — loading report…
          </div>
        )}
      </div>
    </main>
  );
}

function StageIcon({ status }: { status: string }) {
  if (status === "completed") return <span className="text-green-500 text-sm w-5">✓</span>;
  if (status === "running") return (
    <span className="w-5 h-5 border-2 border-brand-500 border-t-transparent rounded-full animate-spin block" />
  );
  if (status === "failed") return <span className="text-red-400 text-sm w-5">✗</span>;
  return <span className="w-4 h-4 rounded-full border border-gray-700 block" />;
}
