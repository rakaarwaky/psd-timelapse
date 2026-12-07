"""
Purpose: Reads scripting manifest and writes animator manifests to disk as JSON.
"""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from modules.animator.src.contract_animator_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.utility_common_filesystem import (
    manifest_timestamp,
)
from modules.shared.src.taxonomy_animator_error import AnimatorManifestError
from modules.shared.src.taxonomy_animator_vo import AnimatorManifestVO


# ─── Block 1: Module Declaration ───
class ManifestWriter(IManifestWriterProtocol):
    """Capability for preserving manifest metadata and serializing animator data."""

    # ─── Block 2: Module Contract ───
    @staticmethod
    def read_scripting_manifest(file_path: FilePath) -> ScriptingManifest:
        """Read a scripting manifest from disk, validating its schema."""
        try:
            with open(file_path.value, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError as error:
            raise AnimatorManifestError(
                f"Scripting manifest not found at {file_path.value}"
            ) from error
        except json.JSONDecodeError as error:
            raise AnimatorManifestError(
                f"Scripting manifest is not valid JSON: {file_path.value} "
                f"({error.msg}, line {error.lineno})"
            ) from error
        try:
            layers = [
                ManifestWriter._deserialize_layer(layer) for layer in data["layers"]
            ]
            return ScriptingManifest(
                psd_path=data.get("psd_path"),
                total_frames=data["total_frames"],
                fps=data["fps"],
                duration_seconds=data["duration_seconds"],
                layers=layers,
            )
        except (KeyError, TypeError) as error:
            raise AnimatorManifestError(
                f"Scripting manifest schema mismatch in {file_path.value}: "
                f"missing or malformed field {error}"
            ) from error

    # ─── Block 3: Module Helpers ───
    @staticmethod
    def _require_typed(
        payload: dict[str, object], key: str, expected: type | tuple[type, ...]
    ) -> object:
        """Fetch one field and enforce its runtime type (FR-003 schema gate)."""
        if key not in payload:
            raise KeyError(key)
        value = payload[key]
        if isinstance(value, bool) or not isinstance(value, expected):
            expected_name = (
                " or ".join(item.__name__ for item in expected)
                if isinstance(expected, tuple)
                else expected.__name__
            )
            raise TypeError(
                f"Manifest layer field '{key}' must be {expected_name}, "
                f"got {type(value).__name__}"
            )
        return value

    @staticmethod
    def _deserialize_layer(payload: dict[str, object]) -> LayerManifest:
        """Reconstruct one mandatory bounds-bearing Scripting layer."""
        bounds_payload = cast(
            dict[str, object],
            ManifestWriter._require_typed(payload, "bounds", dict),
        )
        for numeric_key in ("x", "y", "width", "height"):
            ManifestWriter._require_typed(bounds_payload, numeric_key, (int, float))

        visible_range = cast(
            list[object],
            ManifestWriter._require_typed(payload, "visible_range", list),
        )
        if len(visible_range) != 2:
            raise TypeError("Manifest layer visible_range must contain two frames")
        for frame in visible_range:
            ManifestWriter._require_typed({"frame": frame}, "frame", int)

        # FR-003 gate for the two new optional fields: absent values keep
        # their defaults, but a *present* malformed value fails fast here
        # instead of reaching the renderer's Path()/Image.open().
        blend_mode = payload.get("blend_mode", "normal")
        if not isinstance(blend_mode, str):
            raise AnimatorManifestError(
                "Manifest layer field 'blend_mode' must be str, "
                f"got {type(blend_mode).__name__}"
            )
        mask_texture_path = payload.get("mask_texture_path")
        if mask_texture_path is not None and not isinstance(mask_texture_path, str):
            raise AnimatorManifestError(
                "Manifest layer field 'mask_texture_path' must be str or None, "
                f"got {type(mask_texture_path).__name__}"
            )

        return LayerManifest(
            id=cast(str, ManifestWriter._require_typed(payload, "id", str)),
            name=cast(str, ManifestWriter._require_typed(payload, "name", str)),
            bounds=Rect2D(
                x=float(cast(int | float, bounds_payload["x"])),
                y=float(cast(int | float, bounds_payload["y"])),
                width=float(cast(int | float, bounds_payload["width"])),
                height=float(cast(int | float, bounds_payload["height"])),
            ),
            visible=bool(payload.get("visible", True)),
            sequence_folder=cast(
                str,
                ManifestWriter._require_typed(payload, "sequence_folder", str),
            ),
            animation_type=cast(
                str,
                ManifestWriter._require_typed(payload, "animation_type", str),
            ),
            motion=cast(str, ManifestWriter._require_typed(payload, "motion", str)),
            source_direction=cast(
                str,
                ManifestWriter._require_typed(payload, "source_direction", str),
            ),
            visible_range=(
                int(cast(int, visible_range[0])),
                int(cast(int, visible_range[1])),
            ),
            duration=float(
                cast(
                    int | float,
                    ManifestWriter._require_typed(payload, "duration", (int, float)),
                )
            ),
            clip_duration=float(
                cast(
                    int | float,
                    ManifestWriter._require_typed(
                        payload, "clip_duration", (int, float)
                    ),
                )
            ),
            blend_mode=blend_mode,
            mask_texture_path=mask_texture_path,
        )

    @staticmethod
    def create_animator_manifest(
        manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        run_timestamp: str | None = None,
    ) -> FilePath:
        """Serialize and save animator manifest to disk.

        Uses the per-PSD XDG layout when no output_path is specified:
        ~/.local/share/psd-timelapse/<psd-stem>-<run-timestamp>/manifest/animator-manifest.json
        Existing files with the same name are overwritten.
        """
        psd_value = psd_path.value if psd_path is not None else None
        file_path: Path
        if output_path is None or not output_path.value:
            if psd_value:
                psd_filename = os.path.splitext(os.path.basename(psd_value))[0]
                file_path = (
                    XDGPaths.psd_output_dir(psd_filename, timestamp=run_timestamp)
                    / "manifest"
                    / "animator-manifest.json"
                )
            else:
                timestamp = run_timestamp or manifest_timestamp()
                file_path = XDGPaths.manifest_dir() / (
                    f"animator-manifest-{timestamp}.json"
                )
        else:
            path_val = output_path.value
            if os.path.isdir(path_val):
                if psd_value:
                    psd_filename = os.path.splitext(os.path.basename(psd_value))[0]
                    file_path = (
                        Path(path_val) / f"animator-manifest-{psd_filename}.json"
                    )
                else:
                    timestamp = run_timestamp or datetime.now(UTC).strftime(
                        "%Y%m%d_%H%M%S"
                    )
                    file_path = Path(path_val) / f"animator-manifest-{timestamp}.json"
            else:
                file_path = Path(path_val)

        directory = os.path.dirname(file_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(manifest.to_json())

        return FilePath(value=str(file_path))
