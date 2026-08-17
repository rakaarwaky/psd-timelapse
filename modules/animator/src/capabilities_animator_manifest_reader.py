"""
Purpose: Reads and parses scripting manifests from disk for the animator module.
"""

import json
import os
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import (
    CompositorManifest,
    LayerManifest,
)
from modules.shared.src.animator.contract_animator_manifest_reader_protocol import (
    AnimatorManifestReaderPort,
)

class AdapterAnimatorManifestReader(AnimatorManifestReaderPort):
    """Infrastructure implementation of the animator manifest reader.

    Locates, reads, and parses the scripting compositor manifest.
    """

    def find_manifest(self, search_dir: Optional[FilePath] = None) -> FilePath:
        """Find the latest scripting manifest.

        Scans:
        1. The provided search_dir (if given).
        2. Workspace `./manifest/` directory relative to current working directory.
        3. Standard XDG data directory (`~/.local/share/psd-timelapse/manifest/`).

        Files must match pattern `scripting-manifest-*.json`.
        Returns the newest manifest sorted alphabetically/by modification time.
        """
        search_paths = []
        if search_dir and search_dir.value:
            if os.path.isfile(search_dir.value):
                return FilePath(value=search_dir.value)
            search_paths.append(search_dir.value)

        # Local workspace directory
        search_paths.append(os.path.join(os.getcwd(), "manifest"))

        # XDG directory
        try:
            search_paths.append(os.path.join(str(XDGPaths.data_dir()), "manifest"))
        except Exception:
            search_paths = search_paths

        candidates = []
        for path in search_paths:
            if not path or not os.path.exists(path) or not os.path.isdir(path):
                continue
            for entry in os.listdir(path):
                if entry.startswith("scripting-manifest-") and entry.endswith(".json"):
                    candidates.append(os.path.join(path, entry))

        if not candidates:
            raise FileNotFoundError(
                "No scripting manifest file matching pattern 'scripting-manifest-*.json' found in search directories."
            )

        # Candidates are named with timestamp. Alphabetical sort naturally sorts by time.
        candidates.sort(reverse=True)
        return FilePath(value=candidates[0])

    def read_manifest(self, file_path: FilePath) -> CompositorManifest:
        """Read and parse scripting manifest from the given path."""
        if not file_path.value or not os.path.exists(file_path.value):
            raise FileNotFoundError(
                f"Scripting manifest file not found at: {file_path.value}"
            )

        with open(file_path.value, "r", encoding="utf-8") as f:
            data = json.load(f)

        raw_layers = data.get("layers", [])
        layers = []
        for rl in raw_layers:
            layers.append(
                LayerManifest(
                    id=rl.get("id", ""),
                    name=rl.get("name", ""),
                    sequence_folder=rl.get("sequence_folder", ""),
                    animation_type=rl.get("animation_type", ""),
                    motion=rl.get("motion", ""),
                    source_direction=rl.get("source_direction", ""),
                    visible_range=tuple(rl.get("visible_range", [0, 0])),
                    duration=float(rl.get("duration", 0.0)),
                    clip_duration=float(rl.get("clip_duration", 0.0)),
                )
            )

        return CompositorManifest(
            psd_path=data.get("psd_path"),
            total_frames=int(data.get("total_frames", 0)),
            fps=float(data.get("fps", 30.0)),
            duration_seconds=float(data.get("duration_seconds", 0.0)),
            layers=layers,
        )
