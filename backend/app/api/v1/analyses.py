import asyncio
import json
import uuid
from typing import AsyncGenerator

import structlog
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.dependencies import AnalysisRepo, DBSession, CurrentUserId

router = APIRouter(prefix="/v1/analyses", tags=["analyses"])
logger = structlog.get_logger(__name__)


class CreateAnalysisRequest(BaseModel):
    artifact_ids: list[str]


class AnalysisResponse(BaseModel):
    analysis_id: str
    status: str
    stage: str | None
    stage_progress: int
    created_at: str


class AnalysisListResponse(BaseModel):
    analyses: list[AnalysisResponse]
    total: int


@router.get("", response_model=AnalysisListResponse)
async def list_analyses(
    analysis_repo: AnalysisRepo, user_id: CurrentUserId
) -> AnalysisListResponse:
    analyses = await analysis_repo.list_for_user(user_id, limit=50)
    items = [
        AnalysisResponse(
            analysis_id=str(a.id),
            status=a.status,
            stage=a.stage,
            stage_progress=a.stage_progress,
            created_at=a.created_at.isoformat(),
        )
        for a in analyses
    ]
    return AnalysisListResponse(analyses=items, total=len(items))


@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    analysis_repo: AnalysisRepo,
    user_id: CurrentUserId,
) -> AnalysisResponse:
    """Create a new analysis record. Upload artifacts, then call /start to run the pipeline."""
    analysis = await analysis_repo.create(user_id=user_id)
    from app.infrastructure.metrics import analyses_total
    analyses_total.inc()
    logger.info("analysis_created", analysis_id=str(analysis.id))

    return AnalysisResponse(
        analysis_id=str(analysis.id),
        status=analysis.status,
        stage=analysis.stage,
        stage_progress=analysis.stage_progress,
        created_at=analysis.created_at.isoformat(),
    )


@router.post("/{analysis_id}/start", response_model=AnalysisResponse)
async def start_analysis(analysis_id: str, analysis_repo: AnalysisRepo) -> AnalysisResponse:
    """Enqueue the analysis pipeline. Call after all artifacts have been uploaded."""
    analysis = await analysis_repo.get(uuid.UUID(analysis_id))
    if analysis is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")

    if analysis.status not in ("pending",):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Analysis is already {analysis.status}")

    from arq import create_pool
    from app.infrastructure.queue.redis_pool import get_redis_settings

    try:
        pool = await create_pool(get_redis_settings())
        await pool.enqueue_job("run_pipeline", str(analysis.id), _job_id=str(analysis.id))
        await pool.aclose()
        logger.info("pipeline_enqueued", analysis_id=analysis_id)
    except Exception as exc:
        logger.warning("queue_unavailable", error=str(exc))

    return AnalysisResponse(
        analysis_id=str(analysis.id),
        status=analysis.status,
        stage=analysis.stage,
        stage_progress=analysis.stage_progress,
        created_at=analysis.created_at.isoformat(),
    )


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(analysis_id: str, analysis_repo: AnalysisRepo) -> AnalysisResponse:
    analysis = await analysis_repo.get(uuid.UUID(analysis_id))
    if analysis is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")

    return AnalysisResponse(
        analysis_id=str(analysis.id),
        status=analysis.status,
        stage=analysis.stage,
        stage_progress=analysis.stage_progress,
        created_at=analysis.created_at.isoformat(),
    )


@router.get("/{analysis_id}/stream")
async def stream_analysis(analysis_id: str, analysis_repo: AnalysisRepo) -> EventSourceResponse:
    async def event_gen() -> AsyncGenerator[dict, None]:
        last_log_count = 0
        max_iterations = 600  # 5 minutes at 0.5s

        for _ in range(max_iterations):
            analysis = await analysis_repo.get(uuid.UUID(analysis_id))
            if analysis is None:
                yield {"event": "error", "data": json.dumps({"message": "Analysis not found"})}
                break

            logs = await analysis_repo.get_recent_stage_logs(uuid.UUID(analysis_id))
            new_logs = logs[last_log_count:]
            last_log_count = len(logs)

            for log in new_logs:
                yield {
                    "event": "stage_update",
                    "data": json.dumps({
                        "stage_name": log.stage_name,
                        "status": log.status,
                        "started_at": log.started_at.isoformat() if log.started_at else None,
                        "completed_at": log.completed_at.isoformat() if log.completed_at else None,
                        "error": log.error,
                    }),
                }

            if analysis.status in ("completed", "failed"):
                yield {
                    "event": f"analysis:{analysis.status}",
                    "data": json.dumps({"analysis_id": analysis_id, "status": analysis.status}),
                }
                break

            await asyncio.sleep(0.5)

    return EventSourceResponse(event_gen())


