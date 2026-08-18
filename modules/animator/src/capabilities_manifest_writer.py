"""
Purpose: Reads scripting manifest and writes animator manifests to disk as JSON.
"""

import os
import json
from datetime import datetime
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.animator.taxonomy_animator_vo import AnimatorManifestVO
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.animator.contract_manifest_writer_protocol import ManifestWriterProtocol


class ManifestWriter(ManifestWriterProtocol):
    """Capability for preserving manifest metadata and serializing animator data."""

    @staticmethod
    def read_scripting_manifest(file_path: FilePath) -> CompositorManifest:
        """Read a scripting manifest from disk."""
        if not os.path.exists(file_path.value):
            raise FileNotFoundError(f"Scripting manifest not found at {file_path.value}")
        with open(file_path.value, "r", encoding="utf-8") as f:
            data = json.load(f)
        return CompositorManifest(**data)

    @staticmethod
    def save_manifest(
        manifest: AnimatorManifestVO,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Serialize and save animator manifest to disk."""
        if output_path is None or not output_path.value:
            if psd_path:
                psd_filename = os.path.splitext(os.path.basename(psd_path))[0]
                file_path = os.path.join(
                    str(XDGPaths.data_dir()),
                    "manifest",
                    f"animator-manifest-{psd_filename}.json",
                )
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = os.path.join(
                    str(XDGPaths.data_dir()),
                    "manifest",
                    f"animator-manifest-{timestamp}.json",
                )
        else:
            path_val = output_path.value
            if os.path.isdir(path_val):
                if psd_path:
                    psd_filename = os.path.splitext(os.path.basename(psd_path))[0]
                    file_path = os.path.join(path_val, f"animator-manifest-{psd_filename}.json")
                else:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    file_path = os.path.join(path_val, f"animator-manifest-{timestamp}.json")
            else:
                file_path = path_val

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(manifest.to_json())

        return FilePath(value=file_path)
