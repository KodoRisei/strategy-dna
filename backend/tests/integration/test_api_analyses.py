"""Integration tests for auth + analyses API endpoints."""

import uuid
import pytest


@pytest.mark.asyncio
async def test_register_and_login(client):
    # Use a unique email per run to avoid 409 conflicts from prior runs
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    password = "testpassword123"

    # Register
    resp = await client.post("/v1/auth/register", json={"email": email, "password": password})
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    token = data["access_token"]

    # Duplicate registration returns 409
    resp2 = await client.post("/v1/auth/register", json={"email": email, "password": password})
    assert resp2.status_code == 409

    # Login with correct credentials
    resp3 = await client.post("/v1/auth/login", json={"email": email, "password": password})
    assert resp3.status_code == 200
    assert "access_token" in resp3.json()

    return token


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    resp = await client.post(
        "/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrong"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_create_analysis(client):
    resp = await client.post("/v1/analyses")
    assert resp.status_code == 201
    data = resp.json()
    assert "analysis_id" in data
    assert data["status"] == "pending"
    assert data["stage_progress"] == 0


@pytest.mark.asyncio
async def test_get_analysis(client):
    create = await client.post("/v1/analyses")
    assert create.status_code == 201
    analysis_id = create.json()["analysis_id"]

    get = await client.get(f"/v1/analyses/{analysis_id}")
    assert get.status_code == 200
    assert get.json()["analysis_id"] == analysis_id


@pytest.mark.asyncio
async def test_get_analysis_not_found(client):
    resp = await client.get("/v1/analyses/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
