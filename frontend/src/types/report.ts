export type StrategyType =
  | "trend_following"
  | "mean_reversion"
  | "martingale"
  | "grid"
  | "scalping"
  | "statistical_arbitrage"
  | "breakout"
  | "momentum"
  | "volatility_harvesting"
  | "unknown";

export type RiskTier = "low" | "medium" | "high" | "extreme";
export type SignalSeverity = "low" | "medium" | "high" | "critical";

export interface StrategyClassification {
  top_strategy: StrategyType;
  probabilities: Record<string, number>;
  confidence: number;
}

export interface RiskProfile {
  sharpe_ratio: number | null;
  sortino_ratio: number | null;
  calmar_ratio: number | null;
  max_drawdown: number | null;
  cagr: number | null;
  annualized_volatility: number | null;
  risk_tier: RiskTier;
}

export interface FraudSignal {
  anomaly_type: string;
  severity: SignalSeverity;
  description: string;
  evidence: string;
  confidence: number;
}

export interface EquityPoint {
  timestamp: string;
  equity: number;
  confidence: number;
}

export interface Report {
  report_id: string;
  analysis_id: string;
  strategy_classification: StrategyClassification | null;
  risk_profile: RiskProfile | null;
  fraud_signals: FraudSignal[] | null;
  reconstructed_series: EquityPoint[] | null;
  overall_confidence: number | null;
  ai_explanation: string | null;
  model_version: string;
  created_at: string;
}

export const STRATEGY_LABELS: Record<string, string> = {
  trend_following: "Trend Following",
  mean_reversion: "Mean Reversion",
  martingale: "Martingale",
  grid: "Grid Trading",
  scalping: "Scalping",
  statistical_arbitrage: "Statistical Arbitrage",
  breakout: "Breakout",
  momentum: "Momentum",
  volatility_harvesting: "Volatility Harvesting",
  unknown: "Unknown",
};

export const SEVERITY_COLORS: Record<SignalSeverity, string> = {
  low: "text-yellow-600 bg-yellow-50 border-yellow-200",
  medium: "text-orange-600 bg-orange-50 border-orange-200",
  high: "text-red-600 bg-red-50 border-red-200",
  critical: "text-red-800 bg-red-100 border-red-400",
};

export const RISK_TIER_COLORS: Record<RiskTier, string> = {
  low: "text-green-700",
  medium: "text-yellow-700",
  high: "text-orange-700",
  extreme: "text-red-700",
};
