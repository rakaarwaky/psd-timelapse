"""Adapter from the System controller to the Compositor and Renderer aggregates."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    FrameRate,
    Uuid,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PsdToMp4Config,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.shared.src.renderer.contract_renderer_aggregate import RendererAggregate
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSystemPipeline(SystemPipelineProtocol):
    """Delegate one System run to the Compositor and Renderer aggregates."""

    def __init__(
        self,
        compositor: CompositorAggregate,
        renderer: RendererAggregate,
        render_config: PsdToMp4Config | None = None,
    ) -> None:
        self._compositor = compositor
        self._renderer = renderer
        self._render_config = render_config or PsdToMp4Config()

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    @property
    def active(self) -> bool:
        """Return whether Compositor or Renderer is processing one video."""
        return self._compositor.active or self._renderer.active

    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        """Compose the scene stream, rasterize it, and encode one MP4."""
        del run_id
        if request.output_path is None or request.workspace_path is None:
            raise ValueError(
                "System pipeline requires prepared output and workspace paths"
            )
        self._compositor.set_progress_callback(progress_callback)
        scene = self._compositor.prepare_scene(
            Path(request.input_path.value),
            Path(request.workspace_path.value),
        )
        frame_stream = self._compositor.iter_frames(scene)
        # The compositor builds every frame at the scene's output size; the
        # renderer must acquire its session (and record its encoder) at that
        # same size — the GPU pipeline treats it as a per-run invariant, so
        # silently defaulting to 1080x1920 here breaks non-default renders.
        frame_width, frame_height = scene.output_size
        result = self._renderer.render_video(
            frames=frame_stream,
            total_frames=scene.total_frames,
            fps=scene.fps,
            output_path=Path(request.output_path.value),
            # Carry the configured `preset` across; frame size is the only
            # other field that may differ from the loaded default. `crf` and
            # `codec` stay at the certified dataclass defaults — they are
            # locked fields rejected at config load (F-1).
            config=replace(
                self._render_config, width=frame_width, height=frame_height
            ),
            progress_callback=progress_callback,
        )
        return SystemPipelineResultVO(
            video_path=FilePath(value=str(result.video_path)),
            scripting_manifest_path=FilePath(
                value=str(scene.scripting_manifest_path)
            ),
            animator_manifest_path=FilePath(
                value=str(scene.animator_manifest_path)
            ),
            total_frames=FrameCount(value=result.total_frames),
            frame_rate=FrameRate(fps=result.fps),
        )

    def cancel(self) -> ToggleVO:
        """Request cancellation from both pipeline aggregates."""
        self._compositor.cancel()
        self._renderer.cancel()
        return ToggleVO(value=True)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesSystemPipeline()"


__all__ = ["CapabilitiesSystemPipeline"]
