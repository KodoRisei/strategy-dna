import uuid

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import StrategyFingerprintModel


class FingerprintRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        report_id: uuid.UUID,
        strategy_type: str,
        risk_tier: str,
        embedding: list[float],
        is_verified: bool = False,
        metadata: dict | None = None,
    ) -> StrategyFingerprintModel:
        fingerprint = StrategyFingerprintModel(
            report_id=report_id,
            strategy_type=strategy_type,
            risk_tier=risk_tier,
            embedding=embedding,
            is_verified=is_verified,
            metadata_json=metadata or {},
        )
        self._session.add(fingerprint)
        await self._session.commit()
        await self._session.refresh(fingerprint)
        return fingerprint

    async def find_similar(
        self,
        embedding: list[float],
        k: int = 5,
        exclude_report_id: uuid.UUID | None = None,
    ) -> list[tuple[StrategyFingerprintModel, float]]:
        distance_col = StrategyFingerprintModel.embedding.cosine_distance(embedding).label("dist")
        query = (
            select(StrategyFingerprintModel, distance_col)
            .order_by(distance_col)
            .limit(k)
        )
        if exclude_report_id is not None:
            query = query.where(StrategyFingerprintModel.report_id != exclude_report_id)

        result = await self._session.execute(query)
        return [(fp, float(dist)) for fp, dist in result.all()]

    async def get_by_report(self, report_id: uuid.UUID) -> StrategyFingerprintModel | None:
        result = await self._session.execute(
            select(StrategyFingerprintModel).where(
                StrategyFingerprintModel.report_id == report_id
            )
        )
        return result.scalar_one_or_none()
