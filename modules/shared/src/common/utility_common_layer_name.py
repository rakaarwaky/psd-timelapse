"""Layer-name inspection helpers (utility layer)."""

from __future__ import annotations


def is_fx_layer(name: str) -> bool:
    """Return True when a cleaned layer name begins with ``[FX]``.

    ``[FX]1``…``[FX]6``, lowercase ``[fx]1``, and a bare ``[FX]`` (no digit)
    all count as FX markers; a plain ``fx`` or an unrelated name does not.
    The marker applies to the layer's own name only and never propagates to
    the children of a group — every member must carry its own ``[FX]``
    marker to be classified static. Safe to call with either a raw or an
    already-cleaned name.
    """
    return name.strip().lower().startswith("[fx]")


__all__ = [
    "is_fx_layer",
]
