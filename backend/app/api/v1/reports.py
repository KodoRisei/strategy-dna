import uuid

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.dependencies import ReportRepo

router = APIRouter(prefix="/v1/reports", tags=["reports"])


class ReportResponse(BaseModel):
    report_id: str
    analysis_id: str
    strategy_classification: dict | None
    risk_profile: dict | None
    fraud_signals: list | None
    reconstructed_series: list | None
    overall_confidence: float | None
    ai_explanation: str | None
    model_version: str
    created_at: str


@router.get("/{analysis_id}", response_model=ReportResponse)
async def get_report(analysis_id: str, report_repo: ReportRepo) -> ReportResponse:
    report = await report_repo.get_by_analysis_id(uuid.UUID(analysis_id))
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found for this analysis")

    return ReportResponse(
        report_id=str(report.id),
        analysis_id=str(report.analysis_id),
        strategy_classification=report.strategy_classification,
        risk_profile=report.risk_profile,
        fraud_signals=report.fraud_signals,
        reconstructed_series=report.reconstructed_series,
        overall_confidence=report.overall_confidence,
        ai_explanation=report.ai_explanation,
        model_version=report.model_version,
        created_at=report.created_at.isoformat(),
    )
