import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import ReportModel


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        analysis_id: uuid.UUID,
        strategy_classification: dict,
        risk_profile: dict,
        fraud_signals: list,
        reconstructed_series: list,
        feature_vector: list,
        overall_confidence: float,
        ai_explanation: str | None,
        model_version: str,
    ) -> ReportModel:
        report = ReportModel(
            analysis_id=analysis_id,
            strategy_classification=strategy_classification,
            risk_profile=risk_profile,
            fraud_signals=fraud_signals,
            reconstructed_series=reconstructed_series,
            feature_vector=feature_vector,
            overall_confidence=overall_confidence,
            ai_explanation=ai_explanation,
            model_version=model_version,
        )
        self._session.add(report)
        await self._session.commit()
        await self._session.refresh(report)
        return report

    async def get_by_analysis_id(self, analysis_id: uuid.UUID) -> ReportModel | None:
        result = await self._session.execute(
            select(ReportModel).where(ReportModel.analysis_id == analysis_id)
        )
        return result.scalar_one_or_none()

    async def get(self, report_id: uuid.UUID) -> ReportModel | None:
        result = await self._session.execute(
            select(ReportModel).where(ReportModel.id == report_id)
        )
        return result.scalar_one_or_none()
