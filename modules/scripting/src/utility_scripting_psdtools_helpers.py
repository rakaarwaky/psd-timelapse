"""Optional dependency helpers for psd-tools."""

import importlib.util


def psd_tools_available() -> bool:
    """Return whether the optional psd-tools dependency is installed."""
    return importlib.util.find_spec("psd_tools") is not None


def safe_composite(layer_ref: object) -> object:
    """Composite a layer-like object when the optional method is available."""
    if not hasattr(layer_ref, "composite"):
        return None
    try:
        return layer_ref.composite()
    except Exception:
        return None
