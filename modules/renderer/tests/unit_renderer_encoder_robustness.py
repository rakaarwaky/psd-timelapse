"""Encoder robustness: continuous FFmpeg stderr draining and safe cancellation."""

from __future__ import annotations

import asyncio
import shutil
import threading
from collections.abc import Awaitable
from pathlib import Path

import pytest
from PIL import Image

from modules.renderer.src import capabilities_video_encoder as encoder_module
from modules.renderer.src.capabilities_video_encoder import CapabilitiesVideoEncoder
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.renderer.taxonomy_renderer_error import VideoEncodingError
from modules.shared.src.renderer.taxonomy_renderer_vo import RecordingParams

PIPE_BUFFER_BYTES = 65_536
_WIDTH, _HEIGHT = 320, 240
_FRAME = Image.new("RGBA", (_WIDTH, _HEIGHT), (200, 30, 30, 255)).tobytes()


class _FakeStdin:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


class _FakeStderr:
    """Fake FFmpeg stderr pipe recording every read size it is asked for."""

    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = list(chunks)
        self.read_sizes: list[int] = []

    async def read(self, n: int = -1) -> bytes:
        self.read_sizes.append(n)
        if not self._chunks:
            return b""
        return self._chunks.pop(0)


class _FakeFFmpeg:
    """Minimal stand-in for the asyncio subprocess that runs FFmpeg."""

    def __init__(self, stderr: _FakeStderr | None = None) -> None:
        self.stderr = stderr
        self.stdin = _FakeStdin()
        self.returncode: int | None = None
        self.killed = False
        self.wait_calls = 0

    def kill(self) -> None:
        self.killed = True

    async def wait(self) -> int:
        self.wait_calls += 1
        self.returncode = 0
        return 0


class _HangingFFmpeg(_FakeFFmpeg):
    """Never exits until it is killed, mimicking a wedged encoder."""

    async def wait(self) -> int:
        self.wait_calls += 1
        if not self.killed:
            await asyncio.sleep(30)
        self.returncode = -9
        return self.returncode


class _CancellingFFmpeg(_FakeFFmpeg):
    """Raises CancelledError on the first wait, then exits when killed."""

    async def wait(self) -> int:
        self.wait_calls += 1
        if self.wait_calls == 1:
            raise asyncio.CancelledError
        self.returncode = 0
        return 0


def _run(coro: Awaitable[None]) -> None:
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(coro)
    finally:
        loop.close()


def _recording_params(output_path: Path) -> RecordingParams:
    return RecordingParams(
        output_path=FilePath(value=str(output_path)),
        size=(_WIDTH, _HEIGHT),
        fps=30,
        codec="libx264",
        quality="medium",
        crf=28,
        preset="ultrafast",
    )


def _verbose_ffmpeg_args(output_path: Path) -> list[str]:
    """FFmpeg args that flood stderr while frames are still being piped in."""
    return [
        "ffmpeg",
        "-y",
        "-loglevel",
        "trace",
        "-stats",
        "-stats_period",
        "0.001",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{_WIDTH}x{_HEIGHT}",
        "-pix_fmt",
        "rgba",
        "-r",
        "30",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        str(output_path),
    ]


def test_pump_stderr_reads_bounded_chunks_until_eof() -> None:
    stderr = _FakeStderr([b"x" * 70_000, b"y" * 70_000])
    process = _FakeFFmpeg(stderr=stderr)
    capability = CapabilitiesVideoEncoder()

    _run(capability._pump_stderr(process))

    assert stderr.read_sizes == [65_536, 65_536, 65_536]
    assert capability._collect_stderr() == b"x" * 70_000 + b"y" * 70_000


def test_collect_stderr_never_reads_the_pipe() -> None:
    stderr = _FakeStderr([b"frame=    1\r\n"])
    process = _FakeFFmpeg(stderr=stderr)
    capability = CapabilitiesVideoEncoder()
    _run(capability._pump_stderr(process))
    reads_after_pump = len(stderr.read_sizes)

    collected = capability._collect_stderr()

    assert collected == b"frame=    1\r\n"
    assert len(stderr.read_sizes) == reads_after_pump
    assert -1 not in stderr.read_sizes


def test_pump_stderr_keeps_only_the_tail_when_over_limit() -> None:
    chunks = [f"chunk-{index:02d}".encode().ljust(100_000, b".") for index in range(40)]
    process = _FakeFFmpeg(stderr=_FakeStderr(list(chunks)))
    capability = CapabilitiesVideoEncoder()

    _run(capability._pump_stderr(process))

    assert capability._stderr_chunks == chunks[-16:]


def test_drain_and_wait_returns_pumped_stderr_without_reading_the_pipe() -> None:
    stderr = _FakeStderr([b"video:1kbytes\r\n"])
    process = _FakeFFmpeg(stderr=stderr)
    capability = CapabilitiesVideoEncoder()
    loop = asyncio.new_event_loop()
    capability._loop = loop
    capability._process = process
    try:
        capability._stderr_task = loop.create_task(capability._pump_stderr(process))

        collected = capability._drain_and_wait(process)
    finally:
        loop.close()

    assert collected == b"video:1kbytes\r\n"
    assert process.wait_calls >= 1
    assert len(stderr.read_sizes) == 2


