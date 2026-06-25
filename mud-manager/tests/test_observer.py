"""Tests for observer stat output parsing."""

import re

from observer import _HP_RE, _XP_RE, _ROOM_RE


SAMPLE_STAT = """
Name: Aldwyn, Aliases: aldwyn
...
In room: 3000 (Town Square), Zone: Millhaven
...
Hit p.: [  23/  23]  Mana: [100/100]  Move: [ 84/ 84]
...
XP: [1249]
"""


class TestStatUnavailable:
    async def test_returns_zeros_when_not_connected(self):
        import observer as obs
        original = obs._conn
        obs._conn = None
        try:
            hp, xp, room = await obs.stat("Aldwyn")
        finally:
            obs._conn = original
        assert hp == 0
        assert xp == 0
        assert room is None


class TestStatParsing:
    def test_hp_parsed(self):
        m = _HP_RE.search(SAMPLE_STAT)
        assert m and int(m.group(1)) == 23

    def test_xp_parsed(self):
        m = _XP_RE.search(SAMPLE_STAT)
        assert m and int(m.group(1)) == 1249

    def test_room_vnum_and_name_parsed(self):
        m = _ROOM_RE.search(SAMPLE_STAT)
        assert m
        assert m.group(1) == "3000"
        assert m.group(2).strip() == "Town Square"

    def test_room_missing_returns_none(self):
        assert _ROOM_RE.search("Hit p.: [10/10]  XP: [0]") is None

    def test_room_with_different_name(self):
        text = "In room: 3102 (Forest Depths), Zone: Thornwood"
        m = _ROOM_RE.search(text)
        assert m and m.group(2).strip() == "Forest Depths"

    def test_partial_stat_missing_xp(self):
        text = "Hit p.: [  10/  10]  Mana: [100/100]"
        assert _HP_RE.search(text) is not None
        assert _XP_RE.search(text) is None

    def test_partial_stat_missing_hp(self):
        text = "XP: [500]"
        assert _HP_RE.search(text) is None
        assert _XP_RE.search(text) is not None

    def test_hp_with_varying_whitespace(self):
        m = _HP_RE.search("Hit p.:  [23/23]")
        assert m and int(m.group(1)) == 23

    def test_xp_large_value(self):
        m = _XP_RE.search("XP: [ 99999]")
        assert m and int(m.group(1)) == 99999
