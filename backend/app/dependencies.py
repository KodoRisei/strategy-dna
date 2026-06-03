import uuid
from typing import Annotated, AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt, JWTError

import app.infrastructure.database.session as _db_session
from app.infrastructure.database.repositories.analysis_repo import AnalysisRepository
from app.infrastructure.database.repositories.artifact_repo import ArtifactRepository
from app.infrastructure.database.repositories.report_repo import ReportRepository
from app.infrastructure.database.repositories.fingerprint_repo import FingerprintRepository
from app.infrastructure.database.models import UserModel

bearer_scheme = HTTPBearer(auto_error=False)

# Placeholder demo user — used when no valid JWT is present
DEMO_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = _db_session.get_session_factory()
    async with factory() as session:
        yield session


DBSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DBSession,
) -> uuid.UUID:
    """Return the authenticated user's UUID, or the demo user if no valid JWT is supplied."""
    if credentials is None:
        return await _ensure_demo_user(db)

    from app.config import get_settings
    settings = get_settings()
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id_str: str | None = payload.get("sub")
        if user_id_str is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
        return uuid.UUID(user_id_str)
    except (JWTError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")


CurrentUserId = Annotated[uuid.UUID, Depends(get_current_user_id)]


async def _ensure_demo_user(db: AsyncSession) -> uuid.UUID:
    from passlib.context import CryptContext
    result = await db.execute(select(UserModel).where(UserModel.id == DEMO_USER_ID))
    if result.scalar_one_or_none() is None:
        pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        db.add(UserModel(
            id=DEMO_USER_ID,
            email="demo@strategydna.ai",
            hashed_password=pwd_ctx.hash("demo"),
        ))
        await db.commit()
    return DEMO_USER_ID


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
