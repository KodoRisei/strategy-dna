import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import AnalysisModel, PipelineStageLogModel


class AnalysisRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, user_id: uuid.UUID) -> AnalysisModel:
        analysis = AnalysisModel(user_id=user_id)
        self._session.add(analysis)
        await self._session.commit()
        await self._session.refresh(analysis)
        return analysis

    async def get(self, analysis_id: uuid.UUID) -> AnalysisModel | None:
        result = await self._session.execute(
            select(AnalysisModel).where(AnalysisModel.id == analysis_id)
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: uuid.UUID, limit: int = 50) -> list[AnalysisModel]:
        result = await self._session.execute(
            select(AnalysisModel)
            .where(AnalysisModel.user_id == user_id)
            .order_by(AnalysisModel.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update_status(
        self,
        analysis_id: uuid.UUID,
        status: str,
        stage: str | None = None,
        stage_progress: int | None = None,
        error_message: str | None = None,
    ) -> None:
        values: dict = {"status": status}
        if stage is not None:
            values["stage"] = stage
        if stage_progress is not None:
            values["stage_progress"] = stage_progress
        if error_message is not None:
            values["error_message"] = error_message
        if status == "completed":
            values["completed_at"] = datetime.now(timezone.utc)

        await self._session.execute(
            update(AnalysisModel).where(AnalysisModel.id == analysis_id).values(**values)
        )
        await self._session.commit()

    async def get_recent_stage_logs(
        self, analysis_id: uuid.UUID, limit: int = 20
    ) -> list[PipelineStageLogModel]:
        result = await self._session.execute(
            select(PipelineStageLogModel)
            .where(PipelineStageLogModel.analysis_id == analysis_id)
            .order_by(PipelineStageLogModel.started_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
