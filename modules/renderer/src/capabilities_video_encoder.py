"""Video encoder capability for streaming raw frames into FFmpeg."""

import asyncio
import logging
import os
from collections.abc import Callable, Sequence
from typing import Any, Final, cast

from modules.renderer.src.contract_renderer_protocol import (
    IVideoEncoderProtocol,
)
from modules.renderer.src.taxonomy_renderer_constant import (
    CANCEL_WAIT_TIMEOUT_SECONDS,
    ENCODING_TIMEOUT_SECONDS,
    FFMPEG_EVENT_LOOP_UNAVAILABLE,
    FFMPEG_TIMEOUT_MESSAGE,
    PROGRESS_REPORT_INTERVAL,
)
from modules.renderer.src.taxonomy_renderer_error import VideoEncodingError
from modules.renderer.src.taxonomy_renderer_vo import RecordingParams
from modules.renderer.src.utility_video_encoder import (
    build_ffmpeg_command_args,
    image_to_raw_bytes,
    normalize_recording_size,
    prepare_output_file,
    prepare_output_sequence,
    resolve_encoding_config,
    resolve_ffmpeg_codec,
)
from modules.shared.src.taxonomy_common_vo import FilePath, FrameCount

_LOGGER: Final = logging.getLogger(__name__)

_STDERR_TAIL_LINES: int = 20


