import structlog

logger = structlog.get_logger(__name__)


async def run_pipeline(ctx: dict, analysis_id: str) -> None:
    """ARQ task: run the full analysis pipeline for a given analysis ID."""
    from app.infrastructure.database.session import get_session_factory
    from app.domain.services.analysis_service import AnalysisService

    logger.info("pipeline_task_started", analysis_id=analysis_id)
    factory = get_session_factory()
    async with factory() as session:
        service = AnalysisService(session)
        await service.execute(analysis_id)
    logger.info("pipeline_task_completed", analysis_id=analysis_id)
