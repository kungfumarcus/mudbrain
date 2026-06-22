"""Health smoke test for agent-host."""

from unittest.mock import MagicMock
import main as m


async def test_health_returns_service_name():
    m._loop = MagicMock(agent_id="abc", state="running")
    result = await m.health()
    assert result["service"] == "agent-host"
    assert result["agent_id"] == "abc"
    assert result["loop_state"] == "running"


async def test_health_with_no_loop():
    m._loop = None
    result = await m.health()
    assert result["agent_id"] is None
    assert result["loop_state"] == "not_started"
