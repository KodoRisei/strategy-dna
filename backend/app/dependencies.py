from typing import Annotated, AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

import app.infrastructure.database.session as _db_session
from app.infrastructure.database.repositories.analysis_repo import AnalysisRepository
from app.infrastructure.database.repositories.artifact_repo import ArtifactRepository
from app.infrastructure.database.repositories.report_repo import ReportRepository
from app.infrastructure.database.repositories.fingerprint_repo import FingerprintRepository

bearer_scheme = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = _db_session.get_session_factory()
    async with factory() as session:
        yield session


DBSession = Annotated[AsyncSession, Depends(get_db)]


def get_analysis_repo(db: DBSession) -> AnalysisRepository:
    return AnalysisRepository(db)


def get_artifact_repo(db: DBSession) -> ArtifactRepository:
    return ArtifactRepository(db)


def get_report_repo(db: DBSession) -> ReportRepository:
    return ReportRepository(db)


def get_fingerprint_repo(db: DBSession) -> FingerprintRepository:
    return FingerprintRepository(db)


AnalysisRepo = Annotated[AnalysisRepository, Depends(get_analysis_repo)]
ArtifactRepo = Annotated[ArtifactRepository, Depends(get_artifact_repo)]
ReportRepo = Annotated[ReportRepository, Depends(get_report_repo)]
FingerprintRepo = Annotated[FingerprintRepository, Depends(get_fingerprint_repo)]
