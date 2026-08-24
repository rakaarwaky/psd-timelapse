"""Technical rendering capabilities for 3D camera projection and video encoding."""

import asyncio
import os
import subprocess  # nosec B404 - argument-list FFmpeg invocation only, no shell
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, cast

from PIL import Image

from modules.compositor.src.utility_technical_rendering import (
    render_scene_software,
)
from modules.compositor.src.utility_video_encoder import (
    build_black_video_command_args,
    build_ffmpeg_command_args,
    image_to_raw_bytes,
    normalize_recording_size,
    prepare_output_file,
    resolve_encoding_config,
    resolve_ffmpeg_codec,
)
from modules.shared.src.common.taxonomy_common_vo import Duration, FilePath, FrameCount
from modules.shared.src.compositor.contract_technical_rendering_protocol import (
    RecordingRequestSpec,
    TechnicalRenderingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DEFAULT_FPS,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    EncodingConfig,
    SceneFrame,
)

_FFMPEG_LOOP_UNAVAILABLE = "FFmpeg event loop is not available"


class CapabilitiesTechnicalRendering(TechnicalRenderingProtocol):
    """Render composed frames through an injected raster function and encode via FFmpeg."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(
        self,
        ffmpeg_path: str = "ffmpeg",
        *,
        render_fn: Callable[[SceneFrame], Image.Image] | None = None,
        release_fn: Callable[[], None] | None = None,
    ) -> None:
        self._ffmpeg_path = ffmpeg_path
        self._render_fn = render_fn or render_scene_software
        self._release_fn = release_fn or (lambda: None)
        self._process: Any | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._output_path: str = ""
        self._size: tuple[int, int] = (0, 0)
        self._fps: int = DEFAULT_FPS
        self._codec: str = "libx264"
        self._frame_count: int = 0
        self._encoding_config: EncodingConfig | None = None
        self._progress_callback: Callable[[dict[str, object]], None] | None = None
        self._target_frame_count: int | None = None
        self._aspect_ratio: str | None = None

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def render(
        self, scene_frame: SceneFrame, work_dir: Path | None = None
    ) -> Image.Image:
        """Render one composed scene frame through the injected raster function."""
        del work_dir
        return self._render_fn(scene_frame)

    def _resolve_recording_config(
        self, request: RecordingRequestSpec
    ) -> tuple[str, tuple[int, int], str, EncodingConfig]:
        """Resolve codec, normalized size, output path, and encoding config."""
        codec = resolve_ffmpeg_codec(self._ffmpeg_path, request.codec.value)
        encoding_config = resolve_encoding_config(
            codec,
            request.config,
            request.crf.value if request.crf is not None else None,
            request.preset.value if request.preset is not None else None,
        )
        self._encoding_config = encoding_config
        normalized_size = normalize_recording_size(request.size)
        abs_output_path = prepare_output_file(request.output_path.value)
        return codec, normalized_size, abs_output_path, encoding_config

    def _apply_recording_session_state(
        self,
        request: RecordingRequestSpec,
        codec: str,
        normalized_size: tuple[int, int],
        abs_output_path: str,
        encoding_config: EncodingConfig,
    ) -> Sequence[str]:
        """Apply session state and build the FFmpeg command arguments."""
        self._output_path = abs_output_path
        self._size = normalized_size
        self._fps = int(request.fps.fps)
        self._codec = codec
        self._frame_count = 0
        self._progress_callback = self._coerce_progress_callback(
            request.progress_callback
        )
        self._target_frame_count = (
            request.target_frames.value
            if request.target_frames is not None
            else None
        )
        self._aspect_ratio = (
            request.aspect_ratio.value
            if request.aspect_ratio is not None
            else None
        )
        return build_ffmpeg_command_args(
            ffmpeg_path=self._ffmpeg_path,
            output_path=abs_output_path,
            size=normalized_size,
            fps=self._fps,
            codec=codec,
            config=encoding_config,
            aspect_ratio=self._aspect_ratio,
        )

    def start_recording(self, request: RecordingRequestSpec) -> None:
        """Start asynchronous FFmpeg recording child process."""
        if self._process is not None:
            raise RuntimeError("Recording already in progress. Call save() or cancel() first.")
        codec, normalized_size, abs_output_path, encoding_config = (
            self._resolve_recording_config(request)
        )
        cmd = self._apply_recording_session_state(
            request, codec, normalized_size, abs_output_path, encoding_config
        )
        self._process = self._spawn_ffmpeg_process(cmd)

    def add_frame(self, image: object) -> None:
        """Add a single frame to the video stream."""
        # Step 10: Require an active recording stream.
        if self._process is None or self._process.stdin is None:
            raise RuntimeError("Recording not started. Call start_recording() first.")

        # Step 11: Encode the Pillow frame into raw RGBA bytes.
        raw_bytes = image_to_raw_bytes(image)

        # Step 12: Write the bytes to FFmpeg stdin, surfacing stderr on failure.
        self._write_frame_bytes(raw_bytes)

    def add_frames(self, images: Sequence[object]) -> None:
        """Add multiple frames sequentially."""
        # Step 13: Write every frame in order through add_frame().
        for image in images:
            self.add_frame(image)

    def save(self) -> FilePath:
        """Finalize and save the video file."""
        # Step 14: Require an active recording.
        proc = self._process
        if proc is None:
            raise RuntimeError("No recording in progress.")

        try:
            # Step 15: Announce finalization and close the stdin pipe.
            self._notify_progress("finalizing")
            if self._loop is None:
                raise RuntimeError(_FFMPEG_LOOP_UNAVAILABLE)
            self._close_stdin(proc)

            # Step 16: Drain stderr and wait for FFmpeg to finish.
            stderr = self._drain_and_wait(proc)

            # Step 17: Fail loudly when FFmpeg exits with an error.
            self._ensure_ffmpeg_success(proc, stderr)

            # Step 18: Notify completion and return the saved file path.
            self._notify_progress("completed")
            return FilePath(value=self._output_path)
        finally:
            self._release_recording_loop()

    def cancel(self) -> None:
        """Cancel recording and clean up resources."""
        # Step 19: Kill any running process and release raster resources.
        self._terminate_active_process()

        # Step 20: Remove the partial output file when present.
        if self._output_path and os.path.exists(self._output_path):
            try:
                os.remove(self._output_path)
            except OSError:
                pass

        # Step 21: Reset counters and notify cancellation.
        self._frame_count = 0
        self._notify_progress("cancelled")

    def generate_black_video(
        self, path: str, width: int, height: int, duration: int = 1
    ) -> bool:
        """Generate a black video placeholder using FFmpeg."""
        # Step 22: Build the FFmpeg lavfi black-source command.
        cmd = build_black_video_command_args(
            self._ffmpeg_path, path, width, height, duration
        )

        # Step 23: Run FFmpeg and report whether encoding succeeded.
        try:
            res = subprocess.run(  # nosec B603 - fixed lavfi args, no shell
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            return res.returncode == 0
        except FileNotFoundError:
            return False

    @property
    def frame_count(self) -> FrameCount:
        """Get current number of frames recorded."""
        # Step 24: Wrap the raw counter in the domain VO.
        return FrameCount(value=self._frame_count)

    @property
    def duration_seconds(self) -> Duration:
        """Get current video duration in seconds."""
        # Step 25: Report zero duration when FPS is not set.
        if self._fps <= 0:
            return Duration(seconds=0.0)
        # Step 26: Convert the recorded frame count into seconds.
        return Duration(seconds=self._frame_count / self._fps)

    def get_progress(self) -> dict[str, object]:
        """Get recording progress info."""
        # Step 27: Collect the base recording metrics.
        progress: dict[str, object] = {
            "frame_count": self.frame_count.value,
            "duration": self.duration_seconds.seconds,
            "fps": self._fps,
            "size": self._size,
            "codec": self._codec,
            "output_path": self._output_path,
            "is_recording": self._process is not None,
        }
        # Step 28: Attach target progress when a target is configured.
        if self._target_frame_count and self._target_frame_count > 0:
            progress["target_frames"] = self._target_frame_count
            progress["progress_percent"] = min(
                100.0, (self._frame_count / self._target_frame_count) * 100
            )
        return progress

    def _notify_progress(self, status: str) -> None:
        """Notify progress callback if set. Never propagates callback errors."""
        if callable(self._progress_callback):
            try:
                progress_info = self.get_progress()
                progress_info["status"] = status
                self._progress_callback(progress_info)
            except (TypeError, ValueError, RuntimeError, OSError):
                pass

    def _coerce_progress_callback(
        self, progress_callback: object | None
    ) -> Callable[[dict[str, object]], None] | None:
        """Return a typed progress callback when a callable one is provided."""
        if callable(progress_callback):
            return cast("Callable[[dict[str, object]], None]", progress_callback)
        return None

    def _spawn_ffmpeg_process(self, cmd: Sequence[str]) -> Any:
        """Spawn the async FFmpeg child process on a fresh event loop."""
        self._loop = asyncio.new_event_loop()
        try:
            process = self._loop.run_until_complete(
                asyncio.create_subprocess_exec(
                    *cmd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.PIPE,
                )
            )
        except FileNotFoundError as exc:
            self._loop.close()
            self._loop = None
            raise RuntimeError(f"FFmpeg binary not found at '{self._ffmpeg_path}'") from exc
        self._notify_progress("started")
        return process

    def _write_frame_bytes(self, raw_bytes: bytes) -> None:
        """Write one raw frame to FFmpeg stdin and advance the frame counter."""
        process: Any = self._process
        try:
            process.stdin.write(raw_bytes)
            if self._loop is None:
                raise RuntimeError(_FFMPEG_LOOP_UNAVAILABLE)
            self._loop.run_until_complete(process.stdin.drain())
        except OSError as exc:
            raise RuntimeError(
                f"FFmpeg pipe error: {exc} | stderr: "
                f"{self._collect_stderr().decode('utf-8', errors='replace')}"
            ) from exc
        self._frame_count += 1
        if self._frame_count % 10 == 0:
            self._notify_progress("encoding")

    def _collect_stderr(self) -> bytes:
        """Best-effort read of pending FFmpeg stderr for error messages."""
        if self._loop is None or self._process is None or self._process.stderr is None:
            return b""
        try:
            return self._loop.run_until_complete(self._process.stderr.read())
        except OSError:
            return b""

    def _close_stdin(self, proc: Any) -> None:
        """Close FFmpeg stdin so the encoder finalizes its output."""
        if not proc.stdin:
            return
        try:
            proc.stdin.close()
        except OSError as exc:
            raise RuntimeError(f"FFmpeg stdin close failed: {exc}") from exc

    def _drain_and_wait(self, proc: Any) -> bytes:
        """Drain stderr and wait for FFmpeg exit under a hard timeout."""
        loop = self._loop
        if loop is None:
            raise RuntimeError(_FFMPEG_LOOP_UNAVAILABLE)
        stderr = b""
        try:
            if proc.stderr is not None:
                stderr = loop.run_until_complete(
                    asyncio.wait_for(proc.stderr.read(), timeout=300)
                )
            loop.run_until_complete(asyncio.wait_for(proc.wait(), timeout=300))
        except TimeoutError as exc:
            proc.kill()
            loop.run_until_complete(proc.wait())
            raise RuntimeError("FFmpeg encoding timed out after 300 seconds.") from exc
        return stderr

    @staticmethod
    def _ensure_ffmpeg_success(proc: Any, stderr: bytes) -> None:
        """Raise when FFmpeg exited with a non-zero status."""
        if proc.returncode != 0:
            raise RuntimeError(
                f"FFmpeg encoding failed: {stderr.decode('utf-8', errors='replace')}"
            )

    def _release_recording_loop(self) -> None:
        """Release the injected raster backend, close the loop, drop process."""
        self._release_fn()
        self._process = None
        if self._loop is not None:
            self._loop.close()
            self._loop = None

    def _terminate_active_process(self) -> None:
        """Kill a running recorder, then release raster and loop resources."""
        if self._process is None:
            self._release_recording_loop()
            return
        try:
            self._process.kill()
            if self._loop is not None:
                self._loop.run_until_complete(
                    asyncio.wait_for(self._process.wait(), timeout=5)
                )
        except OSError:
            pass
        finally:
            self._release_recording_loop()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesTechnicalRendering()"
