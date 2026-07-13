"""Animator infrastructure — animator manifest writer."""

import os
from datetime import datetime
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_xdg_paths import XDGPaths
from modules.shared.src.animator.taxonomy_animator_manifest_vo import AnimatorManifestVO
from modules.shared.src.animator.contract_animator_manifest_writer_port import (
    AnimatorManifestWriterPort as _port_animator_manifest_writer,
)


class AdapterAnimatorManifestWriter(_port_animator_manifest_writer):
    """Infrastructure implementation of the animator manifest writer.

    Handles serializing and saving AnimatorManifestVO payloads to JSON files.
    """

    def save_manifest(
        self, manifest: AnimatorManifestVO, output_path: Optional[FilePath] = None
    ) -> FilePath:
        """Serialize and save animator manifest to output_path or default system path.

        Default path layout:
        ~/.local/share/psd-timelapse/manifest/animator-manifest-<timestamp>.json
        """
        if output_path is None or not output_path.value:
            # Use default XDG data directory manifest folder
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = os.path.join(
                str(XDGPaths.data_dir()),
                "manifest",
                f"animator-manifest-{timestamp}.json",
            )
        else:
            path_val = output_path.value
            if os.path.isdir(path_val):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = os.path.join(
                    path_val, f"animator-manifest-{timestamp}.json"
                )
            else:
                file_path = path_val

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(manifest.to_json())

        return FilePath(value=file_path)
