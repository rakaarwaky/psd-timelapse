"""
Module: track_asset_state.py

Tujuan:
    Menstandarkan tracking state lifecycle asset (file/media).

Masalah:
    State asset masih di-track secara implisit tanpa memakai
    enum domain yang mewakili lifecycle state.

Solusi:
    AssetStateTracker memakai AssetState taxonomy untuk melacak
    transisi state asset dalam sistem.
"""

from __future__ import annotations

from src.core._02_capabilities._05_system.system_protocol import (
    AssetState,
)


def resolve_asset_state(raw: str) -> AssetState:
    """
    Normalisasi string input ke AssetState enum.
    Fallback ke member pertama jika tidak dikenali.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return AssetState(normalized.lower())
    except ValueError:
        try:
            return AssetState[normalized]
        except KeyError:
            return next(iter(AssetState))


def is_loaded(state: AssetState) -> bool:
    """Cek apakah asset dalam state loaded."""
    return state.value in ("loaded", "ready", "cached")


def needs_loading(state: AssetState) -> bool:
    """Cek apakah asset perlu dimuat."""
    return state.value in ("unloaded", "pending", "error")


__all__ = ["resolve_asset_state", "is_loaded", "needs_loading"]
