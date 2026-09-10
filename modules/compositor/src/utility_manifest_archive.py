"""Stateless manifest archival utility function."""

from __future__ import annotations

import shutil
from pathlib import Path

from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


def archive_run_manifests(
    source_path: Path,
    scripting_manifest_path: Path,
    animator_manifest_path: Path,
    target_dir: Path | None = None,
) -> None:
    """Copy run manifests into the per-PSD XDG manifest folder."""
    if target_dir is not None:
        manifests_dir = (
            target_dir if target_dir.name == "manifest" else target_dir / "manifest"
        )
    else:
        manifests_dir = XDGPaths.psd_output_dir(source_path.stem) / "manifest"
    manifests_dir.mkdir(parents=True, exist_ok=True)
    for src, name in (
        (scripting_manifest_path, f"scripting-manifest-{source_path.stem}.json"),
        (animator_manifest_path, f"animator-manifest-{source_path.stem}.json"),
    ):
        dst = manifests_dir / name
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)


__all__ = [
    "archive_run_manifests",
]
