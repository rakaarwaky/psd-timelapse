"""Dependency-aware single-video agent for the six-capability compositor."""

from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Lock


from modules.shared.src.compositor import CompositorAggregate
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_FPS


@dataclass(frozen=True)
class VideoRunRequest:
    """Immutable input for one PSD-to-MP4 pipeline run."""

    psd_path: Path
    output_path: Path
    output_size: tuple[int, int] = (1080, 1920)
    fps: int = DEFAULT_FPS
    total_frames: int = 0
    work_dir: Path = Path(".compositor-work")


@dataclass(frozen=True)
class Stage2Results:
    """Independent results produced after the shared canvas barrier."""

    interaction_ui: object
    photoshop_ui: object
    design_mockup: Sequence[object]


class CompositorOrchestrator(CompositorAggregate):
    """Coordinate one sequential video pipeline without owning capability logic."""
    """Coordinate one sequential video pipeline without owning capability logic."""

    def __init__(self, video_port: object | None = None, capabilities: Mapping[str, object] | None = None) -> None:
        self.video_port = video_port
        self.capabilities = dict(capabilities or {})
        self._run_lock = Lock()
        self._active = False
        self._progress_callback: Callable[[str, int, int, str], None] | None = None

    @property
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        return self._active

    def set_progress_callback(self, callback: Callable[[str, int, int, str], None]) -> None:
        """Register a progress callback for stage and frame events."""
        self._progress_callback = callback

    def execute_one_video(
        self,
        request: VideoRunRequest,
        extract_layers: Callable[[Path], object],
        build_canvas: Callable[[object, tuple[int, int]], object],
        prepare_interaction_ui: Callable[[object, object, int], object],
        prepare_photoshop_ui: Callable[[object, object, int], object],
        prepare_design_mockup: Callable[[object, object, object, int], Sequence[object]],
        project_frame: Callable[[object, object, object, Sequence[object], int], object],
        render_frame: Callable[[object], object],
        encode_frame: Callable[[object], None],
        finalize_encoding: Callable[[], None],
    ) -> None:
        """Execute one PSD video through the declared dependency stages."""
        self._acquire_run()
        try:
            request.work_dir.mkdir(parents=True, exist_ok=True)
            self._emit("EXTRACTING", 0, request.total_frames, "Extracting one PSD")
            extracted = extract_layers(request.psd_path)
            self._emit("CANVAS_MAPPING", 0, request.total_frames, "Building shared canvas mapping")
            canvas = build_canvas(extracted, request.output_size)
            self._emit("CAPABILITIES_MAPPED", 0, request.total_frames, "Preparing stage-two capabilities")
            for frame_index in range(request.total_frames):
                self._ensure_request_valid(request)
                stage_two = self._prepare_stage_two(
                    extracted,
                    canvas,
                    frame_index,
                    prepare_interaction_ui,
                    prepare_photoshop_ui,
                    prepare_design_mockup,
                )
                self._emit("CAMERA_PROJECTED", frame_index, request.total_frames, "Projecting all planes through one camera")
                scene_frame = project_frame(
                    canvas,
                    stage_two.interaction_ui,
                    stage_two.photoshop_ui,
                    stage_two.design_mockup,
                    frame_index,
                )
                self._emit("RENDERING", frame_index, request.total_frames, "Rendering one projected frame")
                rendered = render_frame(scene_frame)
                self._emit("ENCODING", frame_index + 1, request.total_frames, "Encoding one frame sequentially")
                encode_frame(rendered)
            finalize_encoding()
            self._emit("COMPLETED", request.total_frames, request.total_frames, "One video completed")
        finally:
            self._release_run()

    def _prepare_stage_two(
        self,
        extracted: object,
        canvas: object,
        frame_index: int,
        prepare_interaction_ui: Callable[[object, object, int], object],
        prepare_photoshop_ui: Callable[[object, object, int], object],
        prepare_design_mockup: Callable[[object, object, object, int], Sequence[object]],
    ) -> Stage2Results:
        """Run the three independent stage-two capability tasks concurrently."""
        with ThreadPoolExecutor(max_workers=3, thread_name_prefix="compositor-stage2") as executor:
            interaction_future: Future[object] = executor.submit(prepare_interaction_ui, extracted, canvas, frame_index)
            photoshop_future: Future[object] = executor.submit(prepare_photoshop_ui, extracted, canvas, frame_index)
            design_mockup_future: Future[Sequence[object]] = executor.submit(
                prepare_design_mockup,
                extracted,
                canvas,
                self.capabilities,
                frame_index,
            )
            return Stage2Results(
                interaction_ui=interaction_future.result(),
                photoshop_ui=photoshop_future.result(),
                design_mockup=design_mockup_future.result(),
            )

    def _acquire_run(self) -> None:
        """Atomically reserve the agent for one video."""
        with self._run_lock:
            if self._active:
                raise RuntimeError("A compositor pipeline already processes one video")
            self._active = True

    def _release_run(self) -> None:
        """Release the single-video reservation after success or failure."""
        with self._run_lock:
            self._active = False

    @staticmethod
    def _ensure_request_valid(request: VideoRunRequest) -> None:
        """Validate immutable run constraints at frame boundaries."""
        if request.output_size[0] <= 0 or request.output_size[1] <= 0:
            raise ValueError("Output dimensions must be positive")
        if request.fps <= 0:
            raise ValueError("FPS must be positive")
        if request.total_frames < 0:
            raise ValueError("Total frames must not be negative")

    def _emit(self, stage: str, current: int, total: int, message: str) -> None:
        """Publish a deterministic pipeline progress event."""
        if self._progress_callback is not None:
            self._progress_callback(stage, current, total, message)


__all__ = ["CompositorOrchestrator", "Stage2Results", "VideoRunRequest"]
