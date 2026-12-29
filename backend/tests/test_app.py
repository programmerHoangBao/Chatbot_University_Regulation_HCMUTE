"""Startup and dependency smoke tests."""

import asyncio

import httpx
import pytest

from hcmute_backend.main import app

pytestmark = pytest.mark.smoke


def test_health_endpoint() -> None:
    async def request_health() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/api/v1/health")

    response = asyncio.run(request_health())

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_integration_dependencies_import() -> None:
    from google import genai
    import psycopg
    import sqlalchemy

    assert genai.Client is not None
    assert psycopg.connect is not None
    assert sqlalchemy.create_engine is not None
