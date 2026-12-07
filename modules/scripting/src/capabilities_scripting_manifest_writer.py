"""
Purpose: Adapts manifest/script writing I/O — writes ScriptingManifest and LayerManifest to disk.
"""

import os
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime

from modules.scripting.src.contract_scripting_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameRate, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.utility_common_filesystem import (
    manifest_timestamp,
)
from modules.shared.src.taxonomy_scripting_constant import (
    DEFAULT_FPS,
)
from modules.shared.src.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.taxonomy_scripting_vo import (
    LayerNameMapVO,
    ManifestContextVO,
    TimelineAction,
)


# ─── Block 1: Module Declaration ───
class CapabilitiesScriptingManifestWriter(IManifestWriterProtocol):
    """Infrastructure writer implementation for manifests and scripts.

    Handles low-level file write operations and directory creation.
    Uses XDG Base Directory Specification for Linux compliance.
    """

    # ─── Block 2: Module Contract ───
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        fps: FrameRate | None = None,
        layer_names: Mapping[str, str] | LayerNameMapVO | None = None,
        psd_path: str | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
        layer_blend_modes: Mapping[str, str] | None = None,
        layer_mask_paths: Mapping[str, str] | None = None,
    ) -> ScriptingManifest:
        """Build a scripting manifest from a timeline."""
        fps_val = float(fps.fps) if fps is not None else float(DEFAULT_FPS)
        # The configured timeline duration carries the intro hold for a
        # reveal-free (background-only) sequence, where the action boundaries
        # alone would total zero frames.
        total_duration = max(timeline.duration, timeline.total_duration)
        context = ManifestContextVO(
            fps=fps_val,
            # round(), not int(): accumulated second values carry float error
            # (e.g. 8.2 * 30 == 245.999...), and truncating would shift a
            # shot boundary down a frame.
            total_frames=round(total_duration * fps_val),
            total_duration=total_duration,
            names=self._name_mapping(layer_names),
            visibility=self._visibility_mapping(layer_visibility),
            layer_bounds=layer_bounds,
            blend_modes=layer_blend_modes,
            mask_paths=layer_mask_paths,
        )
        layers = [
            self._build_layer_manifest(layer_id, actions, context)
            for layer_id, actions in self._actions_by_layer(timeline.actions).items()
            if actions
        ]

        return ScriptingManifest(
            psd_path=psd_path,
            total_frames=context.total_frames,
            fps=context.fps,
            duration_seconds=context.total_duration,
            layers=layers,
        )

    def create_scripting_manifest(
        self,
        manifest: ScriptingManifest,
        output_path: FilePath | ManifestPathVO | str | None = None,
        psd_path: str | None = None,
    ) -> FilePath:
        """Create the scripting manifest file on disk and return its written path.

        Uses the per-PSD XDG layout when no output_path is specified:
        ~/.local/share/psd-timelapse/<psd-stem>/manifest/scripting-manifest.json
        Existing files with the same name are overwritten.
        """
        file_path = self._resolve_output_file(output_path, psd_path)

        directory = os.path.dirname(file_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write(manifest.to_json())

        return FilePath(value=file_path)

    # ─── Block 3: Module Helpers ───
    @staticmethod
    def _name_mapping(
        value: Mapping[str, str] | LayerNameMapVO | None,
    ) -> Mapping[str, str] | None:
        """Return the raw name mapping behind optional wrappers."""
        if isinstance(value, LayerNameMapVO):
            return value.data
        return value

    @staticmethod
    def _visibility_mapping(
        value: Mapping[str, bool] | None,
    ) -> Mapping[str, bool] | None:
        """Return the raw visibility mapping."""
        return value

    @staticmethod
    def _actions_by_layer(
        actions: Iterable[TimelineAction],
    ) -> dict[str, list[TimelineAction]]:
        """Group timeline actions by their layer identifier."""
        grouped: dict[str, list[TimelineAction]] = {}
        for action in actions:
            grouped.setdefault(str(action.layer_id), []).append(action)
        return grouped

    def _build_layer_manifest(
        self,
        layer_id: str,
        actions: list[TimelineAction],
        context: ManifestContextVO,
    ) -> LayerManifest:
        """Assemble one layer's manifest entry from its timeline actions."""
        first = actions[0]
        anim_type = first.reveal_style.value.lower()
        folder_name = layer_id.replace(" ", "_").replace("/", "_").lower()
        start_frame, end_frame, layer_duration, clip_duration = (
            self._static_window(context)
            if anim_type == "none"
            else self._animated_window(actions, context)
        )
        return LayerManifest(
            id=layer_id,
            name=self._display_name(layer_id, context),
            bounds=context.layer_bounds[layer_id],
            visible=self._is_visible(layer_id, context),
            sequence_folder=f"{folder_name}/",
            animation_type=anim_type,
            motion=getattr(first, "motion", ""),
            source_direction=getattr(first, "source_direction", "") or "center",
            visible_range=(start_frame, end_frame),
            duration=round(layer_duration, 3),
            clip_duration=round(clip_duration, 3),
            blend_mode=(
                context.blend_modes.get(layer_id, "normal")
                if context.blend_modes is not None
                else "normal"
            ),
            mask_texture_path=(
                context.mask_paths.get(layer_id)
                if context.mask_paths is not None
                else None
            ),
        )

    @staticmethod
    def _display_name(layer_id: str, context: ManifestContextVO) -> str:
        """Resolve the display name for one layer."""
        return context.names.get(layer_id, layer_id) if context.names else layer_id

    @staticmethod
    def _is_visible(layer_id: str, context: ManifestContextVO) -> bool:
        """Resolve the default visibility for one layer."""
        return (
            bool(context.visibility.get(layer_id, True)) if context.visibility else True
        )

    @staticmethod
    def _static_window(
        context: ManifestContextVO,
    ) -> tuple[int, int, float, float]:
        """Return the full-timeline window used by static layers."""
        return 0, context.total_frames, context.total_duration, 0.0

    @staticmethod
    def _animated_window(
        actions: list[TimelineAction], context: ManifestContextVO
    ) -> tuple[int, int, float, float]:
        """Return the reveal window spanned by one animated layer's actions."""
        min_start = min(action.start_time for action in actions)
        reveal_end = max(action.start_time + action.duration for action in actions)
        clip_duration = max(
            float(getattr(action, "clip_duration", 0.0)) for action in actions
        )
        window_end = reveal_end + clip_duration
        # round() for the same float-error reason as total_frames above.
        return (
            round(min_start * context.fps),
            round(window_end * context.fps),
            reveal_end - min_start,
            clip_duration,
        )

    @classmethod
    def _resolve_output_file(
        cls,
        output_path: FilePath | ManifestPathVO | str | None,
        psd_path: str | None,
    ) -> str:
        """Resolve the concrete manifest destination path."""
        if output_path is None:
            return cls._default_manifest_file(psd_path)
        path_val = (
            output_path.value
            if isinstance(output_path, (FilePath, ManifestPathVO))
            else output_path
        )
        if os.path.isdir(path_val):
            return cls._directory_manifest_file(path_val, psd_path)
        return path_val

    @staticmethod
    def _default_manifest_file(psd_path: str | None) -> str:
        """Return the XDG default manifest path for one PSD source.

        Layout: <data_dir>/<psd-stem>/manifest/scripting-manifest.json
        (per-PSD folder; the filename carries no stem because the parent
        folder already identifies the PSD).
        """
        if psd_path:
            stem = os.path.splitext(os.path.basename(psd_path))[0]
            return str(
                XDGPaths.psd_output_dir(stem) / "manifest" / "scripting-manifest.json"
            )
        return str(
            XDGPaths.manifest_dir() / f"scripting-manifest-{manifest_timestamp()}.json"
        )

    @staticmethod
    def _directory_manifest_file(directory: str, psd_path: str | None) -> str:
        """Return a manifest file path placed inside one directory."""
        if psd_path:
            stem = os.path.splitext(os.path.basename(psd_path))[0]
            return os.path.join(directory, f"scripting-manifest-{stem}.json")
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        return os.path.join(directory, f"scripting-manifest-{timestamp}.json")
