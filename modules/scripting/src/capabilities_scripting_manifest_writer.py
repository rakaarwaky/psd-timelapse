"""
Purpose: Adapts manifest/script writing I/O — writes CompositorManifest and LayerManifest to disk.
"""

import os
from collections.abc import Mapping
from datetime import UTC, datetime

from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameRate, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    CompositorManifest,
    LayerManifest,
)
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO
from modules.shared.src.common.taxonomy_xdg_paths_vo import OutputPaths, XDGPaths
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.scripting.contract_manifest_writer_protocol import (
    ManifestWriterProtocol,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
)
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerNameMapVO,
    OutputPaths,
    TimelineAction,
)


class AdapterScriptingManifestWriter(ManifestWriterProtocol):
    """Infrastructure writer implementation for manifests and scripts.

    Handles low-level file write operations and directory creation.
    Uses XDG Base Directory Specification for Linux compliance.
    """

    def __init__(self):
        """Initialize with XDG directories."""
        XDGPaths.ensure_dirs()

    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        fps: FrameRate | None = None,
        layer_names: Mapping[str, str] | LayerNameMapVO | None = None,
        psd_path: str | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
    ) -> CompositorManifest:
        """Generate a compositor manifest from a timeline."""
        fps_val = float(fps.fps) if fps is not None else float(DEFAULT_FPS)
        names = (
            layer_names.data if isinstance(layer_names, LayerNameMapVO) else layer_names
        )
        visibility = (
            layer_visibility.data
            if isinstance(layer_visibility, LayerNameMapVO)
            else layer_visibility
        )
        total_duration = timeline.total_duration
        total_frames = int(total_duration * fps_val)

        layer_actions: dict[str, list[TimelineAction]] = {}
        for action in timeline.actions:
            lid = str(action.layer_id)
            if lid not in layer_actions:
                layer_actions[lid] = []
            layer_actions[lid].append(action)

        layers = [
            self._build_layer_manifest(
                layer_id, actions, fps_val, total_frames, total_duration, names, visibility, layer_bounds
            )
            for layer_id, actions in layer_actions.items()
            if actions
        ]

        return CompositorManifest(
            psd_path=psd_path,
            total_frames=total_frames,
            fps=fps_val,
            duration_seconds=total_duration,
            layers=layers,
        )

    def _build_layer_manifest(
        self,
        layer_id: str,
        actions: list[TimelineAction],
        fps_val: float,
        total_frames: int,
        total_duration: float,
        names: Mapping[str, str] | None,
        visibility: Mapping[str, bool] | None,
        layer_bounds: Mapping[str, Rect2D],
    ) -> LayerManifest:
        """Assemble one layer's manifest entry from its timeline actions."""
        anim_type = actions[0].reveal_style.value.lower()
        motion_type = getattr(actions[0], "motion", "")
        source_direction_type = getattr(actions[0], "source_direction", "") or "center"
        folder_name = layer_id.replace(" ", "_").replace("/", "_").lower()
        layer_name = names.get(layer_id, layer_id) if names else layer_id

        if anim_type == "none":
            # Static layer (e.g. background): visible for the whole timeline.
            start_frame, end_frame = 0, total_frames
            layer_duration = total_duration
            clip_duration = 0.0
        else:
            min_start = min(a.start_time for a in actions)
            reveal_end = max(a.start_time + a.duration for a in actions)
            clip_duration = max(
                float(getattr(action, "clip_duration", 0.0)) for action in actions
            )
            max_end = reveal_end + clip_duration
            start_frame = int(min_start * fps_val)
            end_frame = int(max_end * fps_val)
            layer_duration = reveal_end - min_start
        return LayerManifest(
            id=layer_id,
            name=layer_name,
            bounds=layer_bounds[layer_id],
            visible=bool(visibility.get(layer_id, True)) if visibility else True,
            sequence_folder=f"{folder_name}/",
            animation_type=anim_type,
            motion=motion_type,
            source_direction=source_direction_type,
            visible_range=(start_frame, end_frame),
            duration=round(layer_duration, 3),
            clip_duration=round(clip_duration, 3),
        )

    def save_manifest(
        self,
        manifest: CompositorManifest,
        output_path: FilePath | ManifestPathVO | str | None = None,
        psd_path: str | None = None,
    ) -> FilePath:
        """Persist a compositor manifest to disk and return the written path.

        Uses XDG data directory as default if no output_path specified:
        ~/.local/share/psd-timelapse/manifest/scripting-manifest-<timestamp>.json
        """
        if output_path is None:
            # Use XDG data directory as default
            if psd_path:
                psd_filename = os.path.splitext(os.path.basename(psd_path))[0]
                file_path = str(
                    XDGPaths.data_dir()
                    / "manifest"
                    / f"scripting-manifest-{psd_filename}.json"
                )
            else:
                file_path = str(OutputPaths.manifest_path())
        else:
            path_val = (
                output_path.value
                if isinstance(output_path, (FilePath, ManifestPathVO))
                else output_path
            )
            if os.path.isdir(path_val):
                if psd_path:
                    psd_filename = os.path.splitext(os.path.basename(psd_path))[0]
                    file_path = os.path.join(
                        path_val, f"scripting-manifest-{psd_filename}.json"
                    )
                else:
                    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
                    file_path = os.path.join(
                        path_val, f"scripting-manifest-{timestamp}.json"
                    )
            else:
                file_path = path_val

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write(manifest.to_json())

        return FilePath(value=file_path)
