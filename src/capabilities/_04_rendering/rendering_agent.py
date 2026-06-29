"""
Module: rendering_agent.py

Tujuan:
    Mengimplementasikan logika utama untuk agen Rendering dalam orkestrasi AES.
    Bertanggung jawab untuk merender frame individu dan urutan frame,
    serta mengelola status render dan pembatalan.

Masalah:
    Kontrak RenderingProtocol dalam Taxonomy belum memiliki implementasi terpisah di layer Capabilities.
    Logika agen sebelumnya embedded di dalam rendering_director.py.

Solusi:
    Memisahkan implementasi `RenderingAgent` ke file ini agar konsisten dengan pola
    `scripting_agent.py` dan `animator_agent.py`. Agen ini menggunakan RenderLoopRunner
    untuk eksekusi render.
"""

import time
import traceback
from datetime import datetime, timezone
from types import MethodType, SimpleNamespace
from typing import Any, Callable, Dict, Optional, Tuple

# Import internal sub-modules (workers)
from src.core._02_capabilities._04_rendering import (
    _04_pipelines as pipelines,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    STATUS_OK,
    Err,
    Ok,
    OutputSpec,
    PipelineStatistics,
    RenderLoopState,
    RenderProgressEvent,
    Resolution,
    ResultBox,
)

from ._04_pipelines.render_loop_runner import RenderLoopRunner


def _RenderingAgent____init__(self, *args, **kwargs):
    self.infra = None
    self.capability_deps = None
    self._state = RenderLoopState()
    self._is_cancelled = False
    self.world = None
    self.output_path = "output.mp4"
    self.animator_factory = None
    self.compositor_factory = None
    self.create_timeline_fn = None
    self.execute_cpu_render_fn = None
    self.execute_gpu_render_fn = None
    self.iterate_layer_states_fn = None
    self.cpu_backend = None
    self.gpu_backend = None
    self.cursor_overlay_adapter = None
    self.layer_compositor_adapter = None


def _RenderingAgent__wire(self, infra: Any, capability_deps: Any = None) -> None:
    """Inject dependencies (Synchronous for backward compatibility)."""
    self.infra = infra
    self.capability_deps = capability_deps


async def _RenderingAgent__orchestrate(
    self, infra: Any, capability_deps: Any = None
) -> Dict[str, Any]:
    """Async orchestration entry point."""
    self.wire(infra, capability_deps)
    self.create_timeline_fn = getattr(capability_deps, "create_timeline_fn", None)
    self.execute_cpu_render_fn = getattr(capability_deps, "execute_cpu_render_fn", None)
    self.execute_gpu_render_fn = getattr(capability_deps, "execute_gpu_render_fn", None)
    self.iterate_layer_states_fn = getattr(
        capability_deps, "iterate_layer_states_fn", None
    )
    self.animator_factory = getattr(capability_deps, "animator_factory", None)
    if not self.animator_factory and hasattr(capability_deps, "animator_agent"):
        anim_agent = capability_deps.animator_agent
        if hasattr(anim_agent, "create_animator"):
            self.animator_factory = anim_agent.create_animator

    self.compositor_factory = getattr(capability_deps, "compositor_factory", None)
    if not self.compositor_factory and hasattr(capability_deps, "compositor_agent"):
        comp_agent = capability_deps.compositor_agent
        if hasattr(comp_agent, "create_compositor"):
            self.compositor_factory = comp_agent.create_compositor

    self.cpu_backend = getattr(capability_deps, "cpu_backend", None)
    self.gpu_backend = getattr(capability_deps, "gpu_backend", None)
    self.cursor_overlay_adapter = getattr(
        capability_deps, "cursor_overlay_adapter", None
    )
    self.layer_compositor_adapter = getattr(
        capability_deps, "layer_compositor_adapter", None
    )

    return {"rendering": self}


def _RenderingAgent__render_frame(self, frame_index: int, resolution: Any) -> Any:
    runner = RenderLoopRunner(self.infra)
    return runner.run_single_frame(frame_index, resolution)


def _RenderingAgent__render_sequence(
    self, start_frame: int, end_frame: int, resolution: Any
) -> Any:
    runner = RenderLoopRunner(self.infra)
    return runner.run_sequence(start_frame, end_frame, resolution)


