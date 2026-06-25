"""Tests for console log formatting."""

from unittest.mock import AsyncMock, patch

import pytest

import console


class TestLog:
    async def test_created_event_skips_stat(self, capsys):
        with patch("observer.stat", new=AsyncMock()) as mock_stat:
            await console.log("Aldwyn", "thief", "created")
        mock_stat.assert_not_called()
        out = capsys.readouterr().out
        assert "Aldwyn" in out
        assert "Thief" in out
        assert "created" in out

    async def test_normal_event_includes_stats_and_location(self, capsys):
        with patch("observer.stat", new=AsyncMock(return_value=(23, 1249, "Town Square"))):
            await console.log("Aldwyn", "thief", '"look"')
        out = capsys.readouterr().out
        assert "23HP" in out
        assert "1249XP" in out
        assert "@Town Square" in out
        assert '"look"' in out

    async def test_normal_event_with_no_location(self, capsys):
        with patch("observer.stat", new=AsyncMock(return_value=(10, 500, None))):
            await console.log("Aldwyn", "thief", '"north"')
        out = capsys.readouterr().out
        assert "10HP" in out
        assert "@" not in out

    async def test_zero_stats_omitted(self, capsys):
        with patch("observer.stat", new=AsyncMock(return_value=(0, 0, None))):
            await console.log("Aldwyn", "thief", '"north"')
        out = capsys.readouterr().out
        assert "HP" not in out
        assert "XP" not in out

    async def test_observer_exception_degrades_gracefully(self, capsys):
        with patch("observer.stat", new=AsyncMock(side_effect=Exception("connection lost"))):
            await console.log("Aldwyn", "thief", '"look"')
        out = capsys.readouterr().out
        assert "Aldwyn" in out
        assert '"look"' in out

    async def test_class_capitalised(self, capsys):
        with patch("observer.stat", new=AsyncMock(return_value=(0, 0, None))):
            await console.log("Bob", "magic user", "created")
        out = capsys.readouterr().out
        assert "Magic user" in out

    async def test_unknown_class_shown_as_question_mark(self, capsys):
        with patch("observer.stat", new=AsyncMock(return_value=(0, 0, None))):
            await console.log("Bob", None, "created")
        out = capsys.readouterr().out
        assert "?" in out

    async def test_timestamp_in_output(self, capsys):
        with patch("observer.stat", new=AsyncMock(return_value=(0, 0, None))):
            await console.log("Aldwyn", "thief", "created")
        out = capsys.readouterr().out
        # HH:MM:SS format
        import re
        assert re.search(r"\d{2}:\d{2}:\d{2}", out)
