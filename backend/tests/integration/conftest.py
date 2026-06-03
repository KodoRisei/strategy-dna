"""Integration test conftest — hits the live running service on localhost:8000."""

import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest_asyncio.fixture
async def client():
    """HTTP client pointing at the running uvicorn process (same container)."""
    async with AsyncClient(base_url="http://localhost:8000") as c:
        yield c
