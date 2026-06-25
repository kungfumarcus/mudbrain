"""Tests for LLM response parsing in llm_broker."""

import pytest
from llm_broker import _parse_response, _to_yaml_str


class TestParseResponse:
    def test_clean_yaml(self):
        raw = "actions:\n  - north\nimmediate: dark room\ngeneral: null\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["actions"] == ["north"]
        assert parsed["immediate"] == "dark room"
        assert parsed["general"] is None

    def test_actions_as_list(self):
        raw = "actions:\n  - east\n  - look\nimmediate: null\ngeneral: null\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["actions"] == ["east", "look"]

    def test_immediate_as_dict(self):
        raw = "actions:\n  - look\nimmediate:\n  location: Town Square\n  doing: exploring\ngeneral: null\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["immediate"] == {"location": "Town Square", "doing": "exploring"}

    def test_general_as_dict(self):
        raw = "actions: []\nimmediate: null\ngeneral:\n  stats:\n    hp: 23\n    xp: 0\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["general"]["stats"]["hp"] == 23

    def test_markdown_fence_yaml(self):
        raw = "```yaml\nactions:\n  - east\nimmediate: null\ngeneral: null\n```"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["actions"] == ["east"]

    def test_markdown_fence_no_language(self):
        raw = "```\nactions: []\nimmediate: safe\ngeneral: null\n```"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["actions"] == []

    def test_multiple_actions(self):
        raw = "actions:\n  - kill rat\n  - get sword\n  - north\nimmediate: null\ngeneral: null\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert len(parsed["actions"]) == 3

    def test_invalid_yaml_returns_error(self):
        parsed, error = _parse_response("not: yaml: at: all: ][")
        assert parsed is None
        assert error is not None

    def test_plain_string_returns_error(self):
        parsed, error = _parse_response("here is my thought process...")
        assert parsed is None
        assert error is not None

    def test_empty_string_returns_error(self):
        parsed, error = _parse_response("")
        assert parsed is None
        assert error is not None

    def test_null_immediate_and_general(self):
        raw = "actions:\n  - look\nimmediate: null\ngeneral: null\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["immediate"] is None
        assert parsed["general"] is None

    def test_preserves_all_fields(self):
        raw = "actions:\n  - say hello\nimmediate: near inn\ngeneral: warrior guild is north\n"
        parsed, error = _parse_response(raw)
        assert error is None
        assert parsed["immediate"] == "near inn"
        assert parsed["general"] == "warrior guild is north"

    def test_yaml_without_actions_key_still_parsed(self):
        parsed, error = _parse_response("foo: bar\n")
        assert error is None
        assert parsed == {"foo": "bar"}


class TestCallWithContext:
    async def test_invalid_yaml_returns_error(self):
        from unittest.mock import AsyncMock, MagicMock, patch
        import llm_broker
        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = "not: yaml: ]["
        mock_resp.usage.prompt_tokens = 10
        mock_resp.usage.completion_tokens = 5
        mock_resp.usage.cache_read_input_tokens = 0
        mock_resp.usage.cache_creation_input_tokens = 0
        mock_resp.usage.total_tokens = 15

        with patch("litellm.acompletion", new=AsyncMock(return_value=mock_resp)):
            parsed, usage, error = await llm_broker.call_with_context("sys", "user")

        assert error is not None
        assert "YAML" in error
        assert parsed["actions"] == []

    async def test_actions_not_a_list_returns_error(self):
        from unittest.mock import AsyncMock, MagicMock, patch
        import llm_broker
        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = "actions: look\nimmediate: null\ngeneral: null\n"
        mock_resp.usage.prompt_tokens = 10
        mock_resp.usage.completion_tokens = 5
        mock_resp.usage.cache_read_input_tokens = 0
        mock_resp.usage.cache_creation_input_tokens = 0
        mock_resp.usage.total_tokens = 15

        with patch("litellm.acompletion", new=AsyncMock(return_value=mock_resp)):
            parsed, usage, error = await llm_broker.call_with_context("sys", "user")

        assert error is not None
        assert "list" in error

    async def test_null_general_passed_as_none_to_cached_block(self):
        from unittest.mock import AsyncMock, MagicMock, patch, call
        import llm_broker
        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = "actions: []\nimmediate: null\ngeneral: null\n"
        mock_resp.usage.prompt_tokens = 10
        mock_resp.usage.completion_tokens = 5
        mock_resp.usage.cache_read_input_tokens = 0
        mock_resp.usage.cache_creation_input_tokens = 0
        mock_resp.usage.total_tokens = 15

        with patch("litellm.acompletion", new=AsyncMock(return_value=mock_resp)) as mock_llm:
            await llm_broker.call_with_context("sys", "user", general=None)

        messages = mock_llm.call_args.kwargs["messages"]
        user_blocks = messages[1]["content"]
        # No cached general block when general is None
        assert len(user_blocks) == 1

    async def test_dict_general_serialised_to_yaml_for_llm(self):
        from unittest.mock import AsyncMock, MagicMock, patch
        import llm_broker
        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = "actions: []\nimmediate: null\ngeneral: null\n"
        mock_resp.usage.prompt_tokens = 10
        mock_resp.usage.completion_tokens = 5
        mock_resp.usage.cache_read_input_tokens = 0
        mock_resp.usage.cache_creation_input_tokens = 0
        mock_resp.usage.total_tokens = 15

        with patch("litellm.acompletion", new=AsyncMock(return_value=mock_resp)) as mock_llm:
            await llm_broker.call_with_context("sys", "user", general={"hp": 23, "xp": 0})

        messages = mock_llm.call_args.kwargs["messages"]
        user_blocks = messages[1]["content"]
        cached_block = next(b for b in user_blocks if b.get("cache_control"))
        assert "hp: 23" in cached_block["text"]


class TestToYamlStr:
    def test_none_returns_empty(self):
        assert _to_yaml_str(None) == ""

    def test_string_passthrough(self):
        assert _to_yaml_str("hello world") == "hello world"

    def test_dict_serialised(self):
        result = _to_yaml_str({"hp": 23, "xp": 0})
        assert "hp: 23" in result
        assert "xp: 0" in result

    def test_nested_dict(self):
        result = _to_yaml_str({"stats": {"hp": 10}, "map": {}})
        assert "stats:" in result
        assert "hp: 10" in result

    def test_dict_is_deterministic(self):
        d = {"b": 2, "a": 1}
        assert _to_yaml_str(d) == _to_yaml_str(d)
