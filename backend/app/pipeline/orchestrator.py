import time
import uuid
from datetime import datetime, timezone

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import PipelineStageLogModel
from app.infrastructure.metrics import (
    active_workers,
    analyses_completed,
    analyses_failed,
    pipeline_stage_duration,
)
from app.pipeline.base import PipelineContext, PipelineStage

logger = structlog.get_logger(__name__)

STAGE_WEIGHTS = {
    "s1_ingest": 10,
    "s2_cv_extract": 20,
    "s3_ts_reconstruct": 35,
    "s4_feature_eng": 50,
    "s5_classify": 65,
    "s6_anomaly": 75,
    "s7_embed": 85,
    "s8_explain": 92,
    "s9_report": 100,
}


class PipelineOrchestrator:
    def __init__(self, session: AsyncSession, stages: list[PipelineStage]) -> None:
        self._session = session
        self._stages = stages

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        active_workers.inc()
        try:
            for stage in self._stages:
                stage_log = await self._start_stage_log(ctx.analysis_id, stage.name)
                t0 = time.perf_counter()
                try:
                    ctx = await stage.run(ctx)
                    duration = time.perf_counter() - t0
                    pipeline_stage_duration.labels(stage=stage.name).observe(duration)
                    await self._complete_stage_log(stage_log, ctx)
                    await self._update_analysis_progress(ctx.analysis_id, stage.name)
                    logger.info(
                        "stage_completed",
                        stage=stage.name,
                        analysis_id=str(ctx.analysis_id),
                        duration_s=round(duration, 3),
                    )
                except Exception as exc:
                    duration = time.perf_counter() - t0
                    pipeline_stage_duration.labels(stage=stage.name).observe(duration)
                    error_msg = f"{type(exc).__name__}: {exc}"
                    ctx.errors[stage.name] = error_msg
                    await self._fail_stage_log(stage_log, error_msg)
                    logger.warning(
                        "stage_failed",
                        stage=stage.name,
                        analysis_id=str(ctx.analysis_id),
                        error=error_msg,
                    )
                    # Continue with remaining stages on degraded data (partial failure)

            if ctx.errors:
                analyses_failed.inc()
            else:
                analyses_completed.inc()
        finally:
            active_workers.dec()

        return ctx

    async def _start_stage_log(
        self, analysis_id: uuid.UUID, stage_name: str
    ) -> PipelineStageLogModel:
        log = PipelineStageLogModel(
            analysis_id=analysis_id,
            stage_name=stage_name,
            status="running",
        )
        self._session.add(log)
        await self._session.commit()
        await self._session.refresh(log)
        return log

    async def _complete_stage_log(
        self, log: PipelineStageLogModel, ctx: PipelineContext
    ) -> None:
        log.status = "completed"
        log.completed_at = datetime.now(timezone.utc)
        log.output_json = _safe_stage_summary(ctx)
        await self._session.commit()

    async def _fail_stage_log(self, log: PipelineStageLogModel, error: str) -> None:
        log.status = "failed"
        log.completed_at = datetime.now(timezone.utc)
        log.error = error
        await self._session.commit()

    async def _update_analysis_progress(self, analysis_id: uuid.UUID, stage_name: str) -> None:
        from sqlalchemy import update
        from app.infrastructure.database.models import AnalysisModel

        progress = STAGE_WEIGHTS.get(stage_name, 0)
        await self._session.execute(
            update(AnalysisModel)
            .where(AnalysisModel.id == analysis_id)
            .values(stage=stage_name, stage_progress=progress)
        )
        await self._session.commit()


def _safe_stage_summary(ctx: PipelineContext) -> dict:
    return {
        "has_series": len(ctx.reconstructed_series) > 0,
        "series_points": len(ctx.reconstructed_series),
        "feature_dim": len(ctx.feature_vector),
        "top_strategy": ctx.strategy_classification.get("top_strategy"),
        "classification_confidence": ctx.classification_confidence,
        "fraud_signal_count": len(ctx.fraud_signals),
        "overall_confidence": ctx.overall_confidence,
        "errors": ctx.errors,
    }
