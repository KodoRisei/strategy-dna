"""
Stage 5 — Strategy Classification.

Runs the feature vector through the strategy classifier.
Phase 1: Returns stub uniform distribution.
Phase 3: Loads trained model from ml/registry.py.
"""
import structlog

from app.infrastructure.metrics import classification_predictions
from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)

STRATEGY_TYPES = [
    "trend_following", "mean_reversion", "martingale", "grid",
    "scalping", "statistical_arbitrage", "breakout", "momentum",
    "volatility_harvesting", "unknown",
]


class ClassifyStage:
    name = "s5_classify"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.feature_vector or all(v == 0.0 for v in ctx.feature_vector):
            ctx.strategy_classification = _uniform_distribution()
            ctx.classification_confidence = 0.1
            return ctx

        try:
            from app.pipeline.ml.registry import get_model_registry
            registry = get_model_registry()
            classifier = registry.get_classifier()

            if classifier is not None:
                le = registry.get_label_encoder()
                probs = classifier.predict_proba([ctx.feature_vector])[0]
                if le is not None:
                    class_names = list(le.classes_)
                else:
                    class_names = STRATEGY_TYPES[:len(probs)]
                probabilities = dict(zip(class_names, probs.tolist()))
            else:
                # Heuristic fallback when no model is trained yet
                probabilities = _heuristic_classify(ctx.computed_metrics)

            top_strategy = max(probabilities, key=probabilities.get)  # type: ignore[arg-type]
            confidence = probabilities[top_strategy]

            ctx.strategy_classification = {
                "top_strategy": top_strategy,
                "probabilities": probabilities,
                "confidence": confidence,
            }
            ctx.classification_confidence = confidence
            classification_predictions.labels(strategy_type=top_strategy).inc()

            logger.info(
                "classification_complete",
                top_strategy=top_strategy,
                confidence=confidence,
                analysis_id=str(ctx.analysis_id),
            )
        except Exception as exc:
            ctx.errors["s5_classify"] = str(exc)
            ctx.strategy_classification = _uniform_distribution()
            ctx.classification_confidence = 0.1

        return ctx


def _uniform_distribution() -> dict:
    n = len(STRATEGY_TYPES)
    probs = {s: round(1.0 / n, 4) for s in STRATEGY_TYPES}
    return {
        "top_strategy": "unknown",
        "probabilities": probs,
        "confidence": round(1.0 / n, 4),
    }


def _heuristic_classify(metrics: dict) -> dict:
    """Rule-based heuristic classification when no trained model is available."""
    import numpy as np

    scores = {s: 0.05 for s in STRATEGY_TYPES}

    sharpe = metrics.get("sharpe_ratio", 0) or 0
    smoothness = metrics.get("smoothness_score", 0) or 0
    mdd = abs(metrics.get("max_drawdown", 0) or 0)
    skew = metrics.get("returns_skew", 0) or 0
    autocorr = metrics.get("autocorr_lag1", 0) or 0

    # Smooth + positive sharpe → trend following or mean reversion
    if smoothness > 0.7 and sharpe > 1.0:
        scores["trend_following"] += 0.3
        scores["mean_reversion"] += 0.2

    # Very smooth + low drawdown → suspicious / grid
    if smoothness > 0.9 and mdd < 0.05:
        scores["grid"] += 0.25
        scores["martingale"] += 0.2

    # Negative skew + high sharpe → mean reversion or martingale
    if skew < -0.5 and sharpe > 1.5:
        scores["mean_reversion"] += 0.2
        scores["martingale"] += 0.15

    # Positive autocorrelation → trend following
    if autocorr > 0.1:
        scores["trend_following"] += 0.2
        scores["momentum"] += 0.15

    # Normalize to probabilities
    total = sum(scores.values())
    return {k: round(v / total, 4) for k, v in scores.items()}
