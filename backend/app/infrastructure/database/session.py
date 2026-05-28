from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings

_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


async def init_db() -> None:
    global _engine, _session_factory
    settings = get_settings()
    _engine = create_async_engine(
        settings.DATABASE_URL,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        echo=settings.ENVIRONMENT == "development",
    )
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    if _session_factory is None:
        raise RuntimeError("Database not initialized — call init_db() first")
    return _session_factory


@asynccontextmanager
async def get_db_session():
    factory = get_session_factory()
    async with factory() as session:
        yield session


# Backwards-compat alias: used by Alembic env.py and ARQ worker
class AsyncSessionLocal:
    """Proxy that delegates to the lazily-initialized session factory."""
    def __new__(cls):
        raise TypeError("Use get_session_factory() or get_db_session() instead")

    def __class_getitem__(cls, item):
        return cls
