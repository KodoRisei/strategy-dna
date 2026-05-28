"""
Stage 4 — Feature Engineering.

Computes a 256-dimensional feature vector from the reconstructed time series.
Includes statistical, risk, behavioral, and shape-based features.
"""
import structlog

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)


class FeatureEngStage:
    name = "s4_feature_eng"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.reconstructed_series:
            ctx.feature_vector = [0.0] * 256
            ctx.computed_metrics = {"error": "no_series_data"}
            return ctx

        try:
            import numpy as np

            equity = np.array([p["equity"] for p in ctx.reconstructed_series], dtype=float)

            from app.pipeline.ml.feature_extractors.curve_features import extract_curve_features
            from app.pipeline.ml.feature_extractors.behavioral_features import (
                extract_behavioral_features,
            )

            curve_feats = extract_curve_features(equity)
            behavioral_feats = extract_behavioral_features(equity)

            all_feats = {**curve_feats, **behavioral_feats}
            ctx.computed_metrics = all_feats

            # Assemble into fixed-length 256-d vector
            ctx.feature_vector = _to_fixed_vector(all_feats)

            logger.info(
                "feature_eng_complete",
                feature_dim=len(ctx.feature_vector),
                analysis_id=str(ctx.analysis_id),
            )
        except Exception as exc:
            ctx.errors["s4_feature_eng"] = str(exc)
            ctx.feature_vector = [0.0] * 256
            logger.error("feature_eng_error", error=str(exc), analysis_id=str(ctx.analysis_id))

        return ctx


def _to_fixed_vector(metrics: dict) -> list[float]:
    """Serialize metrics dict into a stable 256-d float vector."""
    import numpy as np

    KEYS_ORDER = [
        "returns_mean", "returns_std", "returns_skew", "returns_kurt",
        "sharpe_ratio", "sortino_ratio", "calmar_ratio",
        "max_drawdown", "max_drawdown_duration", "avg_drawdown",
        "cagr", "annualized_vol", "total_return",
        "smoothness_score", "autocorr_lag1", "autocorr_lag5",
        "positive_return_ratio", "gain_loss_ratio",
        "streak_max_win", "streak_max_loss", "streak_avg_win", "streak_avg_loss",
        "equity_entropy", "equity_hurst",
        "recovery_speed_mean", "recovery_speed_std",
        "drawdown_convexity", "tail_ratio",
        "rolling_sharpe_std", "rolling_vol_std",
        "equity_r_squared",
    ]

    vec = []
    for key in KEYS_ORDER:
        val = metrics.get(key, 0.0)
        vec.append(float(val) if val is not None and not np.isnan(float(val)) else 0.0)

    # Pad to 256 dimensions with zeros
    while len(vec) < 256:
        vec.append(0.0)

    return vec[:256]
