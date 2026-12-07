"""Unit tests for the psd-tools adapter's blend-mode key mapping.

Covers plan §8.1: the 4-byte PSD blend-mode tag -> shared ``BlendMode.value``
round-trips. ``_blend_mode_key`` only reads ``.key`` off the psd-tools
``BlendMode``, so a small stand-in object keeps the test runnable without
psd-tools installed.
"""

import unittest

from modules.scripting.src.capabilities_psdtools_adapter import _blend_mode_key


class _StandInBlendMode:
    """Minimal stand-in carrying only the ``.key`` attribute the helper reads."""

    def __init__(self, key: str) -> None:
        self.key = key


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
            self.assertEqual(_blend_mode_key(_StandInBlendMode(key)), shared, key)

    def test_unknown_key_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(_StandInBlendMode("xxxx")), "normal")

    def test_missing_key_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(object()), "normal")

    def test_none_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(None), "normal")


if __name__ == "__main__":
    unittest.main()