def _RenderingAgent__cancel_render(self) -> Any:
    return {"status": "cancelled"}


def _RenderingAgent__get_render_progress(self) -> float:
    return (
        self._state.current_frame / self._state.total_frames
        if self._state.total_frames > 0
        else 0.0
    )


def _RenderingAgent__build_render_loop(
    self,
    timeline: Any,
    compositor: Any,
    resolution: Tuple[int, int] = (1080, 1920),
    output_spec: Optional[OutputSpec] = None,
) -> Any:
    """Build a RenderLoop wrapper."""
    # We define a minimal RenderLoop here or keep it in Agent.
    # It's an internal helper function.
    # For compatibility, we'll just return a SimpleNamespace that looks like the old RenderLoop.
    loop = SimpleNamespace()
    loop.execute = lambda lp, pc=None: self.run_render_loop(
        timeline=timeline,
        compositor=compositor,
        layer_provider=lp,
        resolution=resolution,
        progress_callback=pc,
    )
    return loop


async def _RenderingAgent__run_render_loop(
    self,
    timeline: Any,
    compositor: Any,
    layer_provider: Callable[[str], Any],
    resolution: Tuple[int, int] = (1080, 1920),
    progress_callback: Optional[Callable[[RenderProgressEvent], None]] = None,
    time_limit_seconds: Optional[float] = None,
) -> ResultBox[PipelineStatistics, str]:
    """Execute full render loop."""
    from src.core._02_capabilities._04_rendering.rendering_protocol import (
        CompositeConfig,
    )

    infra = self.infra
    backend = getattr(infra, "backend", None) if infra else None

    self._state = RenderLoopState(
        is_running=True, total_frames=timeline.duration_frames, start_time=time.time()
    )
    self._is_cancelled = False

    try:
        video_port = getattr(infra, "video_port", None) if infra else None
        if not video_port:
            return Err("VideoPort missing from infrastructure")

        animator_factory = self.animator_factory
        if not animator_factory:
            return Err("Animator factory missing")

        # Initialize Pipeline
        pipeline_cfg = CompositeConfig(
            width=resolution[0], height=resolution[1], fps=timeline.fps
        )
        if backend is None:
            return Err("Backend adapter missing")

        pipeline = pipelines.PipelineManager(pipeline_cfg, backend=backend)

        # Initialize Animator Controller
        anim_controller = animator_factory(resolution[0], resolution[1])
        layer_ids = []
        if self.world and hasattr(self.world, "scene"):
            layer_ids = [
                layer.id for layer in self.world.scene.calculate_iterate_visible()
            ]
        elif hasattr(timeline, "layers"):
            layer_ids = [layer.id for layer in timeline.layers]

        if hasattr(anim_controller, "calculate_initialize_layers"):
            anim_controller.calculate_initialize_layers(layer_ids)

        # Helpers
        def _emit_progress_adapter(current: int, total: int) -> None:
            if progress_callback:
                event = self._create_progress_event(current, total)
                progress_callback(event)

        def find_layer(lid: str) -> Any:
            if not self.world:
                return layer_provider(lid)
            for layer in self.world.scene.calculate_iterate_all():
                if str(layer.id) == lid:
                    return layer
            return layer_provider(lid)

        # Execute
        frames_processed = 0
        for frame_num, frame in pipeline.iterate_frames(
            static_ui=None,
            timeline=timeline,
            anim_controller=anim_controller,
            compositor=compositor,
            find_layer_fn=find_layer,
            progress_callback=_emit_progress_adapter,
        ):
            if self._is_cancelled:
                return Err("Render cancelled")

            if (
                time_limit_seconds
                and (time.time() - self._state.start_time) > time_limit_seconds
            ):
                return Err(f"Time limit exceeded: {time_limit_seconds}s")

            video_port.add_frame(frame)
            frames_processed += 1
            self._state.current_frame = frame_num
            self._state.frames_processed = frames_processed

        elapsed = time.time() - self._state.start_time
        stats = PipelineStatistics(
            total_frames=timeline.duration_frames,
            completed_frames=frames_processed,
            bytes_written=0,
            encoding_fps=frames_processed / elapsed if elapsed > 0 else 0,
            memory_peak_mb=0.0,
            duration_seconds=elapsed,
        )
        return Ok(stats)

    except Exception as e:
        traceback.print_exc()
        return Err(f"Render loop error: {str(e)}")
    finally:
        self._state.is_running = False


