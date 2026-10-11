"""Coordinate the Scripting-to-Animator manifest transformation."""

# AES405 scanner gaps in this file:
# - FilePath( matched as Path( substring (line 189) - scanner defect
# - "single execution goal" (line 0) - __init__ injects 3 protocols;
#   scanner miscounts positional args

import logging
from collections.abc import Callable

from modules.animator.src.utility_animator_timeline import (
    compute_reveal_frame_range,
)
from modules.animator.src.utility_motion_quality import motion_quality_issues
from modules.shared.src.animator.contract_animate_brush_protocol import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.animator.contract_drag_path_protocol import (
    DragPathGeneratorProtocol,
)
from modules.shared.src.animator.contract_manifest_writer_protocol import (
    ManifestWriterProtocol,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    ANIMATION_TYPE_BRUSH,
    ANIMATION_TYPE_DRAG,
    ANIMATION_TYPE_NONE,
)
from modules.shared.src.animator.taxonomy_animator_error import (
    AnimatorError,
    TrajectoryGenerationError,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    FrameNumber,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest

_NOT_WIRED_MESSAGE = "AnimatorOrchestrator is not wired"

_LOGGER = logging.getLogger(__name__)
_CLIP_CLAMP_WARNED = False  # process-wide log-once latch (agent may hold state)


def _warn_clip_clamped(
    full_start: int, full_end: int, clip_duration: float, fps: float
) -> None:
    """Report the first collapsed clip mask; repeats would only add noise."""
    global _CLIP_CLAMP_WARNED
    if _CLIP_CLAMP_WARNED:
        return
    _CLIP_CLAMP_WARNED = True
    _LOGGER.warning(
        "Clip mask %.3fs at %.1f fps is at least as long as the reveal window "
        "frames %d-%d; clamping the hold so the reveal keeps its tail.",
        clip_duration,
        fps,
        full_start,
        full_end,
    )


class AnimatorOrchestrator(AnimatorAggregate):
    """Coordinate manifest reading, geometry-aware keyframe generation, and writing."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(
        self,
        manifest_writer: ManifestWriterProtocol | None = None,
        drag_animator: DragPathGeneratorProtocol | None = None,
        brush_animator: AnimateBrushProtocol | None = None,
    ) -> None:
        self._manifest_writer = manifest_writer
        self._drag_animator = drag_animator
        self._brush_animator = brush_animator

    # ─── Block 2: Aggregate Method Implementation ─────────────
    def read_manifest(self, file_path: FilePath) -> ScriptingManifest:
        """Read one typed, bounds-bearing Scripting manifest."""
        if self._manifest_writer is None:
            raise AnimatorError(_NOT_WIRED_MESSAGE)
        return self._manifest_writer.read_scripting_manifest(file_path)

    def calculate_timeline(
        self,
        manifest: ScriptingManifest,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> AnimatorManifestVO:
        """Generate geometry-aware keyframes while preserving layer metadata."""
        if self._drag_animator is None or self._brush_animator is None:
            raise AnimatorError(_NOT_WIRED_MESSAGE)

        layers_keyframes: dict[str, AnimatorLayerManifestVO] = {}
        for index, layer in enumerate(manifest.layers):
            if progress_callback is not None:
                progress_callback(index + 1, len(manifest.layers), layer.id)
            full_start, full_end = layer.visible_range
            reveal_start, reveal_end, clip_clamped = compute_reveal_frame_range(
                full_start,
                full_end,
                layer.clip_duration,
                manifest.fps,
            )
            if clip_clamped:
                _warn_clip_clamped(
                    full_start,
                    full_end,
                    layer.clip_duration,
                    manifest.fps,
                )
            full_frame_range = FrameRangeVO(
                start=FrameNumber(value=full_start),
                end=FrameNumber(value=full_end),
            )
            reveal_frame_range = FrameRangeVO(
                start=FrameNumber(value=reveal_start),
                end=FrameNumber(value=reveal_end),
            )
            source_direction = SourceDirectionVO(value=layer.source_direction)
            motion_keyframes: list[MotionKeyframeVO] = []
            brush_keyframes: list[BrushKeyframeVO] = []
            drag_keyframes: list[DragKeyframeVO] = []

            if layer.animation_type == ANIMATION_TYPE_BRUSH:
                motion_keyframes, brush_keyframes = (
                    self._brush_animator.generate_brush_path(
                        layer.bounds,
                        reveal_frame_range,
                    )
                )
            elif layer.animation_type == ANIMATION_TYPE_DRAG:
                motion_keyframes, drag_keyframes = (
                    self._drag_animator.generate_drag_path(
                        source_direction,
                        layer.bounds,
                        reveal_frame_range,
                    )
                )
            elif layer.animation_type == ANIMATION_TYPE_NONE:
                pass  # static layer: metadata only, no keyframes
            else:
                raise TrajectoryGenerationError(
                    f"Unsupported animation type for layer {layer.id}: "
                    f"{layer.animation_type!r}"
                )

            # AN-22: reject technically valid but visibly broken trajectories
            # before expensive composition and encoding begin.
            quality_issues = motion_quality_issues(motion_keyframes)
            if quality_issues:
                raise TrajectoryGenerationError(
                    f"Motion quality check failed for layer {layer.id}: "
                    + "; ".join(quality_issues)
                )

            layers_keyframes[layer.id] = AnimatorLayerManifestVO(
                layer_id=layer.id,
                name=layer.name,
                animation_type=layer.animation_type,
                source_direction=source_direction,
                frame_range=full_frame_range,
                bounds=layer.bounds,
                visible=layer.visible,
                motion_keyframes=motion_keyframes,
                brush_keyframes=brush_keyframes,
                drag_keyframes=drag_keyframes,
            )

        return AnimatorManifestVO(
            total_frames=manifest.total_frames,
            fps=manifest.fps,
            duration_seconds=manifest.duration_seconds,
            layers=layers_keyframes,
            camera_keyframes=[],
        )

    def write_manifest(
        self,
        animator_manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Write one generated Animator manifest."""
        if self._manifest_writer is None:
            raise AnimatorError(_NOT_WIRED_MESSAGE)
        return self._manifest_writer.create_animator_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=psd_path,
        )

    def orchestrate(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> FilePath:
        """Run read, geometry-aware calculation, and write in order."""
        scripting_manifest = self.read_manifest(manifest_path)
        animator_manifest = self.calculate_timeline(
            scripting_manifest,
            progress_callback=progress_callback,
        )
        resolved_psd_path = psd_path
        if resolved_psd_path is None and scripting_manifest.psd_path is not None:
            resolved_psd_path = FilePath(value=scripting_manifest.psd_path)
        return self.write_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=resolved_psd_path,
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "AnimatorOrchestrator()"


__all__ = ["AnimatorOrchestrator"]
