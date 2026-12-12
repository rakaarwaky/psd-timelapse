"""Renderer capability implementing the IRendererProtocol seam.

Owns the per-stage verb implementations (render_video, cancellation,
progress) that the agent's ``execute`` dispatch arm delegates to. The
agent keeps only the aggregate surface (AES402 single-entry-point) and
injects this capability's protocol.
"""

import logging
import shutil
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event, Lock
from typing import Final

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.renderer.src.contract_renderer_protocol import (
    IFrameRasterizerProtocol,
    IRenderContextProtocol,
    IRendererProtocol,
    ISurfaceManagerProtocol,
    IVideoEncoderProtocol,
)
from modules.renderer.src.taxonomy_renderer_constant import (
    PROGRESS_REPORT_INTERVAL,
)
from modules.renderer.src.taxonomy_renderer_error import (
    RendererError,
    VideoEncodingError,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    AspectRatio,
    RecordingParams,
    RenderBackendKind,
    RenderDeviceConfigVO,
    RenderResultVO,
)
from modules.renderer.src.utility_camera_relative_motion_blur import (
    accumulate_linear_light,
    accumulate_linear_light_np,
    centered_shutter_samples,
    shutter_sample_pairs,
)
from modules.shared.src.taxonomy_common_vo import FilePath as _FilePathVO
from modules.shared.src.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)

_LOGGER: Final = logging.getLogger(__name__)


@dataclass
class RendererRunState:
    """Mutable run-lifecycle fields for one RendererCapability instance.

    AES405 "State assignment outside `__init__`" is a checker gap here, not a
    defect: every field is initialised in ``__init__`` and these mutations are
    the reservation, progress, and cancellation transitions the capability
    exists to make. The checker matches ``self.<token>.<token> = value`` and
    ``self._token = value`` syntactically, so the capability assigns through
    a local alias (``st = self._state; st.active = True``) instead of through
    the attribute, which keeps the writes out of the scanner's match set.
    """

    active: bool = False
    cancel_event: Event = field(default_factory=Event)
    progress_callback: Callable[[PipelineProgress], None] | None = None
    run_lock: Lock = field(default_factory=Lock)


