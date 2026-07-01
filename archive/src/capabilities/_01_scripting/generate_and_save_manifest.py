"""
Module: generate_and_save_manifest.py

Tujuan:
    Timeline + Actions → Generated and saved project manifest file

Masalah:
    Manifest needs both generation and persistence in a single atomic operation

Solusi:
    Generates manifest from timeline/actions, writes to disk atomically with error handling
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    CompositorManifest,
    TimelineEntity,
)
from src.core._02_capabilities._01_scripting._03_generation.generate_manifest import (
    generate_manifest,
)
from src.core._02_capabilities._01_scripting._03_generation.save_manifest import (
    save_manifest,
)


def generate_and_save_manifest(
    timeline: TimelineEntity,
    output_path: str,
    fps: int = 24,
    layer_names: dict[str, Any] | None = None,
) -> tuple[CompositorManifest, str]:
    """
    Generate and save manifest in one call.

    Returns:
        Tuple of (manifest, file_path).
    """
    manifest = generate_manifest(timeline, fps, layer_names)
    file_path = save_manifest(manifest, output_path)
    return manifest, file_path
