from dataclasses import dataclass, field
from enum import StrEnum


class AnomalyType(StrEnum):
    UNREALISTIC_SMOOTHNESS = "unrealistic_smoothness"
    HIDDEN_MARTINGALE = "hidden_martingale"
    SURVIVORSHIP_BIAS = "survivorship_bias"
    MANIPULATED_BACKTEST = "manipulated_backtest"
    OVERFITTING = "overfitting"
    IMPOSSIBLE_SHARPE = "impossible_sharpe"
    GEOMETRIC_LOT_PROGRESSION = "geometric_lot_progression"
    SUSPICIOUSLY_ROUND_METRICS = "suspiciously_round_metrics"
    ZERO_DRAWDOWN_STREAK = "zero_drawdown_streak"


class SignalSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class FraudSignal:
    anomaly_type: AnomalyType
    severity: SignalSeverity
    description: str
    evidence: str
    confidence: float  # 0.0 – 1.0
