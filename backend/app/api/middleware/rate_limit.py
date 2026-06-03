import asyncio
import time
import weakref
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
import redis.asyncio as aioredis

logger = structlog.get_logger(__name__)

WINDOW_SECONDS = 60
IP_LIMIT = 60

# Paths exempt from rate limiting
_EXEMPT_PREFIXES = ("/health", "/docs", "/redoc", "/openapi.json")

# One Redis client per event loop — avoids "Future attached to different loop" in tests
_redis_by_loop: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _get_redis() -> aioredis.Redis:
    loop = asyncio.get_running_loop()
    client = _redis_by_loop.get(loop)
    if client is None:
        from app.config import get_settings
        client = aioredis.from_url(get_settings().REDIS_URL, decode_responses=True)
        _redis_by_loop[loop] = client
    return client


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        if any(path.startswith(p) for p in _EXEMPT_PREFIXES):
            return await call_next(request)

        client_ip = (request.client.host if request.client else None) or "unknown"
        window = int(time.time()) // WINDOW_SECONDS
        key = f"rl:{client_ip}:{window}"
        remaining = IP_LIMIT - 1  # optimistic default

        try:
            redis = _get_redis()
            pipe = redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, WINDOW_SECONDS * 2)
            results = await pipe.execute()
            count = int(results[0])
            remaining = max(0, IP_LIMIT - count)

            if count > IP_LIMIT:
                logger.warning("rate_limit_exceeded", ip=client_ip, count=count)
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Try again later."},
                    headers={
                        "X-RateLimit-Limit": str(IP_LIMIT),
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": str(WINDOW_SECONDS),
                    },
                )
        except Exception as exc:
            # Fail open — don't block traffic when Redis is unavailable
            logger.warning("rate_limit_redis_error", error=str(exc))

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(IP_LIMIT)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
