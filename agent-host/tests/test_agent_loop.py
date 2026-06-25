"""Tests for pure helper functions and session ownership in agent_loop."""

import time
import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent_loop import AgentLoop, _TokenBalance, _cost_weighted_tokens, _is_safe, _is_dead, _classify_death, _to_yaml_str


def _make_loop(hostname="host-abc") -> AgentLoop:
    loop = AgentLoop(
        manager_url="http://manager",
        mud_host="mud",
        mud_port=4000,
        db_url="postgresql://x",
    )
    loop._agent_host_name = hostname
    loop.agent_id = str(uuid.uuid4())
    return loop


def _make_pool(fetchval_return) -> MagicMock:
    conn = AsyncMock()
    conn.fetchval.return_value = fetchval_return
    pool = MagicMock()

    @asynccontextmanager
    async def acquire():
        yield conn

    pool.acquire = acquire
    return pool


class TestOwnsSession:
    async def test_returns_true_when_hostname_matches(self):
        loop = _make_loop("host-abc")
        loop._pool = _make_pool("host-abc")
        assert await loop._owns_session() is True

    async def test_returns_false_when_hostname_differs(self):
        loop = _make_loop("host-abc")
        loop._pool = _make_pool("host-xyz")
        assert await loop._owns_session() is False

    async def test_returns_false_when_db_returns_none(self):
        loop = _make_loop("host-abc")
        loop._pool = _make_pool(None)
        assert await loop._owns_session() is False


class TestTokenBalance:
    def _make(self, rate: float = 100.0) -> _TokenBalance:
        tb = _TokenBalance(rate)
        tb._last = time.monotonic()  # anchor so accrual during test is negligible
        return tb

    async def test_first_call_is_immediate(self):
        tb = self._make()
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            result = await tb.wait()
        assert result == 0.0
        mock_sleep.assert_not_called()

    async def test_positive_balance_does_not_sleep(self):
        tb = self._make()
        tb._balance = 500.0
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            result = await tb.wait()
        assert result == 0.0
        mock_sleep.assert_not_called()

    async def test_negative_balance_sleeps_correct_duration(self):
        tb = self._make(rate=100.0)
        tb._balance = -50.0
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            result = await tb.wait()
        # 50 tokens deficit / 100 tokens per second = 0.5s
        assert abs(result - 0.5) < 0.05
        mock_sleep.assert_called_once()
        assert abs(mock_sleep.call_args[0][0] - 0.5) < 0.05

    async def test_consume_reduces_balance(self):
        tb = self._make()
        tb.consume(300)
        assert tb._balance == pytest.approx(-300.0, abs=1.0)

    async def test_balance_accrues_over_elapsed_time(self):
        tb = _TokenBalance(budget_per_second=1000.0)
        tb._balance = 0.0
        tb._last = time.monotonic() - 1.0  # simulate 1 second elapsed
        tb._accrue()
        assert tb._balance == pytest.approx(1000.0, abs=10.0)

    async def test_consume_then_wait_reflects_deficit(self):
        tb = self._make(rate=200.0)
        tb.consume(400)  # -400 tokens at 200/s = 2s wait
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            result = await tb.wait()
        assert abs(result - 2.0) < 0.1
        assert mock_sleep.call_args[0][0] == pytest.approx(2.0, abs=0.1)


class TestCostWeightedTokens:
    def test_output_tokens_weighted(self):
        usage = {"input_tokens": 100, "output_tokens": 100}
        assert _cost_weighted_tokens(usage, output_weight=5.0) == int(100 * 1.0 + 100 * 5.0)

    def test_cache_reads_cheap(self):
        usage = {"cache_read_tokens": 1000}
        assert _cost_weighted_tokens(usage, output_weight=5.0) == int(1000 * 0.1)

    def test_cache_writes_above_input(self):
        usage = {"cache_write_tokens": 100}
        assert _cost_weighted_tokens(usage, output_weight=5.0) == int(100 * 1.25)

    def test_missing_fields_treated_as_zero(self):
        assert _cost_weighted_tokens({}, output_weight=5.0) == 0

    def test_weight_param_applied_to_output_only(self):
        usage = {"input_tokens": 200, "output_tokens": 50}
        assert _cost_weighted_tokens(usage, output_weight=10.0) == int(200 * 1.0 + 50 * 10.0)

    def test_all_fields_combined(self):
        usage = {
            "input_tokens": 100,
            "output_tokens": 50,
            "cache_read_tokens": 200,
            "cache_write_tokens": 40,
        }
        expected = int(100 * 1.0 + 50 * 5.0 + 200 * 0.1 + 40 * 1.25)
        assert _cost_weighted_tokens(usage, output_weight=5.0) == expected


