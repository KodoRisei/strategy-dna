from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.models.strategy_type import StrategyType, RiskTier
from app.domain.models.fraud_signal import FraudSignal


@dataclass
class StrategyClassification:
    top_strategy: StrategyType
    probabilities: dict[str, float]  # StrategyType -> probability
    confidence: float  # 0.0 – 1.0


@dataclass
class RiskProfile:
    sharpe_ratio: float | None
    sortino_ratio: float | None
    calmar_ratio: float | None
    max_drawdown: float | None  # as fraction, e.g. -0.15
    cagr: float | None
    annualized_volatility: float | None
    leverage_estimate: float | None
    risk_tier: RiskTier


@dataclass
class EquityPoint:
    timestamp: str  # ISO-8601 or relative index
    equity: float
    confidence: float  # per-point reconstruction confidence


@dataclass
class Report:
    id: UUID
    analysis_id: UUID
    strategy_classification: StrategyClassification
    risk_profile: RiskProfile
    fraud_signals: list[FraudSignal]
    reconstructed_series: list[EquityPoint]
    feature_vector: list[float]  # 256-d raw feature array
    overall_confidence: float  # 0.0 – 1.0
    ai_explanation: str | None
    model_version: str
    created_at: datetime
