import uuid

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.dependencies import DBSession

router = APIRouter(prefix="/v1/similar", tags=["similarity"])


class SimilarStrategyItem(BaseModel):
    fingerprint_id: str
    strategy_type: str
    risk_tier: str
    is_verified: bool
    similarity: float
    top_strategy: str | None
    overall_confidence: float | None


@router.get("/{analysis_id}", response_model=list[SimilarStrategyItem])
async def get_similar(analysis_id: str, db: DBSession, k: int = 5) -> list[SimilarStrategyItem]:
    from app.domain.services.similarity_service import SimilarityService

    service = SimilarityService(db)
    results = await service.find_similar(uuid.UUID(analysis_id), k=k)

    return [SimilarStrategyItem(**r) for r in results]