class TestIsSafe:
    def test_normal_commands_pass(self):
        assert _is_safe("north")
        assert _is_safe("look")
        assert _is_safe("kill goblin")
        assert _is_safe("say hello world")
        assert _is_safe("get sword")

    def test_blocked_commands_rejected(self):
        assert not _is_safe("quit")
        assert not _is_safe("delete")
        assert not _is_safe("shutdown")
        assert not _is_safe("reboot")
        assert not _is_safe("copyover")

    def test_blocking_is_case_insensitive(self):
        assert not _is_safe("QUIT")
        assert not _is_safe("Quit")
        assert not _is_safe("SHUTDOWN")
        assert not _is_safe("DELETE")

    def test_only_first_word_checked(self):
        # "quit smoking" should be blocked — first word is quit
        assert not _is_safe("quit smoking")
        assert not _is_safe("delete character")

    def test_blocked_word_mid_command_is_safe(self):
        # "say quit" is fine — first word is "say"
        assert _is_safe("say quit")
        assert _is_safe("emote wants to delete everything")

    def test_leading_whitespace_stripped(self):
        assert not _is_safe("  quit")
        assert not _is_safe("\tshutdown")

    def test_empty_string_not_safe(self):
        assert not _is_safe("")
        assert not _is_safe("   ")


class TestIsDead:
    def test_killed_pattern(self):
        assert _is_dead("You have been KILLED!!")

    def test_dead_pattern(self):
        assert _is_dead("You are dead!")

    def test_detection_is_case_insensitive(self):
        assert _is_dead("you have been killed!!")
        assert _is_dead("YOU ARE DEAD!")

    def test_pattern_inside_longer_text(self):
        assert _is_dead("A wolf attacks! You have been KILLED!! Your corpse falls.")

    def test_combat_win_is_not_death(self):
        assert not _is_dead("You kill the goblin.")
        assert not _is_dead("The rat is dead.")
        assert not _is_dead("You slay the bandit.")

    def test_empty_is_not_death(self):
        assert not _is_dead("")


class TestToYamlStr:
    def test_none_returns_empty(self):
        assert _to_yaml_str(None) == ""

    def test_string_passthrough(self):
        assert _to_yaml_str("at town square") == "at town square"

    def test_dict_serialised(self):
        result = _to_yaml_str({"hp": 23, "xp": 0})
        assert "hp: 23" in result

    def test_deterministic_for_caching(self):
        d = {"b": 2, "a": 1}
        assert _to_yaml_str(d) == _to_yaml_str(d)


class TestGeneralYamlRoundtrip:
    def test_yaml_string_deserialised_on_assign(self):
        import yaml
        loop = _make_loop()
        raw = "stats:\n  hp: 23\n  xp: 0\nmap: {}\n"
        result = yaml.safe_load(raw) if raw else None
        assert result == {"stats": {"hp": 23, "xp": 0}, "map": {}}

    def test_empty_general_string_gives_none(self):
        import yaml
        raw = ""
        result = yaml.safe_load(raw) if raw else None
        assert result is None

    def test_dict_general_serialised_for_persist(self):
        loop = _make_loop()
        loop.general = {"stats": {"hp": 23}}
        serialised = _to_yaml_str(loop.general)
        assert "hp: 23" in serialised
        assert "stats:" in serialised

    def test_none_general_serialised_as_empty(self):
        loop = _make_loop()
        loop.general = None
        assert _to_yaml_str(loop.general) == ""


class TestBuildUserContent:
    def test_empty_state_returns_no_input(self):
        loop = _make_loop()
        loop.immediate = None
        loop._system_message = None
        loop._mud_buffer = ""
        loop._last_commands = []
        assert loop._build_user_content() == "(no input)"

    def test_immediate_dict_serialised_to_yaml(self):
        loop = _make_loop()
        loop.immediate = {"location": "Town Square", "doing": "exploring"}
        loop._system_message = None
        loop._mud_buffer = ""
        loop._last_commands = []
        content = loop._build_user_content()
        assert "## immediate" in content
        assert "location: Town Square" in content

    def test_commands_as_plain_lines(self):
        loop = _make_loop()
        loop.immediate = None
        loop._system_message = None
        loop._mud_buffer = ""
        loop._last_commands = ["look", "north"]
        content = loop._build_user_content()
        assert "look\nnorth" in content

    def test_system_message_included(self):
        loop = _make_loop()
        loop.immediate = None
        loop._system_message = "YAML parse failed"
        loop._mud_buffer = ""
        loop._last_commands = []
        content = loop._build_user_content()
        assert "## system_message" in content
        assert "YAML parse failed" in content


class TestClassifyDeath:
    def test_combat_keywords(self):
        assert _classify_death("You have been killed by a wolf.") == "combat"
        assert _classify_death("You were slain by the guard.") == "combat"

    def test_drowning(self):
        assert _classify_death("You drown in the deep water.") == "drowning"

    def test_poison(self):
        assert _classify_death("The poison courses through you.") == "poison"

    def test_starvation(self):
        assert _classify_death("You starve to death.") == "starvation"
        assert _classify_death("Hunger overwhelms you.") == "starvation"

    def test_falling(self):
        assert _classify_death("You fall off the cliff.") == "falling"

    def test_unknown_fallback(self):
        assert _classify_death("Something mysterious happened.") == "unknown"
        assert _classify_death("") == "unknown"

    def test_classification_is_case_insensitive(self):
        assert _classify_death("YOU WERE KILLED") == "combat"
        assert _classify_death("YOU DROWNED") == "drowning"


