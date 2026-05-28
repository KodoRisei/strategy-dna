"""Orchestrates the full analysis pipeline for a given analysis ID."""
import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.pipeline.base import PipelineContext
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.stages.s1_ingest import IngestStage
from app.pipeline.stages.s2_cv_extract import CVExtractStage
from app.pipeline.stages.s3_ts_reconstruct import TSReconstructStage
from app.pipeline.stages.s4_feature_eng import FeatureEngStage
from app.pipeline.stages.s5_classify import ClassifyStage
from app.pipeline.stages.s6_anomaly import AnomalyStage
from app.pipeline.stages.s7_embed import EmbedStage
from app.pipeline.stages.s8_explain import ExplainStage
from app.pipeline.stages.s9_report import ReportStage

logger = structlog.get_logger(__name__)


class AnalysisService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def execute(self, analysis_id: str) -> None:
        analysis_uuid = uuid.UUID(analysis_id)

        from app.infrastructure.database.repositories.analysis_repo import AnalysisRepository
        from app.infrastructure.database.repositories.artifact_repo import ArtifactRepository

        analysis_repo = AnalysisRepository(self._session)
        artifact_repo = ArtifactRepository(self._session)

        analysis = await analysis_repo.get(analysis_uuid)
        if analysis is None:
            raise ValueError(f"Analysis {analysis_id} not found")

        artifacts = await artifact_repo.list_for_analysis(analysis_uuid)
        if not artifacts:
            raise ValueError(f"No artifacts found for analysis {analysis_id}")

        ctx = PipelineContext(
            analysis_id=analysis_uuid,
            artifact_paths=[a.storage_key for a in artifacts],
            artifact_types=[a.file_type for a in artifacts],
        )

        stages = [
            IngestStage(),
            CVExtractStage(),
            TSReconstructStage(),
            FeatureEngStage(),
            ClassifyStage(),
            AnomalyStage(),
            EmbedStage(),
            ExplainStage(),
            ReportStage(self._session),
        ]

        await analysis_repo.update_status(analysis_uuid, status="processing", stage="s1_ingest")

        orchestrator = PipelineOrchestrator(self._session, stages)
        await orchestrator.run(ctx)

        logger.info("analysis_service_complete", analysis_id=analysis_id)
