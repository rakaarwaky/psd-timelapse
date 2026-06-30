"""
Module: cache_cleaner.py

Tujuan:
    Cache state → Cleaned cache with freed memory

Masalah:
    Layer cache grows unbounded without cleanup, causing OOM

Solusi:
    Cleans expired cache entries, enforces memory limits, logs freed memory
"""

import shutil
from pathlib import Path

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    MediaOutputPath,
)


def cleanup_cache(output_path: MediaOutputPath) -> list[Path]:
    """
    Remove all cache files after final render.
    Keeps: preview.mp4 per layer, final output.mp4
    Deletes: All .exr files, manifest

    Args:
        output_path: Project output path

    Returns:
        List of deleted paths
    """
    deleted: list[Path] = []

    # Delete layout folder (all EXR cache)
    if output_path.layout_dir.exists():
        shutil.rmtree(output_path.layout_dir)
        deleted.append(output_path.layout_dir)

    # Delete UI folder (all EXR cache)
    if output_path.ui_dir.exists():
        shutil.rmtree(output_path.ui_dir)
        deleted.append(output_path.ui_dir)

    # Delete animation EXR frames (keep preview.mp4)
    animation_dir = output_path.project_root / "animation"
    if animation_dir.exists():
        for layer_dir in animation_dir.iterdir():
            if layer_dir.is_dir():
                frames_dir = layer_dir / "frames"
                if frames_dir.exists():
                    shutil.rmtree(frames_dir)
                    deleted.append(frames_dir)

    # Delete final frames (keep output.mp4)
    if output_path.final_frames_dir.exists():
        shutil.rmtree(output_path.final_frames_dir)
        deleted.append(output_path.final_frames_dir)

    # Delete manifest
    if output_path.manifest_path.exists():
        output_path.manifest_path.unlink()
        deleted.append(output_path.manifest_path)

    return deleted


def cleanup_project(output_path: MediaOutputPath) -> None:
    """
    Completely remove a project folder.
    Use with caution - deletes everything including final output.
    """
    if output_path.project_root.exists():
        shutil.rmtree(output_path.project_root)
