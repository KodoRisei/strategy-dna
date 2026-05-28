import structlog
from arq.connections import RedisSettings

from app.config import get_settings
from app.infrastructure.database.session import init_db
from app.infrastructure.queue.tasks import run_pipeline

logger = structlog.get_logger(__name__)


async def startup(ctx: dict) -> None:
    await init_db()
    logger.info("arq_worker_started")


async def shutdown(ctx: dict) -> None:
    logger.info("arq_worker_stopped")


class WorkerSettings:
    functions = [run_pipeline]
    redis_settings = RedisSettings.from_dsn(get_settings().REDIS_URL)
    max_jobs = 4
    job_timeout = 300  # 5 minutes
    on_startup = startup
    on_shutdown = shutdown
    keep_result = 3600  # keep job results for 1 hour
