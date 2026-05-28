from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.analyses import router as analyses_router
from app.api.v1.artifacts import router as artifacts_router
from app.api.v1.reports import router as reports_router
from app.api.v1.similar import router as similar_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(analyses_router)
api_router.include_router(artifacts_router)
api_router.include_router(reports_router)
api_router.include_router(similar_router)