def test_drain_and_wait_kills_ffmpeg_on_encoding_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(encoder_module, "ENCODING_TIMEOUT_SECONDS", 0.05)
    process = _HangingFFmpeg(stderr=_FakeStderr([]))
    capability = CapabilitiesVideoEncoder()
    loop = asyncio.new_event_loop()
    capability._loop = loop
    capability._process = process
    try:
        with pytest.raises(VideoEncodingError, match="timed out"):
            capability._drain_and_wait(process)
    finally:
        loop.close()

    assert process.killed is True
    assert process.wait_calls >= 2


def test_drain_and_wait_kills_ffmpeg_when_cancelled_mid_finalize() -> None:
    process = _CancellingFFmpeg(stderr=_FakeStderr([]))
    capability = CapabilitiesVideoEncoder()
    loop = asyncio.new_event_loop()
    capability._loop = loop
    capability._process = process
    try:
        with pytest.raises(VideoEncodingError, match="timed out"):
            capability._drain_and_wait(process)
    finally:
        loop.close()

    assert process.killed is True
    assert process.wait_calls == 2


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg binary not on PATH")
def test_real_ffmpeg_encode_survives_verbose_stderr(tmp_path: Path) -> None:
    """A real encode whose stderr passes the pipe buffer while frames flow in."""
    output_path = tmp_path / "backpressure.mp4"
    capability = CapabilitiesVideoEncoder()
    frame_count = 600

    def _kill_wedged_encoder() -> None:
        process = capability._process
        if process is not None:
            process.kill()

    watchdog = threading.Timer(60.0, _kill_wedged_encoder)
    watchdog.daemon = True
    watchdog.start()
    try:
        capability._output_path = str(output_path)
        capability._process = capability._spawn_ffmpeg_process(
            _verbose_ffmpeg_args(output_path)
        )
        for _ in range(frame_count):
            capability.add_frame(_FRAME)
        stderr_during_encoding = capability._collect_stderr()
        saved = capability.save()
    finally:
        watchdog.cancel()

    assert len(stderr_during_encoding) > PIPE_BUFFER_BYTES
    assert Path(saved.value) == output_path
    assert output_path.stat().st_size > 0


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg binary not on PATH")
def test_save_then_idle_cancel_preserves_completed_video(tmp_path: Path) -> None:
    output_path = tmp_path / "output.mp4"
    capability = CapabilitiesVideoEncoder()
    capability.start_recording(_recording_params(output_path))
    for _ in range(30):
        capability.add_frame(_FRAME)
    saved = capability.save()

    assert Path(saved.value) == output_path
    assert output_path.is_file()

    capability.cancel()

    assert output_path.is_file()
    assert output_path.stat().st_size > 0


def test_live_cancel_removes_partial_output(tmp_path: Path) -> None:
    partial = tmp_path / "partial.mp4"
    partial.write_bytes(b"unfinished encode")
    capability = CapabilitiesVideoEncoder()
    loop = asyncio.new_event_loop()
    capability._process = _FakeFFmpeg(stderr=_FakeStderr([]))
    capability._loop = loop
    capability._output_path = str(partial)

    capability.cancel()

    assert not partial.exists()
    assert capability._process is None
    assert loop.is_closed() is True


def test_idle_cancel_without_recording_keeps_any_existing_file(
    tmp_path: Path,
) -> None:
    output_path = tmp_path / "previous.mp4"
    output_path.write_bytes(b"finished encode")
    capability = CapabilitiesVideoEncoder()
    capability._output_path = str(output_path)

    capability.cancel()

    assert output_path.is_file()


def test_ffmpeg_failure_message_is_truncated_to_last_20_lines() -> None:
    """A large stderr body is truncated in the raised message but logged in full."""
    stderr = b"\n".join(f"line-{i}".encode() for i in range(100))
    result = CapabilitiesVideoEncoder._tail_stderr(stderr, 20)
    lines = result.splitlines()
    assert len(lines) == 21  # 20 kept + 1 truncation note
    assert "80 earlier lines omitted" in lines[0]
    assert lines[-1] == "line-99"


def test_prepare_output_file_refuses_symlink(tmp_path: Path) -> None:
    """A symlink planted at the output path is not followed for deletion."""
    target = tmp_path / "target.mp4"
    target.write_bytes(b"do not delete me")
    link = tmp_path / "link.mp4"
    link.symlink_to(target)

    from modules.shared.src.renderer.utility_video_encoder import prepare_output_file

    with pytest.raises(FileNotFoundError, match="symlink"):
        prepare_output_file(str(link))

    assert target.is_file(), "symlink target must survive"
