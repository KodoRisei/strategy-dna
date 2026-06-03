"use client";

import { use, useMemo } from "react";
import Link from "next/link";
import {
  ComposedChart,
  Area,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { useReport } from "@/hooks/useReport";
import { useSimilar } from "@/hooks/useSimilar";
import {
  STRATEGY_LABELS,
  SEVERITY_COLORS,
  RISK_TIER_COLORS,
  type FraudSignal,
  type RiskProfile,
  type StrategyClassification,
  type EquityPoint,
} from "@/types/report";
import type { SimilarStrategyItem } from "@/types/api";
import { cn, formatPercent, formatNumber, confidenceColor, confidenceLabel } from "@/lib/utils";

export default function ReportPage({
  params,
}: {
  params: Promise<{ analysisId: string }>;
}) {
  const { analysisId } = use(params);
  const { report, isLoading, error } = useReport(analysisId);
  const { similar } = useSimilar(analysisId);

  if (isLoading) return <LoadingState />;
  if (error || !report) return <ErrorState analysisId={analysisId} />;

  const confidence = report.overall_confidence ?? 0;

  return (
    <main className="min-h-screen">
      <nav className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <Link href="/" className="font-mono font-bold text-lg text-brand-500 tracking-tight">
          StrategyDNA
        </Link>
        <div className="flex items-center gap-3">
          <span className={cn("text-xs px-2 py-1 rounded-full font-mono", confidenceColor(confidence))}>
            {confidenceLabel(confidence)} Confidence ({formatPercent(confidence)})
          </span>
          <Link href="/dashboard" className="text-gray-500 hover:text-white text-sm transition-colors">
            ← Dashboard
          </Link>
        </div>
      </nav>

      <div className="max-w-4xl mx-auto px-6 py-12 space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white mb-1">Forensic Report</h1>
          <p className="text-gray-500 text-xs font-mono">
            Analysis ID: {analysisId} · Model: {report.model_version} ·{" "}
            {new Date(report.created_at).toLocaleString()}
          </p>
        </div>

        <div className="bg-yellow-900/20 border border-yellow-700/50 rounded-lg px-4 py-3 text-yellow-300 text-xs">
          ⚠️ These outputs are probabilistic estimates based on available data. Multiple strategies
          can produce similar equity curves. Do not treat as definitive conclusions.
        </div>

        {/* Equity Curve */}
        {report.reconstructed_series && report.reconstructed_series.length > 1 && (
          <EquityCurveChart series={report.reconstructed_series} />
        )}

        {/* Strategy Classification */}
        {report.strategy_classification && (
          <StrategyCard classification={report.strategy_classification} />
        )}

        {/* Risk Profile */}
        {report.risk_profile && <RiskPanel risk={report.risk_profile} />}

        {/* Fraud Signals */}
        {report.fraud_signals && report.fraud_signals.length > 0 && (
          <FraudSignalsPanel signals={report.fraud_signals} />
        )}

        {/* AI Explanation */}
        {report.ai_explanation && <AIExplanation explanation={report.ai_explanation} />}

        {/* Similar Strategies */}
        {similar.length > 0 && <SimilarStrategies items={similar} />}
      </div>
    </main>
  );
}

// ─── Equity Curve Chart ──────────────────────────────────────────────────────

interface ChartPoint {
  label: string;
  equity: number;
  drawdownDepth: number;
}

function EquityCurveChart({ series }: { series: EquityPoint[] }) {
  const data = useMemo<ChartPoint[]>(() => {
    let runMax = -Infinity;
    return series.map((pt) => {
      runMax = Math.max(runMax, pt.equity);
      const label = formatAxisLabel(pt.timestamp);
      return { label, equity: pt.equity, drawdownDepth: runMax - pt.equity };
    });
  }, [series]);

  const allEquity = series.map((p) => p.equity);
  const minEq = Math.min(...allEquity);
  const maxEq = Math.max(...allEquity);
  const pad = (maxEq - minEq) * 0.05 || 1;
  const yMin = Math.floor(minEq - pad);
  const yMax = Math.ceil(maxEq + pad);

  // Show at most 8 ticks on X axis
  const tickInterval = Math.max(1, Math.floor(data.length / 8));

  return (
    <div className="panel p-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
        Reconstructed Equity Curve
        <span className="ml-2 text-xs font-normal text-gray-600 normal-case">
          ({series.length} points)
        </span>
      </h2>
      <ResponsiveContainer width="100%" height={220}>
        <ComposedChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fill: "#6b7280", fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            interval={tickInterval}
          />
          <YAxis
            domain={[yMin, yMax]}
            tick={{ fill: "#6b7280", fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            width={48}
            tickFormatter={(v: number) => v.toLocaleString()}
          />
          <Tooltip
            contentStyle={{
              background: "#111827",
              border: "1px solid #374151",
              borderRadius: 6,
              fontSize: 12,
              color: "#f3f4f6",
            }}
            formatter={(value: number, name: string) => {
              if (name === "drawdownDepth") return [value.toLocaleString(), "Drawdown"];
              return [value.toLocaleString(), "Equity"];
            }}
            labelStyle={{ color: "#9ca3af", marginBottom: 4 }}
          />
          {/* Transparent base — equity value stacked from 0 */}
          <Area
            type="monotone"
            dataKey="equity"
            stackId="curve"
            stroke="#6366f1"
            strokeWidth={1.5}
            fill="transparent"
            dot={false}
            activeDot={{ r: 3, fill: "#6366f1" }}
          />
          {/* Drawdown depth stacked on top of equity — red shading from equity up to running max */}
          <Area
            type="monotone"
            dataKey="drawdownDepth"
            stackId="curve"
            stroke="none"
            fill="#ef4444"
            fillOpacity={0.18}
            dot={false}
            activeDot={false}
          />
        </ComposedChart>
      </ResponsiveContainer>
      <p className="text-xs text-gray-600 mt-2">
        Red shading indicates drawdown from running peak.
      </p>
    </div>
  );
}

function formatAxisLabel(ts: string): string {
  try {
    const d = new Date(ts);
    if (isNaN(d.getTime())) return ts.slice(0, 10);
    const mo = String(d.getMonth() + 1).padStart(2, "0");
    const dy = String(d.getDate()).padStart(2, "0");
    return `${mo}/${dy}`;
  } catch {
    return ts.slice(0, 5);
  }
}

// ─── Strategy Card ───────────────────────────────────────────────────────────

function StrategyCard({ classification }: { classification: StrategyClassification }) {
  const sorted = Object.entries(classification.probabilities).sort(([, a], [, b]) => b - a);

  return (
    <div className="panel p-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
        Strategy Classification
      </h2>
      <div className="flex items-center gap-3 mb-6">
        <span className="text-xl font-bold text-white">
          {STRATEGY_LABELS[classification.top_strategy] ?? classification.top_strategy}
        </span>
        <span className={cn("text-xs px-2 py-0.5 rounded-full font-mono", confidenceColor(classification.confidence))}>
          {formatPercent(classification.confidence)}
        </span>
      </div>
      <div className="space-y-2">
        {sorted.slice(0, 6).map(([strategy, prob]) => (
          <div key={strategy} className="flex items-center gap-3">
            <span className="text-xs text-gray-500 w-40 shrink-0">
              {STRATEGY_LABELS[strategy] ?? strategy}
            </span>
            <div className="flex-1 bg-gray-800 rounded-full h-1.5">
              <div
                className={cn(
                  "h-1.5 rounded-full",
                  strategy === classification.top_strategy ? "bg-brand-500" : "bg-gray-600"
                )}
                style={{ width: `${prob * 100}%` }}
              />
            </div>
            <span className="text-xs font-mono text-gray-400 w-10 text-right">
              {formatPercent(prob)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Risk Panel ──────────────────────────────────────────────────────────────

function RiskPanel({ risk }: { risk: RiskProfile }) {
  const metrics = [
    { label: "Sharpe Ratio", value: formatNumber(risk.sharpe_ratio), note: "annualized" },
    { label: "Max Drawdown", value: formatPercent(risk.max_drawdown), note: "" },
    { label: "CAGR", value: formatPercent(risk.cagr), note: "" },
    { label: "Sortino Ratio", value: formatNumber(risk.sortino_ratio), note: "annualized" },
    { label: "Annualized Vol", value: formatPercent(risk.annualized_volatility), note: "" },
    { label: "Calmar Ratio", value: formatNumber(risk.calmar_ratio), note: "" },
  ];

  return (
    <div className="panel p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">
          Risk Profile
        </h2>
        <span className={cn("text-sm font-medium", RISK_TIER_COLORS[risk.risk_tier])}>
          {risk.risk_tier.toUpperCase()} RISK
        </span>
      </div>
      <div className="grid grid-cols-3 gap-4">
        {metrics.map((m) => (
          <div key={m.label}>
            <div className="text-xs text-gray-500 mb-1">{m.label}</div>
            <div className="metric-value text-white font-medium">{m.value}</div>
            {m.note && <div className="text-xs text-gray-600">{m.note}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Fraud Signals ───────────────────────────────────────────────────────────

function FraudSignalsPanel({ signals }: { signals: FraudSignal[] }) {
  return (
    <div className="panel p-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
        Anomaly Signals ({signals.length})
      </h2>
      <div className="space-y-3">
        {signals.map((sig, i) => (
          <div
            key={i}
            className={cn("border rounded-lg p-4", SEVERITY_COLORS[sig.severity])}
          >
            <div className="flex items-center justify-between mb-1">
              <span className="font-mono text-xs font-bold uppercase">
                {sig.anomaly_type.replace(/_/g, " ")}
              </span>
              <div className="flex items-center gap-2 text-xs">
                <span className="uppercase font-bold">{sig.severity}</span>
                <span className="opacity-70">· {formatPercent(sig.confidence)} conf.</span>
              </div>
            </div>
            <p className="text-sm">{sig.description}</p>
            <p className="text-xs opacity-70 mt-1 font-mono">{sig.evidence}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── AI Explanation ──────────────────────────────────────────────────────────

function AIExplanation({ explanation }: { explanation: string }) {
  return (
    <div className="panel p-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
        AI Forensic Interpretation
      </h2>
      <div className="prose prose-sm prose-invert max-w-none text-gray-300 text-sm leading-relaxed whitespace-pre-wrap">
        {explanation}
      </div>
    </div>
  );
}

// ─── Similar Strategies ──────────────────────────────────────────────────────

function SimilarStrategies({ items }: { items: SimilarStrategyItem[] }) {
  return (
    <div className="panel p-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
        Similar Strategies ({items.length})
      </h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {items.map((item) => (
          <SimilarCard key={item.fingerprint_id} item={item} />
        ))}
      </div>
      <p className="text-xs text-gray-600 mt-3">
        Cosine similarity against verified strategy fingerprints in database.
      </p>
    </div>
  );
}

function SimilarCard({ item }: { item: SimilarStrategyItem }) {
  const simPct = Math.round(item.similarity * 100);
  const simColor =
    item.similarity >= 0.85
      ? "text-green-400 bg-green-900/30 border-green-700/50"
      : item.similarity >= 0.7
      ? "text-yellow-400 bg-yellow-900/30 border-yellow-700/50"
      : "text-gray-400 bg-gray-800 border-gray-700";

  return (
    <div className="flex items-center justify-between border border-gray-700 rounded-lg px-4 py-3 bg-gray-900/50">
      <div className="min-w-0">
        <div className="text-sm font-medium text-white truncate">
          {STRATEGY_LABELS[item.strategy_type] ?? item.strategy_type}
        </div>
        <div className="flex items-center gap-2 mt-1">
          <span className={cn("text-xs font-mono uppercase", RISK_TIER_COLORS[item.risk_tier as keyof typeof RISK_TIER_COLORS] ?? "text-gray-500")}>
            {item.risk_tier} risk
          </span>
          {item.is_verified && (
            <span className="text-xs text-brand-400 font-mono">✓ verified</span>
          )}
          {item.overall_confidence != null && (
            <span className="text-xs text-gray-600 font-mono">
              {formatPercent(item.overall_confidence)} conf
            </span>
          )}
        </div>
      </div>
      <div className={cn("ml-3 shrink-0 text-sm font-bold font-mono px-2 py-1 rounded border", simColor)}>
        {simPct}%
      </div>
    </div>
  );
}

// ─── Loading / Error ─────────────────────────────────────────────────────────

function LoadingState() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-gray-400 text-sm">Loading report…</div>
    </div>
  );
}

function ErrorState({ analysisId }: { analysisId: string }) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-4">
      <div className="text-red-400 text-sm">Report not found or not yet ready.</div>
      <Link
        href={`/analyze/${analysisId}`}
        className="text-brand-500 hover:underline text-sm"
      >
        Back to analysis tracker
      </Link>
    </div>
  );
}