def _RenderingAgent__cancel_render_loop(self) -> None:
    self._is_cancelled = True
    self._state.is_cancelled = True


def _RenderingAgent___create_progress_event(
    self, frame_number: int, total_frames: int, job_id: str = "render_loop"
) -> RenderProgressEvent:
    elapsed = time.time() - self._state.start_time if self._state.start_time else 0
    frames_remaining = total_frames - frame_number
    fps = frame_number / elapsed if elapsed > 0 else 1
    eta = frames_remaining / fps if fps > 0 else 0
    return RenderProgressEvent(
        job_id=job_id,
        progress_percent=frame_number / total_frames * 100 if total_frames > 0 else 0,
        current_frame=frame_number,
        total_frames=total_frames,
        eta_seconds=eta,
        timestamp=datetime.now(timezone.utc),
    )


def _RenderingAgent__get_render_loop_state(self) -> RenderLoopState:
    return self._state


def _RenderingAgent__build_render_config(
    self, width: int = 1080, height: int = 1920, fps: int = 30, quality: str = "high"
) -> Dict[str, Any]:
    res = Resolution(width=width, height=height)
    return {
        "resolution": {"width": res.width, "height": res.height},
        "frame_rate": fps,
        "quality": quality,
    }


def _RenderingAgent__validate_render_environment(
    self, timeline: Any
) -> ResultBox[Dict[str, Any], str]:
    return Ok({"status": STATUS_OK})


def _RenderingAgent__save_output_manifest(
    self,
    output_spec: OutputSpec,
    stats: PipelineStatistics,
    timeline: Any,
) -> ResultBox[Dict[str, Any], str]:
    manifest = {
        "output": {"path": output_spec.output_path, "format": output_spec.format},
        "statistics": {
            "frames_processed": stats.frames_processed,
            "encoding_fps": stats.encoding_fps,
            "duration_seconds": stats.duration_seconds,
        },
    }
    return Ok(manifest)


def RenderingAgent(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderingAgent`."""
    _obj = SimpleNamespace(_capability_name="RenderingAgent")
    setattr(_obj, "wire", MethodType(_RenderingAgent__wire, _obj))
    setattr(_obj, "render_frame", MethodType(_RenderingAgent__render_frame, _obj))
    setattr(_obj, "render_sequence", MethodType(_RenderingAgent__render_sequence, _obj))
    setattr(_obj, "cancel_render", MethodType(_RenderingAgent__cancel_render, _obj))
    setattr(
        _obj,
        "get_render_progress",
        MethodType(_RenderingAgent__get_render_progress, _obj),
    )
    setattr(
        _obj, "build_render_loop", MethodType(_RenderingAgent__build_render_loop, _obj)
    )
    setattr(_obj, "run_render_loop", MethodType(_RenderingAgent__run_render_loop, _obj))
    setattr(
        _obj,
        "cancel_render_loop",
        MethodType(_RenderingAgent__cancel_render_loop, _obj),
    )
    setattr(
        _obj,
        "_create_progress_event",
        MethodType(_RenderingAgent___create_progress_event, _obj),
    )
    setattr(
        _obj,
        "get_render_loop_state",
        MethodType(_RenderingAgent__get_render_loop_state, _obj),
    )
    setattr(
        _obj,
        "build_render_config",
        MethodType(_RenderingAgent__build_render_config, _obj),
    )
    setattr(
        _obj,
        "validate_render_environment",
        MethodType(_RenderingAgent__validate_render_environment, _obj),
    )
    setattr(
        _obj,
        "save_output_manifest",
        MethodType(_RenderingAgent__save_output_manifest, _obj),
    )
    setattr(_obj, "orchestrate", MethodType(_RenderingAgent__orchestrate, _obj))
    _RenderingAgent____init__(_obj, *args, **kwargs)
    return _obj
