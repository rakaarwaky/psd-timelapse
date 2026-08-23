"""
Purpose: Reads scripting manifest and writes animator manifests to disk as JSON.
"""

import json
import os
from datetime import UTC, datetime
from typing import cast

from modules.shared.src.animator.contract_manifest_writer_protocol import (
    ManifestWriterProtocol,
)
from modules.shared.src.animator.taxonomy_animator_vo import AnimatorManifestVO
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


class ManifestWriter(ManifestWriterProtocol):
    """Capability for preserving manifest metadata and serializing animator data."""

    @staticmethod
    def read_scripting_manifest(file_path: FilePath) -> ScriptingManifest:
        """Read a scripting manifest from disk, validating its schema."""
        if not os.path.exists(file_path.value):
            raise FileNotFoundError(
                f"Scripting manifest not found at {file_path.value}"
            )
        with open(file_path.value, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Scripting manifest is not valid JSON: {file_path.value} "
                    f"({error.msg}, line {error.lineno})"
                ) from error
        try:
            layers = [
                ManifestWriter._deserialize_layer(layer)
                for layer in data["layers"]
            ]
            return ScriptingManifest(
                psd_path=data.get("psd_path"),
                total_frames=data["total_frames"],
                fps=data["fps"],
                duration_seconds=data["duration_seconds"],
                layers=layers,
            )
        except (KeyError, TypeError) as error:
            raise ValueError(
                f"Scripting manifest schema mismatch in {file_path.value}: "
                f"missing or malformed field {error}"
            ) from error

    @staticmethod
    def _deserialize_layer(payload: dict[str, object]) -> LayerManifest:
        """Reconstruct one mandatory bounds-bearing Scripting layer."""
        bounds_payload = payload["bounds"]
        if not isinstance(bounds_payload, dict):
            raise TypeError("Manifest layer bounds must be an object")
        visible_range = payload["visible_range"]
        if not isinstance(visible_range, list) or len(visible_range) != 2:
            raise TypeError("Manifest layer visible_range must contain two frames")
        typed_range = cast(list[int], visible_range)
        return LayerManifest(
            id=cast(str, payload["id"]),
            name=cast(str, payload["name"]),
            bounds=Rect2D(**cast(dict[str, float], bounds_payload)),
            visible=bool(payload.get("visible", True)),
            sequence_folder=cast(str, payload["sequence_folder"]),
            animation_type=cast(str, payload["animation_type"]),
            motion=cast(str, payload["motion"]),
            source_direction=cast(str, payload["source_direction"]),
            visible_range=(typed_range[0], typed_range[1]),
            duration=cast(float, payload["duration"]),
            clip_duration=cast(float, payload["clip_duration"]),
        )

    @staticmethod
    def create_animator_manifest(
        manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Serialize and save animator manifest to disk."""
        psd_value = psd_path.value if psd_path is not None else None
        if output_path is None or not output_path.value:
            if psd_value:
                psd_filename = os.path.splitext(os.path.basename(psd_value))[0]
                file_path = os.path.join(
                    str(XDGPaths.data_dir()),
                    "manifest",
                    f"animator-manifest-{psd_filename}.json",
                )
            else:
                timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
                file_path = os.path.join(
                    str(XDGPaths.data_dir()),
                    "manifest",
                    f"animator-manifest-{timestamp}.json",
                )
        else:
            path_val = output_path.value
            if os.path.isdir(path_val):
                if psd_value:
                    psd_filename = os.path.splitext(os.path.basename(psd_value))[0]
                    file_path = os.path.join(
                        path_val, f"animator-manifest-{psd_filename}.json"
                    )
                else:
                    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
                    file_path = os.path.join(
                        path_val, f"animator-manifest-{timestamp}.json"
                    )
            else:
                file_path = path_val

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(manifest.to_json())

        return FilePath(value=file_path)
