"""
Module: save_manifest.py

Tujuan:
    Manifest dict + output path → Persisted manifest file

Masalah:
    Manifest must be saved as JSON with proper formatting and error handling

Solusi:
    Writes manifest dict to JSON file with pretty-printing, atomic write, and error recovery
"""

from __future__ import annotations

import os

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    CompositorManifest,
)
from src.core._02_capabilities._05_system import write_text


def save_manifest(manifest: CompositorManifest, output_path: str) -> str:
    """
    Save manifest to JSON file.

    Args:
        manifest: CompositorManifest to save.
        output_path: Directory or full file path.

    Returns:
        Full path to saved manifest file.
    """
    if os.path.isdir(output_path):
        file_path = os.path.join(output_path, "manifest.json")
    else:
        file_path = output_path

    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    write_text(file_path, manifest.to_json())

    return file_path
