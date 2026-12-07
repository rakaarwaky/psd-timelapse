"""Unit tests for the psd-tools adapter's blend-mode key mapping.

Covers plan §8.1: the 4-byte PSD blend-mode tag -> shared ``BlendMode.value``
round-trips. In psd-tools the 4-byte tag is the *value* of the bytes-backed
``BlendMode`` enum (e.g. ``BlendMode.NORMAL.value == b"norm"``), so a small
stand-in carrying a bytes ``.value`` keeps the test runnable without psd-tools
installed.
"""

import unittest

from modules.scripting.src.capabilities_psdtools_adapter import _blend_mode_key


class _StandInBlendMode:
    """Minimal stand-in carrying the bytes ``.value`` the helper reads."""

    def __init__(self, value: bytes) -> None:
        self.value = value


def _tag(key: str) -> _StandInBlendMode:
    return _StandInBlendMode(key.encode("latin-1"))


class TestBlendModeKeyMapping(unittest.TestCase):
    """UT-PA-B1..B6: 4-byte key -> shared BlendMode.value table."""

    def test_known_keys_round_trip_to_shared_values(self):
        expected = {
            "norm": "normal",
            "mul ": "multiply",  # NOTE: 4-byte key has a trailing space
            "idiv": "color_burn",
            "scrn": "screen",
            "over": "overlay",
        }
        for key, shared in expected.items():
            self.assertEqual(_blend_mode_key(_tag(key)), shared, key)

    def test_unknown_key_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(_tag("xxxx")), "normal")

    def test_missing_value_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(object()), "normal")

    def test_none_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(None), "normal")


if __name__ == "__main__":
    unittest.main()
