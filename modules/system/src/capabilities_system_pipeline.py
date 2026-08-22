"""Adapter from the System controller to the Compositor aggregate."""

from collections.abc import Callable
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    FrameRate,
    ToggleVO,
    Uuid,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineProgress
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


class CapabilitiesSystemPipeline(SystemPipelineProtocol):
    """Delegate one System run to the production Compositor aggregate."""

    def __init__(self, compositor: CompositorAggregate) -> None:
        self._compositor = compositor

    @property
    def active(self) -> bool:
        """Return whether Compositor is processing one video."""
        return self._compositor.active

    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        """Render one PSD and adapt the Compositor result to System VOs."""
        del run_id
        if request.output_path is None or request.workspace_path is None:
            raise ValueError(
                "System pipeline requires prepared output and workspace paths"
            )
        self._compositor.set_progress_callback(progress_callback)
        result = self._compositor.render(
            Path(request.input_path.value),
            Path(request.output_path.value),
            Path(request.workspace_path.value),
        )
        return SystemPipelineResultVO(
            video_path=FilePath(value=str(result.video_path)),
            scripting_manifest_path=FilePath(value=str(result.scripting_manifest_path)),
            animator_manifest_path=FilePath(value=str(result.animator_manifest_path)),
            total_frames=FrameCount(value=result.total_frames),
            frame_rate=FrameRate(fps=result.fps),
        )

    def cancel(self) -> ToggleVO:
        """Request cancellation from the Compositor aggregate."""
        self._compositor.cancel()
        return ToggleVO(value=True)


__all__ = ["CapabilitiesSystemPipeline"]
