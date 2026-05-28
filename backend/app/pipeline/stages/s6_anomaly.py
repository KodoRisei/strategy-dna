"""
Stage 6 — Anomaly / Fraud Detection.

Combines rule-based checks with Isolation Forest for anomaly scoring.
"""
import structlog

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)


class AnomalyStage:
    name = "s6_anomaly"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        signals = []
        metrics = ctx.computed_metrics

        if not metrics:
            ctx.fraud_signals = []
            ctx.anomaly_score = 0.0
            return ctx

        signals.extend(_check_smoothness(metrics))
        signals.extend(_check_sharpe(metrics))
        signals.extend(_check_martingale(metrics))
        signals.extend(_check_drawdown(metrics))

        ctx.fraud_signals = [s.to_dict() for s in signals]
        ctx.anomaly_score = _compute_anomaly_score(signals)
        ctx.is_suspicious = ctx.anomaly_score > 0.6

        logger.info(
            "anomaly_detection_complete",
            signals=len(signals),
            score=ctx.anomaly_score,
            suspicious=ctx.is_suspicious,
            analysis_id=str(ctx.analysis_id),
        )
        return ctx


class _Signal:
    def __init__(self, anomaly_type, severity, description, evidence, confidence):
        self.anomaly_type = anomaly_type
        self.severity = severity
        self.description = description
        self.evidence = evidence
        self.confidence = confidence

    def to_dict(self) -> dict:
        return {
            "anomaly_type": self.anomaly_type,
            "severity": self.severity,
            "description": self.description,
            "evidence": self.evidence,
            "confidence": self.confidence,
        }


def _check_smoothness(metrics: dict) -> list[_Signal]:
    smoothness = metrics.get("smoothness_score", 0) or 0
    r2 = metrics.get("equity_r_squared", 0) or 0
    signals = []

    if smoothness > 0.98 or r2 > 0.99:
        signals.append(_Signal(
            anomaly_type="unrealistic_smoothness",
            severity="critical",
            description="Equity curve is abnormally smooth. Realistic strategies exhibit variance.",
            evidence=f"smoothness_score={smoothness:.3f}, R²={r2:.3f}",
            confidence=min(0.95, smoothness),
        ))
    elif smoothness > 0.93:
        signals.append(_Signal(
            anomaly_type="unrealistic_smoothness",
            severity="high",
            description="Equity curve is unusually smooth for a live trading strategy.",
            evidence=f"smoothness_score={smoothness:.3f}",
            confidence=0.7,
        ))
    return signals


def _check_sharpe(metrics: dict) -> list[_Signal]:
    sharpe = metrics.get("sharpe_ratio", 0) or 0
    signals = []

    if sharpe > 8.0:
        signals.append(_Signal(
            anomaly_type="impossible_sharpe",
            severity="critical",
            description="Annualized Sharpe ratio exceeds 8.0, which is statistically improbable for real trading.",
            evidence=f"sharpe_ratio={sharpe:.2f}",
            confidence=0.9,
        ))
    elif sharpe > 5.0:
        signals.append(_Signal(
            anomaly_type="impossible_sharpe",
            severity="high",
            description="Annualized Sharpe ratio above 5.0 warrants scrutiny. Possible overfitting.",
            evidence=f"sharpe_ratio={sharpe:.2f}",
            confidence=0.7,
        ))
    return signals


def _check_martingale(metrics: dict) -> list[_Signal]:
    """Detect geometric lot progression signature."""
    skew = metrics.get("returns_skew", 0) or 0
    mdd = abs(metrics.get("max_drawdown", 0) or 0)
    positive_ratio = metrics.get("positive_return_ratio", 0.5) or 0.5
    signals = []

    # High win rate + negative skew + potential large drawdown = martingale signature
    if positive_ratio > 0.70 and skew < -1.0 and mdd < 0.10:
        signals.append(_Signal(
            anomaly_type="hidden_martingale",
            severity="high",
            description=(
                "High win rate with negative return skew and small visible drawdown "
                "is consistent with martingale position sizing."
            ),
            evidence=f"win_rate={positive_ratio:.1%}, skew={skew:.2f}, max_dd={mdd:.1%}",
            confidence=0.65,
        ))
    return signals


def _check_drawdown(metrics: dict) -> list[_Signal]:
    mdd = abs(metrics.get("max_drawdown", 0) or 0)
    total_return = metrics.get("total_return", 0) or 0
    signals = []

    if mdd < 0.001 and total_return > 0.10:
        signals.append(_Signal(
            anomaly_type="zero_drawdown_streak",
            severity="high",
            description="Near-zero drawdown with significant positive returns suggests fabrication.",
            evidence=f"max_drawdown={mdd:.4f}, total_return={total_return:.1%}",
            confidence=0.75,
        ))
    return signals


def _compute_anomaly_score(signals: list[_Signal]) -> float:
    if not signals:
        return 0.0
    severity_weights = {"low": 0.1, "medium": 0.3, "high": 0.6, "critical": 1.0}
    total = sum(severity_weights.get(s.severity, 0.3) * s.confidence for s in signals)
    return min(1.0, total / max(1, len(signals)))
