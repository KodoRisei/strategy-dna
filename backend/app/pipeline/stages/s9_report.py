"""
Stage 9 — Report Assembly.

Persists the final Report and StrategyFingerprint records.
Updates Analysis.status to 'completed'.
"""
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)


class ReportStage:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    name = "s9_report"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        try:
            from app.infrastructure.database.repositories.report_repo import ReportRepository
            from app.infrastructure.database.repositories.fingerprint_repo import (
                FingerprintRepository,
            )
            from app.infrastructure.database.repositories.analysis_repo import AnalysisRepository

            report_repo = ReportRepository(self._session)
            fp_repo = FingerprintRepository(self._session)
            analysis_repo = AnalysisRepository(self._session)

            # Compute overall confidence from reconstruction + classification
            ctx.overall_confidence = _compute_overall_confidence(ctx)

            risk_profile = _build_risk_profile(ctx.computed_metrics)
            top_strategy = ctx.strategy_classification.get("top_strategy", "unknown")

            report = await report_repo.create(
                analysis_id=ctx.analysis_id,
                strategy_classification=ctx.strategy_classification,
                risk_profile=risk_profile,
                fraud_signals=ctx.fraud_signals,
                reconstructed_series=ctx.reconstructed_series[:1000],  # cap JSONB size
                feature_vector=ctx.feature_vector,
                overall_confidence=ctx.overall_confidence,
                ai_explanation=ctx.ai_explanation,
                model_version="0.1.0",
            )

            # Store embedding in pgvector
            if ctx.embedding and any(v != 0.0 for v in ctx.embedding):
                risk_tier = _estimate_risk_tier(ctx.computed_metrics)
                await fp_repo.create(
                    report_id=report.id,
                    strategy_type=top_strategy,
                    risk_tier=risk_tier,
                    embedding=ctx.embedding,
                )

            # Mark analysis as completed
            await analysis_repo.update_status(
                ctx.analysis_id, status="completed", stage="s9_report", stage_progress=100
            )

            logger.info(
                "report_assembled",
                report_id=str(report.id),
                analysis_id=str(ctx.analysis_id),
                top_strategy=top_strategy,
                confidence=ctx.overall_confidence,
            )
        except Exception as exc:
            ctx.errors["s9_report"] = str(exc)
            logger.error("report_assembly_error", error=str(exc), analysis_id=str(ctx.analysis_id))

        return ctx


def _compute_overall_confidence(ctx: PipelineContext) -> float:
    weights = {
        "reconstruction": (ctx.reconstruction_confidence, 0.3),
        "classification": (ctx.classification_confidence, 0.5),
        "data_quality": (1.0 - (len(ctx.errors) * 0.2), 0.2),
    }
    total = sum(v * w for v, w in weights.values())
    return round(max(0.0, min(1.0, total)), 4)


def _build_risk_profile(metrics: dict) -> dict:
    return {
        "sharpe_ratio": metrics.get("sharpe_ratio"),
        "sortino_ratio": metrics.get("sortino_ratio"),
        "calmar_ratio": metrics.get("calmar_ratio"),
        "max_drawdown": metrics.get("max_drawdown"),
        "cagr": metrics.get("cagr"),
        "annualized_volatility": metrics.get("annualized_vol"),
        "risk_tier": _estimate_risk_tier(metrics),
    }


def _estimate_risk_tier(metrics: dict) -> str:
    mdd = abs(metrics.get("max_drawdown", 0) or 0)
    if mdd >= 0.5:
        return "extreme"
    if mdd >= 0.25:
        return "high"
    if mdd >= 0.10:
        return "medium"
    return "low"
