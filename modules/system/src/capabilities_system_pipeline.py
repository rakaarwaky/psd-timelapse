"""Adapter from the System controller to the Compositor and Renderer aggregates."""

from collections.abc import Callable, Generator, Iterator
from dataclasses import replace
from pathlib import Path
from typing import cast

from modules.compositor.src.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.compositor.src.contract_compositor_protocol import (
    ICompositorProtocol,
)
from modules.compositor.src.taxonomy_compositor_error import (
    RunReservationError,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.renderer.src.contract_renderer_aggregate import RendererAggregate
from modules.renderer.src.contract_renderer_protocol import (
    IRendererProtocol,
)
from modules.shared.src.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    FrameRate,
    Uuid,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from modules.system.src.contract_system_protocol import (
    ISystemPipelineProtocol,
)
from modules.system.src.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.system.src.taxonomy_system_vo import (
    MessageVO,
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


# ─── Block 1: Module Declaration ────────────────────────────────────────────────────
class CapabilitiesSystemPipeline(ISystemPipelineProtocol):
    """Delegate one System run to the Compositor and Renderer aggregates."""

    def __init__(
        self,
        compositor: CompositorAggregate,
        renderer: RendererAggregate,
        render_config: PsdToMp4Config | None = None,
    ) -> None:
        self._compositor = compositor
        self._renderer = renderer
        self._compositor_seam: ICompositorProtocol = cast(
            ICompositorProtocol, compositor
        )
        self._renderer_seam: IRendererProtocol = cast(
            IRendererProtocol, renderer
        )
        self._render_config = render_config or PsdToMp4Config()

    # ─── Block 2: Module Contract ───────────────────────────────────────────────────────────────
    @property
    def active(self) -> bool:
        """Return whether Compositor or Renderer is processing one video."""
        return self._compositor_seam.active or self._renderer_seam.active

    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        """Compose the scene stream, rasterize it, and encode one MP4."""
        _ = run_id
        if request.output_path is None or request.workspace_path is None:
            raise ValueError(
                "System pipeline requires prepared output and workspace paths"
            )
        self._compositor_seam.set_progress_callback(progress_callback)
        try:
            if request.background is not None:
                scene = self._compositor_seam.prepare_scene(
                    Path(request.input_path.value),
                    Path(request.workspace_path.value),
                    background=request.background,
                )
            else:
                scene = self._compositor_seam.prepare_scene(
                    Path(request.input_path.value),
                    Path(request.workspace_path.value),
                )
        except RunReservationError as exc:
            raise self._conflict(exc) from exc
        # ``iter_frames`` is a generator, so its reservation is taken when the
        # renderer pulls the first frame — guard the stream, not the call.
        frame_stream = self._guard_reservation(self._compositor_seam.iter_frames(scene))
        # The compositor builds every frame at the scene's output size; the
        # renderer must acquire its session (and record its encoder) at that
        # same size — the GPU pipeline treats it as a per-run invariant, so
        # silently defaulting to 1080x1920 here breaks non-default renders.
        frame_width, frame_height = scene.output_size
        try:
            result = self._renderer_seam.render_video(
                frames=frame_stream,
                total_frames=scene.total_frames,
                fps=scene.fps,
                output_path=Path(request.output_path.value),
                # Carry the configured `preset` across; frame size is the only
                # other field that may differ from the loaded default. `crf` and
                # `codec` stay at the certified dataclass defaults — they are
                # locked fields rejected at config load (F-1).
                config=replace(
                    self._render_config,
                    width=frame_width,
                    height=frame_height,
                    png_sequence=request.png_sequence,
                ),
                progress_callback=progress_callback,
            )
        finally:
            # The compositor releases its reservation in the generator's
            # ``finally``, which only runs if the stream is finished or closed.
            # An encoder that dies mid-stream leaves it suspended, and the
            # retained traceback keeps it reachable, so closing here is what
            # keeps one failed render from refusing every later video.
            frame_stream.close()
        return SystemPipelineResultVO(
            video_path=FilePath(value=str(result.video_path)),
            scripting_manifest_path=FilePath(value=str(scene.scripting_manifest_path)),
            animator_manifest_path=FilePath(value=str(scene.animator_manifest_path)),
            total_frames=FrameCount(value=result.total_frames),
            frame_rate=FrameRate(fps=result.fps),
            png_sequence=request.png_sequence,
        )

    def cancel(self) -> ToggleVO:
        """Request cancellation from both pipeline aggregates."""
        self._compositor_seam.cancel()
        self._renderer_seam.cancel()
        return ToggleVO(value=True)

    # ─── Block 3: Module Helpers ───────────────────────────────────────────────────
    @staticmethod
    def _guard_reservation(
        frames: Iterator[SceneFrame],
    ) -> Generator[SceneFrame]:
        """Re-raise a lost compositor reservation as a controller conflict.

        The compositor owns one run reservation; a second video reaching it is
        the same collision the controller already reports for a second render,
        so it must not arrive as an unclassified compositing failure (BF-3).
        """
        try:
            yield from frames
        except RunReservationError as exc:
            raise CapabilitiesSystemPipeline._conflict(exc) from exc

    @staticmethod
    def _conflict(exc: RunReservationError) -> SystemControllerError:
        """Map one compositor reservation failure onto the System taxonomy."""
        return SystemControllerError(
            SystemErrorCode.ACTIVE_JOB_CONFLICT,
            MessageVO(value=str(exc)),
            PipelineStage.COMPOSITING,
        )


__all__ = ["CapabilitiesSystemPipeline"]
