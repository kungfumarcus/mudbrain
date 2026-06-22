"""Startup and health smoke tests for mud-manager."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _make_pool():
    conn = AsyncMock()
    conn.execute = AsyncMock()
    pool = MagicMock()

    @asynccontextmanager
    async def acquire():
        yield conn

    pool.acquire = acquire
    return pool


async def test_health_returns_service_name():
    import main as m
    result = await m.health()
    assert result["service"] == "mud-manager"


async def test_startup_completes_without_error():
    pool = _make_pool()
    with (
        patch("asyncpg.create_pool", new=AsyncMock(return_value=pool)),
        patch("main.initialize_schema", new=AsyncMock()),
        patch("observer.connect", new=AsyncMock()),
    ):
        import main as m
        await m.startup()


async def test_startup_initialises_schema():
    pool = _make_pool()
    with (
        patch("asyncpg.create_pool", new=AsyncMock(return_value=pool)),
        patch("main.initialize_schema", new=AsyncMock()) as mock_init,
        patch("observer.connect", new=AsyncMock()),
    ):
        import main as m
        await m.startup()

    mock_init.assert_called_once()
