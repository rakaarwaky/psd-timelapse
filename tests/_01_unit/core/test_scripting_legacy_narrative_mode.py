"""
Module: test_scripting_legacy_narrative_mode.py

Tujuan:
    Memverifikasi backward-compatibility resolver untuk mode narasi lama (string-based) agar tetap dipetakan ke `SimulationMode` yang benar.

Masalah:
    Refactoring dari string narasi ke enum `SimulationMode` berisiko memutus konfigurasi lama yang masih pakai string mode seperti `"linear"` atau `"organic"`.

Solusi:
    Memvalidasi `resolve_legacy_narrative_mode` dan `create_narrative` dengan input string lama termasuk kasus alias, fallback, dan multi-tag.
"""

from __future__ import annotations

from tests._00_foundation.domain_imports import (
    SimulationMode,
    create_narrative,
    resolve_legacy_narrative_mode,
)


def test_resolve_legacy_narrative_mode_alias_linear() -> None:
    resolved = resolve_legacy_narrative_mode("linear")
    assert resolved == SimulationMode.LINEAR_TIMELAPSE


def test_resolve_legacy_narrative_mode_invalid_fallback() -> None:
    resolved = resolve_legacy_narrative_mode("totally_unknown_mode")
    assert resolved == SimulationMode.METHODICAL_CONSTRUCTION


def test_create_narrative_accepts_legacy_string_mode() -> None:
    narrative = create_narrative(
        layers=[],
        classifications={},
        simulation_mode="organic",
    )
    assert narrative.simulation_mode == SimulationMode.ORGANIC_SESSION
    assert "mode:organic_session" in narrative.tags