# ─── Block 1: Module Declaration ─
class CapabilitiesVideoEncoder(IVideoEncoderProtocol):
    """Stream raw RGBA frames sequentially into an FFmpeg subprocess pipe."""

    _STDERR_KEEP_BYTES: int = 1_048_576

    def __init__(self, ffmpeg_path: str = "ffmpeg") -> None:
        self._ffmpeg_path = ffmpeg_path
        self._process: Any | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._output_path: str = ""
        self._size: tuple[int, int] = (0, 0)
        self._fps: int = 30
        self._codec: str = "libx264"
        self._frame_count: int = 0
        self._encoding_config: Any | None = None
        self._progress_callback: Callable[[dict[str, object]], None] | None = None
        self._target_frame_count: int | None = None
        self._aspect_ratio: str | None = None
        self._stderr_task: asyncio.Task[None] | None = None
        self._stderr_chunks: list[bytes] = []

    # ─── Block 2: Module Contract ─
    def start_recording(self, request: RecordingParams) -> None:
        """Spawn the encoder subprocess for one output video."""
        if self._process is not None:
            raise VideoEncodingError(
                "Recording already in progress. Call save() or cancel() first."
            )
        codec, normalized_size, abs_output_path, encoding_config = (
            self._resolve_recording_config(request)
        )
        cmd = self._apply_recording_session_state(
            request, codec, normalized_size, abs_output_path, encoding_config
        )
        self._process = self._spawn_ffmpeg_process(cmd)

    def add_frame(self, image: object) -> None:
        """Stream one raw RGBA frame into the encoder stdin pipe."""
        if self._process is None or self._process.stdin is None:
            raise VideoEncodingError(
                "Recording not started. Call start_recording() first."
            )
        raw_bytes = image_to_raw_bytes(image)
        self._write_frame_bytes(raw_bytes)

    def save(self) -> FilePath:
        """Finalize the encoding and return the written video path."""
        proc = self._process
        if proc is None:
            raise VideoEncodingError("No recording in progress.")
        try:
            self._notify_progress("finalizing")
            if self._loop is None:
                raise VideoEncodingError(FFMPEG_EVENT_LOOP_UNAVAILABLE)
            self._close_stdin(proc)
            stderr = self._drain_and_wait(proc)
            self._ensure_ffmpeg_success(proc, stderr)
            self._notify_progress("completed")
            return FilePath(value=self._output_path)
        finally:
            self._release_recording_loop()

    def cancel(self) -> None:
        """Kill the subprocess and remove the partial output of a live recording."""
        import shutil as _shutil

        was_recording = self._process is not None
        self._terminate_active_process()
        if was_recording and self._output_path and os.path.exists(self._output_path):
            try:
                if os.path.isdir(self._output_path):
                    _shutil.rmtree(self._output_path, ignore_errors=True)
                else:
                    os.remove(self._output_path)
            except OSError:
                pass
        self._frame_count = 0
        self._notify_progress("cancelled")

    def get_progress(self) -> dict[str, object]:
        """Return recording progress metrics for observability."""
        progress: dict[str, object] = {
            "frame_count": self.frame_count.value,
            "duration": (self._frame_count / self._fps if self._fps > 0 else 0.0),
            "fps": self._fps,
            "size": self._size,
            "codec": self._codec,
            "output_path": self._output_path,
            "is_recording": self._process is not None,
        }
        if self._target_frame_count and self._target_frame_count > 0:
            progress["target_frames"] = self._target_frame_count
            progress["progress_percent"] = min(
                100.0, (self._frame_count / self._target_frame_count) * 100
            )
        return progress

    @property
    def frame_count(self) -> FrameCount:
        """Return the number of frames written so far."""
        return FrameCount(value=self._frame_count)

    # ─── Block 3: Module Helpers ─
    def _resolve_recording_config(
        self, request: RecordingParams
    ) -> tuple[str, tuple[int, int], str, Any]:
        """Resolve codec, normalized size, output path, and encoding config."""
        if request.png_sequence:
            # PNG sequence: skip the codec probe entirely and use PNG explicitly.
            codec = "png"
        else:
            codec = resolve_ffmpeg_codec(self._ffmpeg_path, request.codec)

        if request.png_sequence:
            # Output is a directory of frames.
            abs_output_path = prepare_output_sequence(str(request.output_path.value))
        else:
            abs_output_path = prepare_output_file(str(request.output_path.value))

        encoding_config = resolve_encoding_config(
            codec,
            request.config,
            request.crf,
            request.preset,
        )
        self._encoding_config = encoding_config
        normalized_size = normalize_recording_size(request.size)
        return codec, normalized_size, abs_output_path, encoding_config

    def _apply_recording_session_state(
        self,
        request: RecordingParams,
        codec: str,
        normalized_size: tuple[int, int],
        abs_output_path: str,
        encoding_config: Any,
    ) -> Sequence[str]:
        """Apply session state and build the FFmpeg command arguments."""
        self._output_path = abs_output_path
        self._size = normalized_size
        self._fps = int(request.fps)
        self._codec = codec
        self._frame_count = 0
        self._progress_callback = self._coerce_progress_callback(
            request.progress_callback
        )
        self._target_frame_count = request.target_frames
        self._aspect_ratio = (
            request.aspect_ratio.value if request.aspect_ratio is not None else None
        )
        return build_ffmpeg_command_args(
            ffmpeg_path=self._ffmpeg_path,
            output_path=abs_output_path,
            size=normalized_size,
            fps=self._fps,
            codec=codec,
            config=encoding_config,
            aspect_ratio=self._aspect_ratio,
            png_sequence=request.png_sequence,
        )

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
            raise VideoEncodingError(
                f"FFmpeg binary not found at '{self._ffmpeg_path}'. "
                "Install FFmpeg and ensure it is on PATH."
            ) from exc
        self._stderr_task = self._loop.create_task(self._pump_stderr(process))
        self._notify_progress("started")
        return process

    def _write_frame_bytes(self, raw_bytes: bytes) -> None:
        """Write one raw frame to FFmpeg stdin and advance the frame counter."""
        process: Any = self._process
        try:
            process.stdin.write(raw_bytes)
            if self._loop is None:
                raise VideoEncodingError(FFMPEG_EVENT_LOOP_UNAVAILABLE)
            self._loop.run_until_complete(process.stdin.drain())
        except OSError as exc:
            raise VideoEncodingError(
                f"FFmpeg pipe error: {exc} | stderr: "
                f"{self._collect_stderr().decode('utf-8', errors='replace')}"
            ) from exc
        self._frame_count += 1
        if self._frame_count % PROGRESS_REPORT_INTERVAL == 0:
            self._notify_progress("encoding")

    async def _pump_stderr(self, proc: Any) -> None:
        """Consume FFmpeg stderr continuously so the pipe buffer never blocks it."""
        if proc.stderr is None:
            return
        try:
            while True:
                chunk = await proc.stderr.read(65536)
                if not chunk:
                    break
                self._stderr_chunks.append(chunk)
                if sum(len(c) for c in self._stderr_chunks) > self._STDERR_KEEP_BYTES:
                    self._stderr_chunks = self._stderr_chunks[-16:]
        except (OSError, ValueError):
            pass

    def _collect_stderr(self) -> bytes:
        """Return the stderr the pump task accumulated so far. Never blocks."""
        return b"".join(self._stderr_chunks)

    def _close_stdin(self, proc: Any) -> None:
        """Close FFmpeg stdin so the encoder finalizes its output."""
        if not proc.stdin:
            return
        try:
            proc.stdin.close()
        except OSError as exc:
            raise VideoEncodingError(f"FFmpeg stdin close failed: {exc}") from exc

    def _drain_and_wait(self, proc: Any) -> bytes:
        """Wait for FFmpeg to exit, then collect the stderr the pump drained."""
        loop = self._loop
        if loop is None:
            raise VideoEncodingError(FFMPEG_EVENT_LOOP_UNAVAILABLE)
        try:
            loop.run_until_complete(
                asyncio.wait_for(proc.wait(), timeout=ENCODING_TIMEOUT_SECONDS)
            )
            if self._stderr_task is not None:
                loop.run_until_complete(
                    asyncio.wait_for(self._stderr_task, timeout=5.0)
                )
        except (TimeoutError, asyncio.CancelledError) as exc:
            proc.kill()
            loop.run_until_complete(proc.wait())
            raise VideoEncodingError(FFMPEG_TIMEOUT_MESSAGE) from exc
        return b"".join(self._stderr_chunks)

    @staticmethod
    def _tail_stderr(stderr: bytes, max_lines: int = _STDERR_TAIL_LINES) -> str:
        """Return the last *max_lines* of stderr, prefixed with a truncation note."""
        text = stderr.decode("utf-8", errors="replace")
        lines = text.splitlines()
        if len(lines) <= max_lines:
            return text
        kept = lines[-max_lines:]
        return f"[{len(lines) - max_lines} earlier lines omitted]\n" + "\n".join(kept)

    @staticmethod
    def _ensure_ffmpeg_success(proc: Any, stderr: bytes) -> None:
        """Raise when FFmpeg exited with a non-zero status."""
        if proc.returncode != 0:
            _LOGGER.error(
                "FFmpeg encoding failed (full stderr follows)\n%s",
                stderr.decode("utf-8", errors="replace"),
            )
            raise VideoEncodingError(
                f"FFmpeg encoding failed:\n"
                f"{CapabilitiesVideoEncoder._tail_stderr(stderr)}"
            )

    def _release_recording_loop(self) -> None:
        """Close the event loop and drop the process reference."""
        if self._stderr_task is not None and not self._stderr_task.done():
            self._stderr_task.cancel()
        self._stderr_task = None
        self._stderr_chunks.clear()
        self._process = None
        if self._loop is not None:
            self._loop.close()
            self._loop = None

    def _terminate_active_process(self) -> None:
        """Kill a running recorder, then release loop resources."""
        if self._process is None:
            self._release_recording_loop()
            return
        try:
            self._process.kill()
            if self._loop is not None:
                self._loop.run_until_complete(
                    asyncio.wait_for(
                        self._process.wait(), timeout=CANCEL_WAIT_TIMEOUT_SECONDS
                    )
                )
        except OSError:
            pass
        finally:
            self._release_recording_loop()

    def _notify_progress(self, status: str) -> None:
        """Notify progress callback if set. Never propagates callback errors."""
        if callable(self._progress_callback):
            try:
                progress_info = self.get_progress()
                progress_info["status"] = status
                self._progress_callback(progress_info)
            except (TypeError, ValueError, RuntimeError, OSError):
                _LOGGER.warning(
                    "progress callback failed (status=%s); "
                    "the UI may stop receiving updates",
                    status,
                    exc_info=True,
                )

    @staticmethod
    def _coerce_progress_callback(
        progress_callback: object | None,
    ) -> Callable[[dict[str, object]], None] | None:
        """Return a typed progress callback when a callable one is provided."""
        if callable(progress_callback):
            return cast("Callable[[dict[str, object]], None]", progress_callback)
        return None

    def __repr__(self) -> str:
        recording = "recording" if self._process is not None else "idle"
        return f"CapabilitiesVideoEncoder(state={recording})"


__all__ = ["CapabilitiesVideoEncoder"]
