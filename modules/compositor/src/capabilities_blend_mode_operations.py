"""
Tujuan: Menyediakan operasi blend-mode pada layer capability compositor sebagai lokasi logic eksekusi.
Masalah: Helper blend-mode sebelumnya hidup di taxonomy sehingga melanggar boundary logic runtime.
Solusi: Memindahkan operasi kategorisasi/formula/commutative/serialisasi blend-mode ke capability module ini.
"""

from __future__ import annotations

from typing import Any

from src.core._01_taxonomy._01_value_objects._00_primitives.visual import BlendMode


def get_blend_category(mode: BlendMode) -> str:
    """Group blend modes by their primary visual effect."""
    if mode in (
        BlendMode.DARKEN,
        BlendMode.MULTIPLY,
        BlendMode.COLOR_BURN,
        BlendMode.LINEAR_BURN,
    ):
        return "Darken"
    if mode in (
        BlendMode.LIGHTEN,
        BlendMode.SCREEN,
        BlendMode.COLOR_DODGE,
        BlendMode.LINEAR_DODGE,
        BlendMode.ADD,
    ):
        return "Lighten"
    if mode in (
        BlendMode.OVERLAY,
        BlendMode.SOFT_LIGHT,
        BlendMode.HARD_LIGHT,
        BlendMode.VIVID_LIGHT,
        BlendMode.LINEAR_LIGHT,
        BlendMode.PIN_LIGHT,
        BlendMode.HARD_MIX,
    ):
        return "Contrast"
    if mode in (
        BlendMode.DIFFERENCE,
        BlendMode.EXCLUSION,
        BlendMode.SUBTRACT,
        BlendMode.DIVIDE,
    ):
        return "Inversion"
    if mode in (
        BlendMode.HUE,
        BlendMode.SATURATION,
        BlendMode.COLOR,
        BlendMode.LUMINOSITY,
    ):
        return "Component"
    return "Normal"


def get_blend_formula(mode: BlendMode) -> str:
    """Return pseudo mathematical formula of blend mode behavior."""
    formulas = {
        BlendMode.NORMAL: "Src",
        BlendMode.MULTIPLY: "Src * Dst",
        BlendMode.SCREEN: "1 - (1 - Src) * (1 - Dst)",
        BlendMode.OVERLAY: "HardLight(Dst, Src)",
        BlendMode.DARKEN: "min(Src, Dst)",
        BlendMode.LIGHTEN: "max(Src, Dst)",
        BlendMode.ADD: "min(Src + Dst, 1)",
        BlendMode.SUBTRACT: "max(Dst - Src, 0)",
        BlendMode.DIFFERENCE: "abs(Dst - Src)",
    }
    return formulas.get(mode, "Complex Formula")


def is_commutative(mode: BlendMode) -> bool:
    """
    Check if blend output is invariant when layers are swapped.
    (A blend B == B blend A)
    """
    return mode in (
        BlendMode.MULTIPLY,
        BlendMode.SCREEN,
        BlendMode.DARKEN,
        BlendMode.LIGHTEN,
        BlendMode.DIFFERENCE,
        BlendMode.EXCLUSION,
        BlendMode.ADD,
    )


def blend_to_dict(mode: BlendMode) -> dict[str, Any]:
    """Serialize blend mode metadata."""
    return {
        "mode": mode.value,
        "category": get_blend_category(mode),
        "formula": get_blend_formula(mode),
    }


__all__ = [
    "blend_to_dict",
    "get_blend_category",
    "get_blend_formula",
    "is_commutative",
]
