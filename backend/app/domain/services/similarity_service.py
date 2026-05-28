import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.repositories.fingerprint_repo import FingerprintRepository
from app.infrastructure.database.repositories.report_repo import ReportRepository


class SimilarityService:
    def __init__(self, session: AsyncSession) -> None:
        self._fp_repo = FingerprintRepository(session)
        self._report_repo = ReportRepository(session)

    async def find_similar(
        self, analysis_id: uuid.UUID, k: int = 5
    ) -> list[dict]:
        report = await self._report_repo.get_by_analysis_id(analysis_id)
        if report is None:
            return []

        fingerprint = await self._fp_repo.get_by_report(report.id)
        if fingerprint is None or fingerprint.embedding is None:
            return []

        similar = await self._fp_repo.find_similar(
            embedding=fingerprint.embedding,
            k=k + 1,  # +1 to exclude self
            exclude_report_id=report.id,
        )

        results = []
        for fp, distance in similar[:k]:
            similar_report = await self._report_repo.get(fp.report_id)
            results.append({
                "fingerprint_id": str(fp.id),
                "strategy_type": fp.strategy_type,
                "risk_tier": fp.risk_tier,
                "is_verified": fp.is_verified,
                "similarity": round(1.0 - distance, 4),
                "top_strategy": (
                    similar_report.strategy_classification.get("top_strategy")
                    if similar_report and similar_report.strategy_classification
                    else fp.strategy_type
                ),
                "overall_confidence": (
                    similar_report.overall_confidence
                    if similar_report
                    else None
                ),
            })

        return results
