"""Tests for agent_manager endpoint contracts."""

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import asyncpg
import httpx
import pytest
from fastapi import FastAPI

import agent_manager

_app = FastAPI()
_app.include_router(agent_manager.router)


def _make_pool(conn: AsyncMock) -> MagicMock:
    pool = MagicMock()

    @asynccontextmanager
    async def acquire():
        yield conn

    pool.acquire = acquire
    return pool


@pytest.fixture
def conn():
    return AsyncMock()


@pytest.fixture(autouse=True)
def inject_pool(conn):
    agent_manager.set_pool(_make_pool(conn))


@pytest.fixture
def client():
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app), base_url="http://test"
    )


def _agent_row(agent_id=None, host=None):
    return {
        "id": agent_id or uuid.uuid4(),
        "character_name": "Alaric",
        "character_class": "warrior",
        "password": "hunter2",
        "general": "I know the forest.",
        "immediate": "at square",
        "agent_host_name": host,
    }


class TestCreateAgent:
    async def test_success_returns_201_with_ids(self, client, conn):
        agent_id = uuid.uuid4()
        conn.fetchval.return_value = agent_id

        async with client as c:
            resp = await c.post("/agents", json={
                "name": "Alaric",
                "password": "hunter2",
                "character_class": "warrior",
            })

        assert resp.status_code == 201
        body = resp.json()
        assert body["agent_id"] == str(agent_id)
        assert body["character_name"] == "Alaric"

    async def test_missing_name_returns_422(self, client, conn):
        async with client as c:
            resp = await c.post("/agents", json={"password": "x"})
        assert resp.status_code == 422

    async def test_duplicate_name_returns_409(self, client, conn):
        conn.fetchval.side_effect = asyncpg.UniqueViolationError.__new__(
            asyncpg.UniqueViolationError
        )

        async with client as c:
            resp = await c.post("/agents", json={"name": "Alaric", "password": "x"})
        assert resp.status_code == 409


class TestAssign:
    async def test_assign_creates_agent_lazily_when_none_available(self, client, conn):
        created = _agent_row(host=None)
        conn.fetchrow.side_effect = [None, None, None]
        with patch("agent_manager._create_agent", new=AsyncMock(return_value=created)):
            async with client as c:
                resp = await c.post("/assign")

        assert resp.status_code == 200
        assert resp.json()["character_name"] == "Alaric"

    async def test_success_returns_all_fields(self, client, conn):
        agent_id = uuid.uuid4()
        conn.fetchrow.return_value = _agent_row(agent_id, host="unknown")

        async with client as c:
            resp = await c.post("/assign")

        assert resp.status_code == 200
        body = resp.json()
        assert body["agent_id"] == str(agent_id)
        assert body["character_name"] == "Alaric"
        assert body["password"] == "hunter2"
        assert body["general"] == "I know the forest."
        assert body["immediate"] == "at square"
        assert "system_prompt" not in body
        assert "character_id" not in body

    async def test_stale_session_reclaimed(self, client, conn):
        stale = _agent_row(host="old-host")
        conn.fetchrow.side_effect = [None, None, stale]

        async with client as c:
            resp = await c.post("/assign", json={"agent_host_name": "host-abc"})

        assert resp.status_code == 200
        assert resp.json()["character_name"] == "Alaric"
        update_sql = conn.execute.call_args.args[0]
        assert "agent_host_name" in update_sql

    async def test_same_host_reconnect(self, client, conn):
        agent = _agent_row(host="host-abc")
        conn.fetchrow.return_value = agent

        async with client as c:
            resp = await c.post("/assign", json={"agent_host_name": "host-abc"})

        assert resp.status_code == 200
        conn.execute.assert_not_called()


class TestReportDeath:
    async def test_death_returns_ok(self, client, conn):
        aid = str(uuid.uuid4())

        async with client as c:
            resp = await c.post(f"/death/{aid}", json={"cause": "combat"})

        assert resp.status_code == 200
        assert resp.json() == {"ok": True}

    async def test_death_records_event_and_resets_cycles(self, client, conn):
        aid = str(uuid.uuid4())
        conn.fetchrow.return_value = {
            "character_name": "Alaric",
            "character_class": "warrior",
        }

        async with client as c:
            await c.post(f"/death/{aid}", json={"cause": "drowning"})

        assert conn.execute.call_count == 2
        insert_sql = conn.execute.call_args_list[0].args[0]
        update_sql = conn.execute.call_args_list[1].args[0]
        assert "death_events" in insert_sql
        assert "cycles_this_life = 0" in update_sql
