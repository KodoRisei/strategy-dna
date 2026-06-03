"use client";

import Link from "next/link";
import { signOut } from "next-auth/react";
import { useAnalysisList } from "@/hooks/useAnalysisList";
import { cn } from "@/lib/utils";

const STATUS_STYLES: Record<string, string> = {
  pending: "text-gray-400 bg-gray-800",
  processing: "text-yellow-400 bg-yellow-900/30",
  completed: "text-green-400 bg-green-900/30",
  failed: "text-red-400 bg-red-900/30",
};

const STAGE_LABELS: Record<string, string> = {
  s1_ingest: "Ingesting",
  s2_cv_extract: "CV Extraction",
  s3_ts_reconstruct: "Reconstructing",
  s4_feature_eng: "Feature Eng.",
  s5_classify: "Classifying",
  s6_anomaly: "Anomaly Check",
  s7_embed: "Embedding",
  s8_explain: "AI Explanation",
  s9_report: "Assembling",
};

export default function DashboardPage() {
  const { analyses, isLoading } = useAnalysisList();

  return (
    <main className="min-h-screen">
      <nav className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <Link href="/" className="font-mono font-bold text-lg text-brand-500 tracking-tight">
          StrategyDNA
        </Link>
        <div className="flex items-center gap-3">
          <Link
            href="/analyze"
            className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-1.5 rounded-md text-sm transition-colors"
          >
            + New Analysis
          </Link>
          <button
            onClick={() => signOut({ callbackUrl: "/login" })}
            className="text-gray-500 hover:text-white text-sm transition-colors"
          >
            Sign out
          </button>
        </div>
      </nav>

      <div className="max-w-5xl mx-auto px-6 py-12">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-white">Analysis History</h1>
          {!isLoading && analyses.length > 0 && (
            <span className="text-xs text-gray-500 font-mono">{analyses.length} total</span>
          )}
        </div>

        {isLoading ? (
          <div className="text-gray-600 text-sm">Loading…</div>
        ) : analyses.length === 0 ? (
          <div className="panel p-12 text-center text-gray-500">
            <div className="text-4xl mb-4">📋</div>
            <p className="text-sm">No analyses yet.</p>
            <Link
              href="/analyze"
              className="inline-block mt-4 bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 rounded-md text-sm transition-colors"
            >
              Start your first analysis
            </Link>
          </div>
        ) : (
          <div className="space-y-2">
            {analyses.map((a) => (
              <AnalysisRow key={a.analysis_id} analysis={a} />
            ))}
          </div>
        )}
      </div>
    </main>
  );
}

function AnalysisRow({ analysis }: { analysis: { analysis_id: string; status: string; stage: string | null; stage_progress: number; created_at: string } }) {
  const isComplete = analysis.status === "completed";
  const isFailed = analysis.status === "failed";

  return (
    <div className="panel px-5 py-4 flex items-center gap-4">
      {/* Status badge */}
      <span className={cn("text-xs px-2 py-0.5 rounded-full font-mono shrink-0", STATUS_STYLES[analysis.status] ?? "text-gray-400 bg-gray-800")}>
        {analysis.status}
      </span>

      {/* ID + date */}
      <div className="flex-1 min-w-0">
        <div className="text-xs font-mono text-gray-400 truncate">{analysis.analysis_id}</div>
        <div className="text-xs text-gray-600 mt-0.5">
          {new Date(analysis.created_at).toLocaleString()}
        </div>
      </div>

      {/* Progress or stage */}
      {analysis.status === "processing" && analysis.stage && (
        <div className="hidden sm:flex items-center gap-2 shrink-0">
          <div className="w-24 h-1 bg-gray-800 rounded-full overflow-hidden">
            <div
              className="h-1 bg-brand-500 rounded-full transition-all"
              style={{ width: `${analysis.stage_progress}%` }}
            />
          </div>
          <span className="text-xs text-gray-500">
            {STAGE_LABELS[analysis.stage] ?? analysis.stage}
          </span>
        </div>
      )}

      {/* Actions */}
      <div className="shrink-0">
        {isComplete ? (
          <Link
            href={`/analyze/${analysis.analysis_id}/report`}
            className="text-xs text-brand-400 hover:text-brand-300 font-medium transition-colors"
          >
            View report →
          </Link>
        ) : isFailed ? (
          <span className="text-xs text-red-500">Failed</span>
        ) : (
          <Link
            href={`/analyze/${analysis.analysis_id}`}
            className="text-xs text-gray-500 hover:text-white transition-colors"
          >
            Track →
          </Link>
        )}
      </div>
    </div>
  );
}
