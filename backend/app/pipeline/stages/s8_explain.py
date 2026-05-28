"""
Stage 8 — AI Explanation.

Calls Claude API to generate a human-readable forensic report narrative.
Skipped if ENABLE_AI_EXPLANATION=false or ANTHROPIC_API_KEY is not set.
"""
import structlog

from app.config import get_settings
from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)


class ExplainStage:
    name = "s8_explain"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        settings = get_settings()

        if not settings.ENABLE_AI_EXPLANATION:
            ctx.ai_explanation = None
            return ctx

        if not settings.ANTHROPIC_API_KEY or settings.ANTHROPIC_API_KEY.startswith("sk-ant-..."):
            ctx.ai_explanation = (
                "_AI explanation unavailable: ANTHROPIC_API_KEY not configured._"
            )
            return ctx

        try:
            from app.infrastructure.ai.claude_client import get_claude_client
            client = get_claude_client()

            ctx.ai_explanation = await client.generate_forensic_explanation(
                strategy_classification=ctx.strategy_classification,
                risk_profile=_extract_risk_dict(ctx.computed_metrics),
                fraud_signals=ctx.fraud_signals,
                overall_confidence=ctx.overall_confidence,
                similar_strategies=None,  # Phase 4: pass k-NN results here
            )

            logger.info("explanation_generated", analysis_id=str(ctx.analysis_id))
        except Exception as exc:
            ctx.errors["s8_explain"] = str(exc)
            ctx.ai_explanation = f"_AI explanation generation failed: {exc}_"
            logger.error("explain_error", error=str(exc), analysis_id=str(ctx.analysis_id))

        return ctx


def _extract_risk_dict(metrics: dict) -> dict:
    keys = [
        "sharpe_ratio", "sortino_ratio", "calmar_ratio", "max_drawdown",
        "cagr", "annualized_vol", "smoothness_score",
    ]
    return {k: metrics.get(k) for k in keys if metrics.get(k) is not None}
