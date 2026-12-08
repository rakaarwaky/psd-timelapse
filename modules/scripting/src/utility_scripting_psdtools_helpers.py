"""Optional dependency helpers for psd-tools."""

import importlib.util
import logging

from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME


def psd_tools_available() -> bool:
    """Return whether the optional psd-tools dependency is installed."""
    return importlib.util.find_spec("psd_tools") is not None


# psd-tools 4-byte PSD blend-mode tag -> shared BlendMode.value (lowercase).
# The PSD spec pads 4-byte keys with a trailing space ("mul " not "mul").
# Covers the shared BlendMode members a real PSD can carry; every other tag
# (DISSOLVE, SOFT_LIGHT, HARD_LIGHT, ...) falls through to "normal".
_BLEND_KEY_TO_SHARED: dict[str, str] = {
    "norm": "normal",
    "mul ": "multiply",
    "idiv": "color_burn",
    "scrn": "screen",
    "over": "overlay",
}


def _blend_mode_key(bm: object) -> str:
    """Return the shared ``BlendMode.value`` for a psd-tools ``BlendMode``.

    psd-tools models the 4-byte PSD tag as the *value* of its bytes-backed
    ``BlendMode`` enum (e.g. ``BlendMode.NORMAL.value == b"norm"``); there is
    no ``.key`` attribute. The tag decodes to one of the table keys above, or
    to an unknown key that degrades to ``"normal"`` with a warning.
    """
    raw = getattr(bm, "value", None)
    if not isinstance(raw, (bytes, bytearray)):
        return "normal"
    key = raw.decode("latin-1")
    if key in _BLEND_KEY_TO_SHARED:
        return _BLEND_KEY_TO_SHARED[key]
    # A real PSD tag the table does not cover (DISSOLVE, SOFT_LIGHT, ...):
    # degrade to normal but log it, naming the raw tag, so unmapped modes are
    # not silent.
    logging.getLogger(LOGGER_NAME).warning(
        "blend tag %r not in table, defaulting to normal", key
    )
    return "normal"
