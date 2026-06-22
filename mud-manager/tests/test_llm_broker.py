"""Tests for LLM response parsing in llm_broker."""

import pytest
from llm_broker import _parse_response


class TestParseResponse:
    def test_clean_json(self):
        raw = '{"actions": ["north"], "immediate": "dark room", "general": ""}'
        result = _parse_response(raw)
        assert result == {"actions": ["north"], "immediate": "dark room", "general": ""}

    def test_markdown_fence_with_language(self):
        raw = '```json\n{"actions": ["east"], "immediate": "", "general": ""}\n```'
        result = _parse_response(raw)
        assert result["actions"] == ["east"]

    def test_markdown_fence_without_language(self):
        raw = '```\n{"actions": [], "immediate": "safe", "general": ""}\n```'
        result = _parse_response(raw)
        assert result["actions"] == []

    def test_json_embedded_in_prose(self):
        raw = 'I think the best move is: {"actions": ["look"], "immediate": "x", "general": ""} That should work.'
        result = _parse_response(raw)
        assert result is not None
        assert result["actions"] == ["look"]

    def test_multiple_actions(self):
        raw = '{"actions": ["kill rat", "get sword", "north"], "immediate": "", "general": ""}'
        result = _parse_response(raw)
        assert len(result["actions"]) == 3

    def test_completely_invalid_returns_none(self):
        assert _parse_response("not json at all") is None
        assert _parse_response("here is my thought process...") is None

    def test_empty_string_returns_none(self):
        assert _parse_response("") is None

    def test_valid_json_without_actions_key_still_parsed(self):
        # _parse_response is a pure parser — structure validation is the caller's job.
        # llm_endpoint fills in missing keys with setdefault after this returns.
        result = _parse_response('{"foo": "bar"}')
        assert result == {"foo": "bar"}

    def test_whitespace_around_fence(self):
        raw = '\n\n```json\n{"actions": ["south"]}\n```\n\n'
        result = _parse_response(raw)
        assert result is not None
        assert result["actions"] == ["south"]

    def test_preserves_all_fields(self):
        raw = '{"actions": ["say hello"], "immediate": "near inn", "general": "warrior guild is north"}'
        result = _parse_response(raw)
        assert result["immediate"] == "near inn"
        assert result["general"] == "warrior guild is north"
