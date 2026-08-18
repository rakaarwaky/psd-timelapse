"""
Purpose: Animator pipeline manager — coordinates the animation division: read_manifest → calculate_timeline → write_manifest.
"""

from typing import Optional

from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorManifestVO,
    AnimatorLayerManifestVO,
    MotionKeyframeVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.animator.contract_manifest_writer_protocol import ManifestWriterProtocol
from modules.shared.src.animator.contract_drag_path_protocol import DragPathGeneratorProtocol
from modules.shared.src.animator.contract_animate_brush_protocol import AnimateBrushProtocol


class AnimatorOrchestrator(AnimatorAggregate):
    """Pipeline manager for the animator division.

    Responsibilities:
    - Read scripting manifest from previous division (scripting)
    - Coordinate timeline calculation (Drag & Brush capabilities)
    - Write animator manifest for next division (compositor/rendering)
    """

    def __init__(
        self,
        manifest_writer: Optional[ManifestWriterProtocol] = None,
        drag_animator: Optional[DragPathGeneratorProtocol] = None,
        brush_animator: Optional[AnimateBrushProtocol] = None,
    ) -> None:
        self._manifest_writer = manifest_writer
        self._drag_animator = drag_animator
        self._brush_animator = brush_animator
        
    def wire(
        self,
        manifest_writer: ManifestWriterProtocol,
        drag_animator: DragPathGeneratorProtocol,
        brush_animator: AnimateBrushProtocol,
    ) -> None:
        """Inject protocol dependencies via DI."""
        self._manifest_writer = manifest_writer
        self._drag_animator = drag_animator
        self._brush_animator = brush_animator

    def read_manifest(self, file_path: FilePath) -> CompositorManifest:
        """Step 1: Read scripting manifest from disk."""
        if not self._manifest_writer:
            raise RuntimeError("AnimatorAgent not wired")
        return self._manifest_writer.read_scripting_manifest(file_path)

    def calculate_timeline(self, manifest: CompositorManifest) -> AnimatorManifestVO:
        """Step 2: Calculate animation timeline from manifest."""
        if not self._drag_animator or not self._brush_animator:
            raise RuntimeError("AnimatorAgent not wired")
            
        layers_keyframes = {}
        fps = manifest.fps
        total_frames = manifest.total_frames
        duration_seconds = manifest.duration_seconds

        for layer in manifest.layers:
            layer_id = layer.id
            anim_type = layer.animation_type
            start_frame, end_frame = layer.visible_range
            
            # Use strict boundaries from Scripting
            clip_duration = float(getattr(layer, "clip_duration", 0.0))
            clip_frame_count = int(round(clip_duration * fps))
            reveal_end_frame = max(start_frame, end_frame - clip_frame_count)

            motion_kfs = []
            brush_kfs = []
            drag_kfs = []

            if anim_type == "brush":
                motion_kfs, brush_kfs = self._brush_animator.generate_brush_path(start_frame, reveal_end_frame)
            elif anim_type == "drag":
                source = layer.source_direction or "top"
                motion_kfs, drag_kfs = self._drag_animator.generate_drag_path(source, start_frame, reveal_end_frame)
            else:
                # Static / None
                for frame in range(start_frame, reveal_end_frame + 1):
                    motion_kfs.append(MotionKeyframeVO(frame=frame, x=0.0, y=0.0, opacity=1.0))

            layers_keyframes[layer_id] = AnimatorLayerManifestVO(
                layer_id=layer_id,
                motion_keyframes=motion_kfs,
                brush_keyframes=brush_kfs,
                drag_keyframes=drag_kfs,
            )

        return AnimatorManifestVO(
            total_frames=total_frames,
            fps=fps,
            duration_seconds=duration_seconds,
            layers=layers_keyframes,
            camera_keyframes=[], 
        )

    def write_manifest(
        self,
        animator_manifest: AnimatorManifestVO,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Step 3: Generate and write animator manifest to disk."""
        if not self._manifest_writer:
            raise RuntimeError("AnimatorAgent not wired")
        return self._manifest_writer.save_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=psd_path,
        )

    def orchestrate(
        self,
        manifest_path: FilePath,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Run the full animation pipeline."""
        scripting_manifest = self.read_manifest(manifest_path)
        animator_manifest = self.calculate_timeline(scripting_manifest)
        return self.write_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=psd_path or scripting_manifest.psd_path,
        )


AnimatorAgent = AnimatorOrchestrator