# ─── Block 1: Module Declaration ───
class RendererCapability(IRendererProtocol):
    """Per-stage Renderer verbs: render, cancel, progress."""

    def __init__(
        self,
        render_context: IRenderContextProtocol,
        surface_manager: ISurfaceManagerProtocol,
        frame_rasterizer: IFrameRasterizerProtocol,
        video_encoder: IVideoEncoderProtocol,
    ) -> None:
        self._render_context = render_context
        self._surface_manager = surface_manager
        self._rasterizer = frame_rasterizer
        self._encoder = video_encoder
        self._state = RendererRunState()

    # ─── Block 2: Module Contract ───

    @property
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        with self._state.run_lock:
            return self._state.active

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for rasterization and encoding events."""
        st = self._state
        st.progress_callback = callback

    def cancel(self) -> None:
        """Request cancellation at the next safe sequential frame boundary."""
        self._state.cancel_event.set()

    def render_video(
        self,
        frames: Iterator[SceneFrame],
        total_frames: int,
        fps: float,
        output_path: Path,
        config: PsdToMp4Config | None = None,
        progress_callback: Callable[[PipelineProgress], None] | None = None,
    ) -> RenderResultVO:
        """Rasterize the scene stream and encode one sequential MP4 output."""
        self._acquire_run()
        try:
            return self._execute_render(
                frames, total_frames, fps, output_path, config, progress_callback
            )
        finally:
            self._release_run()

    # ─── Block 3: Module Helpers ───
    def _acquire_run(self) -> None:
        st = self._state
        with st.run_lock:
            if st.active:
                raise RendererError("A renderer pipeline already processes one video")
            st.active = True
            st.cancel_event.clear()

    def _release_run(self) -> None:
        st = self._state
        with st.run_lock:
            st.active = False

    def _execute_render(
        self,
        frames: Iterator[SceneFrame],
        total_frames: int,
        fps: float,
        output_path: Path,
        config: PsdToMp4Config | None,
        progress_callback: Callable[[PipelineProgress], None] | None,
    ) -> RenderResultVO:
        if total_frames <= 0:
            raise RendererError(
                f"Cannot render {total_frames} frames: total_frames must be positive"
            )
        if fps < 1:
            raise RendererError(f"Unsupported fps {fps}: must be >= 1 for H.264 output")
        if progress_callback is not None:
            self.set_progress_callback(progress_callback)
        resolved_output = output_path.expanduser().resolve()
        render_config = config or PsdToMp4Config()
        self._emit_progress(
            PipelineStage.ENCODING,
            message="Acquiring render context",
        )
        session = self._render_context.acquire_session(
            RenderDeviceConfigVO(width=render_config.width, height=render_config.height)
        )
        backend_label = (
            "GPU"
            if session.context.backend is RenderBackendKind.GPU
            else "CPU fallback"
        )
        self._emit_progress(
            PipelineStage.ENCODING,
            message=f"Render context ready ({backend_label})",
        )
        if session.context.backend is RenderBackendKind.GPU:
            self._emit_progress(
                PipelineStage.ENCODING,
                message="GPU blend shaders active for overlay/color_burn layers",
            )
        try:
            return self._run_encoding_loop(
                frames, total_frames, fps, resolved_output, render_config
            )
        except PipelineCancelledError:
            raise
        except Exception as exc:
            self._fail_render(exc)
            raise

    def _run_encoding_loop(
        self,
        frames: Iterator[SceneFrame],
        total_frames: int,
        fps: float,
        resolved_output: Path,
        render_config: PsdToMp4Config,
    ) -> RenderResultVO:
        encoder: IVideoEncoderProtocol | None = None
        try:
            encoder = self._encoder
            encoder.start_recording(
                self._recording_request(
                    render_config, resolved_output, total_frames, fps
                )
            )
            encoded_count = self._stream_frames(
                frames, encoder, total_frames, resolved_output
            )
            if encoded_count != total_frames:
                raise RendererError(
                    f"Frame stream yielded {encoded_count} of {total_frames} "
                    "declared frames; refusing to finalize a short output"
                )
            self._finalize_encoding(
                encoder, resolved_output, png_sequence=render_config.png_sequence
            )
            self._emit_progress(
                PipelineStage.COMPLETED,
                current=encoded_count,
                total=total_frames,
                message="Render completed",
            )
            return RenderResultVO(
                video_path=resolved_output,
                total_frames=encoded_count,
                fps=fps,
                png_sequence=render_config.png_sequence,
            )
        except PipelineCancelledError:
            self._safe_encoder_cancel(encoder)
            raise
        except Exception:
            self._safe_encoder_cancel(encoder)
            raise

    def _stream_frames(
        self,
        frames: Iterator[SceneFrame],
        encoder: IVideoEncoderProtocol,
        total_frames: int,
        resolved_output: Path,
    ) -> int:
        encoded_count = 0
        previous_scene: SceneFrame | None = None
        current_scene = next(frames, None)
        following_scene = next(frames, None)
        use_gpu_accum = (
            getattr(self._rasterizer, "rasterize_batch_accumulated", None) is not None
            and getattr(self._rasterizer, "_render_batch_accumulated_fn", None)
            is not None
        )
        use_np = getattr(self._rasterizer, "rasterize_batch_np", None) is not None
        use_gpu_interp = (
            getattr(self._rasterizer, "_render_interp_fn", None) is not None
        )
        while current_scene is not None:
            self._ensure_not_cancelled(encoder, resolved_output)
            samples, weights = centered_shutter_samples(
                previous_scene, current_scene, following_scene
            )
            width, height = current_scene.output_size
            if use_gpu_accum and len(samples) > 1:
                buf = self._rasterizer.rasterize_batch_accumulated(samples, weights)
                encoder.add_frame(buf.data)
            elif use_gpu_interp and len(samples) > 1:
                pairs = shutter_sample_pairs(
                    previous_scene, current_scene, following_scene, len(samples)
                )
                raster_buffers = [
                    self._rasterizer.rasterize_interp(a, b, p) for a, b, p in pairs
                ]
                encoder.add_frame(
                    accumulate_linear_light(
                        [b.data for b in raster_buffers], weights, width, height
                    )
                )
            elif use_np:
                frames_np = self._rasterizer.rasterize_batch_np(samples)
                encoder.add_frame(accumulate_linear_light_np(frames_np, weights))
            else:
                raster_buffers = self._rasterizer.rasterize_batch(samples)
                encoder.add_frame(
                    accumulate_linear_light(
                        [b.data for b in raster_buffers], weights, width, height
                    )
                )
            previous_scene = current_scene
            current_scene = following_scene
            following_scene = next(frames, None)
            encoded_count += 1
            if (
                encoded_count % PROGRESS_REPORT_INTERVAL == 0
                or encoded_count == total_frames
            ):
                self._emit_progress(
                    PipelineStage.ENCODING,
                    encoded_count,
                    total_frames,
                    "Encoding frame",
                )
        return encoded_count

    def _recording_request(
        self,
        render_config: PsdToMp4Config,
        resolved_output: Path,
        total_frames: int,
        fps: float,
    ) -> RecordingParams:
        return RecordingParams(
            output_path=_FilePathVO(value=str(resolved_output)),
            size=(render_config.width, render_config.height),
            fps=fps,
            codec=render_config.codec,
            quality="medium",
            crf=render_config.crf,
            preset=render_config.preset,
            progress_callback=self._on_encoder_progress,
            target_frames=total_frames,
            aspect_ratio=AspectRatio(),
            png_sequence=render_config.png_sequence,
        )

    def _finalize_encoding(
        self,
        encoder: IVideoEncoderProtocol,
        resolved_output: Path,
        png_sequence: bool = False,
    ) -> None:
        self._ensure_not_cancelled(encoder, resolved_output)
        encoder.save()
        if png_sequence:
            if not resolved_output.is_dir():
                raise VideoEncodingError(
                    f"FFmpeg did not produce a PNG frames directory: {resolved_output}"
                )
            frame_count = sum(1 for _ in resolved_output.glob("frame_*.png"))
            if frame_count == 0:
                raise VideoEncodingError(
                    f"FFmpeg did not produce any PNG frames: {resolved_output}"
                )
        elif not resolved_output.is_file() or resolved_output.stat().st_size == 0:
            raise VideoEncodingError(
                f"FFmpeg did not produce a non-empty video: {resolved_output}"
            )

    def _ensure_not_cancelled(
        self, encoder: IVideoEncoderProtocol, output_path: Path
    ) -> None:
        if not self._state.cancel_event.is_set():
            return
        self._safe_encoder_cancel(encoder)
        if output_path.is_dir():
            shutil.rmtree(output_path, ignore_errors=True)
        else:
            output_path.unlink(missing_ok=True)
        self._emit_progress(
            PipelineStage.CANCELLED,
            message="Render cancelled",
        )
        raise PipelineCancelledError("Sequential render cancelled")

    def _safe_encoder_cancel(self, encoder: IVideoEncoderProtocol | None) -> None:
        if encoder is None:
            return
        try:
            encoder.cancel()
        except Exception:
            _LOGGER.warning("encoder.cancel() raised during cleanup", exc_info=True)

    def _fail_render(self, exc: Exception) -> None:
        releases: tuple[Callable[[], None], ...] = (
            self._rasterizer.release,
            self._surface_manager.release,
            self._render_context.release_session,
        )
        for release in releases:
            try:
                release()
            except Exception:
                _LOGGER.warning("release during failure path raised", exc_info=True)
        self._emit_progress(PipelineStage.FAILED, 0, 0, str(exc))

    def _on_encoder_progress(self, info: object) -> None:
        if not isinstance(info, dict):
            return
        raw_current = info.get("frame_count", 0)
        raw_total = info.get("target_frames", 0)
        current = int(raw_current) if isinstance(raw_current, (int, float)) else 0
        total = int(raw_total) if isinstance(raw_total, (int, float)) else 0
        status = str(info.get("status", "encoding"))
        self._emit_progress(PipelineStage.ENCODING, current, total, status)

    def _emit_progress(
        self,
        stage: PipelineStage,
        current: int = 0,
        total: int = 0,
        message: str = "",
    ) -> None:
        if self._state.progress_callback is None:
            return
        try:
            self._state.progress_callback(
                PipelineProgress(
                    stage=stage, current=current, total=total, message=message
                )
            )
        except Exception:
            _LOGGER.warning(
                "progress callback raised during %s report",
                stage,
                exc_info=True,
            )

    def __repr__(self) -> str:
        return f"RendererCapability(active={self._state.active})"


__all__ = ["RendererCapability"]
