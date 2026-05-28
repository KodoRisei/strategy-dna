import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import ArtifactModel


class ArtifactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        analysis_id: uuid.UUID,
        file_type: str,
        original_filename: str,
        storage_key: str,
        file_size_bytes: int,
        mime_type: str,
    ) -> ArtifactModel:
        artifact = ArtifactModel(
            analysis_id=analysis_id,
            file_type=file_type,
            original_filename=original_filename,
            storage_key=storage_key,
            file_size_bytes=file_size_bytes,
            mime_type=mime_type,
            upload_status="completed",
        )
        self._session.add(artifact)
        await self._session.commit()
        await self._session.refresh(artifact)
        return artifact

    async def get(self, artifact_id: uuid.UUID) -> ArtifactModel | None:
        result = await self._session.execute(
            select(ArtifactModel).where(ArtifactModel.id == artifact_id)
        )
        return result.scalar_one_or_none()

    async def list_for_analysis(self, analysis_id: uuid.UUID) -> list[ArtifactModel]:
        result = await self._session.execute(
            select(ArtifactModel)
            .where(ArtifactModel.analysis_id == analysis_id)
            .order_by(ArtifactModel.created_at)
        )
        return list(result.scalars().all())
