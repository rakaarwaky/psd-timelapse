"""Layer-name inspection helpers (utility layer).

A PSD document can carry layers that mark post-production effects; such a
layer name always starts with an ``[FX]`` marker. This utility owns the single
question — *is this a cleaned FX name?* — so no consumer re-derives the marker
rule on its own.
"""

from __future__ import annotations


def is_fx_layer(name: str) -> bool:
    """Return True when a cleaned layer name begins with ``[FX]``.

    ``[FX]1``…``[FX]6``, lowercase ``[fx]1``, and a bare ``[FX]`` (no digit)
    all count as FX markers; a plain ``fx`` or an unrelated name does not.
    """
    return name.strip().lower().startswith("[fx]")


__all__ = [
    "is_fx_layer",
]
