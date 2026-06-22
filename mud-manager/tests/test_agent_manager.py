"""Tests for agent_manager endpoint contracts."""

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import asyncpg
import httpx
import pytest
from fastapi import FastAPI

import agent_manager

# Minimal app — only the router under test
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


# ---------------------------------------------------------------------------
# POST /agents
# ---------------------------------------------------------------------------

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

    async def test_empty_name_returns_422(self, client, conn):
        async with client as c:
            resp = await c.post("/agents", json={"name": "   ", "password": "x"})
        assert resp.status_code == 422

    async def test_missing_password_returns_422(self, client, conn):
        async with client as c:
            resp = await c.post("/agents", json={"name": "Alaric"})
        assert resp.status_code == 422

    async def test_duplicate_name_returns_409(self, client, conn):
        conn.fetchval.side_effect = asyncpg.UniqueViolationError.__new__(
            asyncpg.UniqueViolationError
        )

        async with client as c:
            resp = await c.post("/agents", json={"name": "Alaric", "password": "x"})
        assert resp.status_code == 409

    async def test_character_class_lowercased(self, client, conn):
        conn.fetchval.return_value = uuid.uuid4()

        async with client as c:
            await c.post("/agents", json={
                "name": "Bob", "password": "x", "character_class": "WARRIOR"
            })

        # Verify the lowercased class was passed to the DB
        call_args = conn.fetchval.call_args
        assert "warrior" in call_args.args

    async def test_character_class_defaults_to_warrior(self, client, conn):
        conn.fetchval.return_value = uuid.uuid4()

        async with client as c:
            await c.post("/agents", json={"name": "Bob", "password": "x"})

        call_args = conn.fetchval.call_args
        assert "warrior" in call_args.args


# ---------------------------------------------------------------------------
# POST /assign
# ---------------------------------------------------------------------------

class TestAssign:
    async def test_assign_creates_agent_lazily_when_none_available(self, client, conn):
        # No pre-existing agent; _create_agent should be called and its result assigned.
        character_id = uuid.uuid4()
        agent_id = uuid.uuid4()
        created = {
            "id": agent_id,
            "character_name": "Gareth",
            "character_class": "warrior",
            "password": "abc123",
            "system_prompt": "...",
            "general": None,
        }
        conn.fetchrow.return_value = None
        conn.fetchval.return_value = character_id

        with patch("agent_manager._create_agent", new=AsyncMock(return_value=created)):
            async with client as c:
                resp = await c.post("/assign")

        assert resp.status_code == 200
        assert resp.json()["character_name"] == "Gareth"

    async def test_success_returns_all_fields(self, client, conn):
        agent_id = uuid.uuid4()
        character_id = uuid.uuid4()
        conn.fetchrow.return_value = {
            "id": agent_id,
            "character_name": "Alaric",
            "character_class": "warrior",
            "password": "hunter2",
            "system_prompt": "You are Alaric.",
            "general": "I know the forest.",
        }
        conn.fetchval.return_value = character_id

        async with client as c:
            resp = await c.post("/assign")

        assert resp.status_code == 200
        body = resp.json()
        assert body["agent_id"] == str(agent_id)
        assert body["character_id"] == str(character_id)
        assert body["character_name"] == "Alaric"
        assert body["password"] == "hunter2"
        assert body["system_prompt"] == "You are Alaric."
        assert body["general"] == "I know the forest."

    async def test_assign_returns_character_class(self, client, conn):
        # Regression: agent_loop depends on character_class to create the right character.
        # If this field is dropped from the response, agents silently create warriors.
        conn.fetchrow.return_value = {
            "id": uuid.uuid4(),
            "character_name": "Gandalf",
            "character_class": "mage",
            "password": "x",
            "system_prompt": "",
            "general": None,
        }
        conn.fetchval.return_value = uuid.uuid4()

        async with client as c:
            resp = await c.post("/assign")

        assert resp.json()["character_class"] == "mage"

    async def test_null_character_class_defaults_to_warrior(self, client, conn):
        conn.fetchrow.return_value = {
            "id": uuid.uuid4(),
            "character_name": "X",
            "character_class": None,
            "password": "x",
            "system_prompt": "",
            "general": None,
        }
        conn.fetchval.return_value = uuid.uuid4()

        async with client as c:
            resp = await c.post("/assign")

        assert resp.json()["character_class"] == "warrior"

    async def test_null_general_returned_as_empty_string(self, client, conn):
        conn.fetchrow.return_value = {
            "id": uuid.uuid4(),
            "character_name": "X",
            "character_class": "thief",
            "password": "x",
            "system_prompt": "",
            "general": None,
        }
        conn.fetchval.return_value = uuid.uuid4()

        async with client as c:
            resp = await c.post("/assign")

        assert resp.json()["general"] == ""


# ---------------------------------------------------------------------------
# POST /death/{character_id}
# ---------------------------------------------------------------------------

class TestReportDeath:
    async def test_death_returns_ok(self, client, conn):
        cid = str(uuid.uuid4())

        async with client as c:
            resp = await c.post(f"/death/{cid}", json={"cause": "combat"})

        assert resp.status_code == 200
        assert resp.json() == {"ok": True}

    async def test_death_cause_persisted(self, client, conn):
        cid = str(uuid.uuid4())

        async with client as c:
            await c.post(f"/death/{cid}", json={"cause": "drowning"})

        call_args = conn.execute.call_args
        assert "drowning" in call_args.args
        assert cid in call_args.args

    async def test_unknown_cause_when_omitted(self, client, conn):
        cid = str(uuid.uuid4())

        async with client as c:
            await c.post(f"/death/{cid}", json={})

        call_args = conn.execute.call_args
        assert "unknown" in call_args.args
