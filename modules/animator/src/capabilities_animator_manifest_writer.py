"""
Purpose: Writes animator manifests to disk as JSON.
"""

import math
import os
from datetime import datetime
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe
from modules.shared.src.animator.taxonomy_animator_manifest_vo import (
    AnimatorManifestVO,
    AnimatorLayerManifestVO,
    MotionKeyframeVO,
    BrushKeyframeVO,
    DragKeyframeVO,
)
from modules.shared.src.animator.contract_animator_manifest_writer_protocol import (
    AnimatorManifestWriterPort,
)

from modules.shared.src.animator.taxonomy_animator_constant import (
    BRUSH_SIZE_BASE,
    BRUSH_SIZE_PROGRESS_SCALE,
    CANVAS_CENTER_X,
    CANVAS_CENTER_Y,
    OFFSCREEN_BOTTOM,
    OFFSCREEN_LEFT,
    OFFSCREEN_RIGHT,
    OFFSCREEN_TOP,
    OPACITY_FULL,
    ZOOM_DEFAULT_LEVEL,
)
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest

def _cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
    inverse = 1.0 - t
    return 3.0 * inverse * inverse * t * p1 + 3.0 * inverse * t * t * p2 + t * t * t


def _silk_ease(progress: float) -> float:
    """Evaluate cubic-bezier(0.45, 0.05, 0.15, 1) without CSS/runtime dependencies."""
    clamped = min(max(progress, 0.0), 1.0)
    if clamped <= 0.0:
        return 0.0
    if clamped >= 1.0:
        return 1.0
    low = 0.0
    high = 1.0
    for _ in range(16):
        midpoint = (low + high) / 2.0
        x = _cubic_bezier_axis(midpoint, 0.45, 0.15)
        if x < clamped:
            low = midpoint
        else:
            high = midpoint
    parameter = (low + high) / 2.0
    return _cubic_bezier_axis(parameter, 0.05, 1.0)


def _apply_drag_arc(
    start_x: float,
    start_y: float,
    target_x: float,
    target_y: float,
    progress: float,
    source: str,
) -> tuple[float, float]:
    arc_strength = min(120.0, math.hypot(target_x - start_x, target_y - start_y) * 0.035)
    arc = math.sin(math.pi * progress) * arc_strength
    x = start_x + (target_x - start_x) * progress
    y = start_y + (target_y - start_y) * progress
    if source in ("left", "right"):
        y += arc
    else:
        x += arc
    return x, y


class AdapterAnimatorManifestWriter(AnimatorManifestWriterPort):
    """Infrastructure implementation of the animator manifest writer.

    Handles serializing and saving AnimatorManifestVO payloads to JSON files.
    """

    def generate_manifest(
        self, scripting_manifest: CompositorManifest
    ) -> AnimatorManifestVO:
        """Generate animator manifest from scripting manifest."""
        layers_keyframes = {}
        fps = scripting_manifest.fps
        total_frames = scripting_manifest.total_frames
        duration_seconds = scripting_manifest.duration_seconds

        for layer in scripting_manifest.layers:
            layer_id = layer.id
            anim_type = layer.animation_type
            start_frame, end_frame = layer.visible_range
            clip_duration = float(getattr(layer, "clip_duration", 0.0))
            clip_frame_count = int(round(clip_duration * fps))
            reveal_end_frame = end_frame - clip_frame_count
            
            motion_kfs = []
            brush_kfs = []
            drag_kfs = []

            # Generate keyframes frame-by-frame for the active range
            for frame in range(start_frame, end_frame + 1):
                # Calculate reveal progress (0.0 to 1.0); clip frames hold 1.0.
                if reveal_end_frame > start_frame:
                    progress = (frame - start_frame) / (reveal_end_frame - start_frame)
                else:
                    progress = 1.0
                progress = min(max(progress, 0.0), 1.0)
                eased_progress = _silk_ease(progress)

                # Default/fallback positioning
                x = CANVAS_CENTER_X
                y = CANVAS_CENTER_Y

                if anim_type == "brush":
                    # Brush progress controls the reveal mask, never layer opacity.
                    brush_kfs.append(
                        BrushKeyframeVO(
                            frame=frame,
                            pressure=float(eased_progress),
                            size=float(BRUSH_SIZE_BASE + eased_progress * BRUSH_SIZE_PROGRESS_SCALE),
                            opacity=OPACITY_FULL,
                        )
                    )
                    motion_kfs.append(
                        MotionKeyframeVO(
                            frame=frame,
                            x=x,
                            y=y,
                            opacity=OPACITY_FULL,
                        )
                    )
                elif anim_type == "drag":
                    # Simulated drag slide-in from edge based on source_direction
                    source = layer.source_direction or "top"
                    start_x, start_y = CANVAS_CENTER_X, CANVAS_CENTER_Y
                    if source == "left":
                        start_x = OFFSCREEN_LEFT
                    elif source == "right":
                        start_x = OFFSCREEN_RIGHT
                    elif source == "top":
                        start_y = OFFSCREEN_TOP
                    elif source == "bottom":
                        start_y = OFFSCREEN_BOTTOM
                        layer_name = str(getattr(layer, "name", "")).lower()
                        if "center" in layer_name:
                            start_y = CANVAS_CENTER_Y - 180.0

                    current_x, current_y = _apply_drag_arc(
                        start_x,
                        start_y,
                        x,
                        y,
                        eased_progress,
                        source,
                    )

                    drag_kfs.append(
                        DragKeyframeVO(
                            frame=frame,
                            x=current_x,
                            y=current_y,
                        )
                    )
                    motion_kfs.append(
                        MotionKeyframeVO(
                            frame=frame,
                            x=current_x,
                            y=current_y,
                            opacity=OPACITY_FULL,
                        )
                    )
                else:  # none / static
                    motion_kfs.append(
                        MotionKeyframeVO(
                            frame=frame,
                            x=x,
                            y=y,
                            opacity=OPACITY_FULL,
                        )
                    )

            layers_keyframes[layer_id] = AnimatorLayerManifestVO(
                layer_id=layer_id,
                motion_keyframes=motion_kfs,
                brush_keyframes=brush_kfs,
                drag_keyframes=drag_kfs,
            )

        # Simple default camera keyframe
        camera_kfs = [
            CameraKeyframe(frame=0, center_x=CANVAS_CENTER_X, center_y=CANVAS_CENTER_Y, zoom=ZOOM_DEFAULT_LEVEL)
        ]

        return AnimatorManifestVO(
            total_frames=total_frames,
            fps=fps,
            duration_seconds=duration_seconds,
            layers=layers_keyframes,
            camera_keyframes=camera_kfs,
        )

    def save_manifest(
        self,
        manifest: AnimatorManifestVO,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Serialize and save animator manifest to output_path or default system path.

        Default path layout:
        ~/.local/share/psd-timelapse/manifest/animator-manifest-<timestamp>.json
        """
        if output_path is None or not output_path.value:
            # Use default XDG data directory manifest folder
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
                    file_path = os.path.join(
                        path_val, f"animator-manifest-{psd_filename}.json"
                    )
                else:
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
