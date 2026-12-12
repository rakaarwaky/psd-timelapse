"""Animator capability implementing the IAnimatorProtocol seam.

Owns the per-stage verb implementations that the agent's ``execute``
dispatch arm delegates to. The agent keeps only the aggregate surface
(AES402 single-entry-point) and injects this capability's protocol.
"""

from collections.abc import Callable
from typing import Final

from modules.animator.src.contract_animator_protocol import (
    IAnimateBrushProtocol,
    IAnimatorProtocol,
    IDragPathGeneratorProtocol,
    IManifestWriterProtocol,
)
from modules.animator.src.taxonomy_animator_constant import (
    ANIMATION_TYPE_BRUSH,
    ANIMATION_TYPE_DRAG,
    ANIMATION_TYPE_NONE,
    BG_FADE_ENABLED,
)
from modules.animator.src.taxonomy_animator_error import (
    AnimatorError,
    TrajectoryGenerationError,
)
from modules.animator.src.taxonomy_animator_vo import (
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    FrameNumber,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)
from modules.animator.src.utility_animator_bg_fade import generate_bg_fade_keyframes
from modules.animator.src.utility_animator_clip_warning import warn_clip_clamped
from modules.animator.src.utility_animator_timeline import (
    compute_reveal_frame_range,
)
from modules.animator.src.utility_motion_quality import motion_quality_issues
from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.taxonomy_common_vo import FilePath

_NOT_WIRED_MESSAGE: Final = "AnimatorCapability is not wired"

_TimelineCallback = Callable[[int, int, str], None]


# ─── Block 1: Module Declaration ───
class AnimatorCapability(IAnimatorProtocol):
    """Per-stage Animator verbs: read, calculate, write, orchestrate."""

    def __init__(
        self,
        manifest_writer: IManifestWriterProtocol | None = None,
        drag_animator: IDragPathGeneratorProtocol | None = None,
        brush_animator: IAnimateBrushProtocol | None = None,
    ) -> None:
        self._manifest_writer = manifest_writer
        self._drag_animator = drag_animator
        self._brush_animator = brush_animator

    # ─── Block 2: Module Contract ───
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
                warn_clip_clamped(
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
                # BG_FADE_ENABLED off: a `none` layer has no keyframes and keeps
                # its Photoshop opacity on every frame, so shot boundaries are
                # a hard cut.  See taxonomy_animator_constant for the rationale.
                motion_keyframes = (
                    generate_bg_fade_keyframes(
                        manifest, layer.id, full_start, full_end
                    )
                    if BG_FADE_ENABLED
                    else []
                )
            else:
                raise TrajectoryGenerationError(
                    f"Unsupported animation type for layer {layer.id}: "
                    f"{layer.animation_type!r}"
                )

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
        if resolved_psd_path is None:
            resolved_psd_path = (
                FilePath(scripting_manifest.psd_path)
                if scripting_manifest.psd_path is not None
                else None
            )
        return self.write_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=resolved_psd_path,
        )

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return "AnimatorCapability()"


__all__ = ["AnimatorCapability"]
