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


from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest


class AdapterAnimatorManifestWriter(_port_animator_manifest_writer):
    """Infrastructure implementation of the animator manifest writer.

    Handles serializing and saving AnimatorManifestVO payloads to JSON files.
    """

    def generate_manifest(
        self, scripting_manifest: CompositorManifest
    ) -> AnimatorManifestVO:
        """Generate animator manifest from scripting manifest."""
        from modules.shared.src.animator.taxonomy_animator_manifest_vo import (
            AnimatorLayerManifestVO,
            MotionKeyframeVO,
            BrushKeyframeVO,
            DragKeyframeVO,
        )
        from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe

        layers_keyframes = {}
        fps = scripting_manifest.fps
        total_frames = scripting_manifest.total_frames
        duration_seconds = scripting_manifest.duration_seconds

        for layer in scripting_manifest.layers:
            layer_id = layer.id
            anim_type = layer.animation_type
            start_frame, end_frame = layer.visible_range
            
            motion_kfs = []
            brush_kfs = []
            drag_kfs = []

            # Generate keyframes frame-by-frame for the active range
            for frame in range(start_frame, end_frame + 1):
                # Calculate progress (0.0 to 1.0)
                if end_frame > start_frame:
                    progress = (frame - start_frame) / (end_frame - start_frame)
                else:
                    progress = 1.0

                # Default/fallback positioning
                x = 960.0
                y = 540.0

                if anim_type == "brush":
                    # Simulated brush trace (pressure and size buildup, fade-in opacity)
                    brush_kfs.append(
                        BrushKeyframeVO(
                            frame=frame,
                            pressure=float(progress),
                            size=float(10.0 + progress * 10.0),
                            opacity=float(progress),
                        )
                    )
                    motion_kfs.append(
                        MotionKeyframeVO(
                            frame=frame,
                            x=x,
                            y=y,
                            opacity=float(progress),
                        )
                    )
                elif anim_type == "drag":
                    # Simulated drag slide-in from edge based on source_direction
                    source = layer.source_direction or "top"
                    start_x, start_y = 960.0, 540.0
                    if source == "left":
                        start_x = -500.0
                    elif source == "right":
                        start_x = 2420.0
                    elif source == "top":
                        start_y = -500.0
                    elif source == "bottom":
                        start_y = 1580.0

                    current_x = start_x + (x - start_x) * progress
                    current_y = start_y + (y - start_y) * progress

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
                            opacity=1.0,
                        )
                    )
                else:  # none / static
                    motion_kfs.append(
                        MotionKeyframeVO(
                            frame=frame,
                            x=x,
                            y=y,
                            opacity=1.0,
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
            CameraKeyframe(frame=0, center_x=960.0, center_y=540.0, zoom=1.0)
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
