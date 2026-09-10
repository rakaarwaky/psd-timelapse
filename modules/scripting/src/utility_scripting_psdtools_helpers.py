"""Optional dependency helpers for psd-tools."""

import importlib.util


def psd_tools_available() -> bool:
    """Return whether the optional psd-tools dependency is installed."""
    return importlib.util.find_spec("psd_tools") is not None
