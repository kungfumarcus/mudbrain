"""Tests for dashboard leaderboard data assembly."""

import json
import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi import FastAPI

import dashboard

_app = FastAPI()
_app.include_router(dashboard.router)


def _make_pool(rows) -> MagicMock:
    conn = AsyncMock()
    conn.fetch.return_value = rows
    pool = MagicMock()

    @asynccontextmanager
    async def acquire():
        yield conn

    pool.acquire = acquire
    return pool


def _make_row(**kwargs) -> MagicMock:
    defaults = {
        "id": uuid.uuid4(),
        "character_name": "Aldwyn",
        "character_class": "thief",
        "status": "active",
        "tokens_used": 48000,
        "deaths": 2,
        "total_cycles": 300,
        "avg_latency": 1.25,
        "error_count": 3,
        "cache_hit_rate": 0.82,
        "avg_output_tokens": 142.0,
        "general_update_rate": 0.34,
        "last_actions": json.dumps(["look", "north"]),
    }
    defaults.update(kwargs)
    row = MagicMock()
    row.__getitem__ = lambda self, k: defaults[k]
    return row


@pytest.fixture
def client():
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app), base_url="http://test"
    )


class TestLeaderboardEndpoint:
    async def test_returns_200(self, client):
        dashboard.set_pool(_make_pool([_make_row()]))
        with patch("observer.stat", new=AsyncMock(return_value=(23, 1249, "Town Square"))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        assert resp.status_code == 200

    async def test_includes_live_stats(self, client):
        dashboard.set_pool(_make_pool([_make_row()]))
        with patch("observer.stat", new=AsyncMock(return_value=(23, 1249, "Town Square"))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        row = resp.json()[0]
        assert row["hp"] == 23
        assert row["xp"] == 1249
        assert row["location"] == "Town Square"

    async def test_tokens_per_xp_calculated(self, client):
        dashboard.set_pool(_make_pool([_make_row(tokens_used=48000)]))
        with patch("observer.stat", new=AsyncMock(return_value=(23, 1000, None))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        row = resp.json()[0]
        assert row["tokens_per_xp"] == 48.0

    async def test_zero_xp_tokens_per_xp_is_dash(self, client):
        dashboard.set_pool(_make_pool([_make_row()]))
        with patch("observer.stat", new=AsyncMock(return_value=(23, 0, None))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        assert resp.json()[0]["tokens_per_xp"] == "—"

    async def test_last_action_extracted_from_json(self, client):
        dashboard.set_pool(_make_pool([_make_row(last_actions=json.dumps(["look", "north"]))]))
        with patch("observer.stat", new=AsyncMock(return_value=(0, 0, None))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        assert resp.json()[0]["last_action"] == "north"

    async def test_null_last_actions_handled(self, client):
        dashboard.set_pool(_make_pool([_make_row(last_actions=None)]))
        with patch("observer.stat", new=AsyncMock(return_value=(0, 0, None))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        assert resp.json()[0]["last_action"] == ""

    async def test_observer_failure_gives_zeros(self, client):
        dashboard.set_pool(_make_pool([_make_row()]))
        with patch("observer.stat", new=AsyncMock(side_effect=Exception("down"))):
            async with client as c:
                resp = await c.get("/api/leaderboard")
        row = resp.json()[0]
        assert row["hp"] == 0
        assert row["xp"] == 0
        assert row["location"] == "—"

    async def test_empty_agents_returns_empty_list(self, client):
        dashboard.set_pool(_make_pool([]))
        async with client as c:
            resp = await c.get("/api/leaderboard")
        assert resp.json() == []

    async def test_sorted_by_xp_descending(self, client):
        rows = [
            _make_row(character_name="Alice"),
            _make_row(character_name="Bob"),
        ]
        dashboard.set_pool(_make_pool(rows))
        xp_values = [500, 1500]
        call_count = 0

        async def mock_stat(name):
            nonlocal call_count
            xp = xp_values[call_count % 2]
            call_count += 1
            return (20, xp, None)

        with patch("observer.stat", new=mock_stat):
            async with client as c:
                resp = await c.get("/api/leaderboard")

        data = resp.json()
        assert data[0]["xp"] >= data[1]["xp"]

    async def test_dashboard_html_served(self, client):
        async with client as c:
            resp = await c.get("/dashboard")
        assert resp.status_code == 200
        assert "MudBrain" in resp.text
        assert "/api/leaderboard" in resp.text
