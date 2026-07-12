"""
Module: test_video_adapter.py

Tujuan:
    Memverifikasi fungsionalitas `FFmpegVideoAdapter`: konversi frame PIL/numpy ke bytes, lifecycle recording (start/add/save/cancel), dan penghitungan progress.

Masalah:
    Adapter FFmpeg mengelola proses subprocess dan streaming frame; bug pada konversi format gambar atau state management menyebabkan video corrupt atau proses zombie.

Solusi:
    Menggunakan `patch(subprocess.Popen)` dan mock PIL image untuk memvalidasi state machine recording serta kalkulasi durasi tanpa menjalankan FFmpeg nyata.
"""

import os
import sys
from typing import Tuple
from unittest.mock import MagicMock, patch

import pytest

# Add src to path for direct import
sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../src"))
)

# Mock the VideoPort import to avoid cascade imports
from typing import Protocol, runtime_checkable


@runtime_checkable
class MockVideoPort(Protocol):
    """Mock VideoPort for testing."""

    def start_recording(
        self,
        output_path: str,
        size: Tuple[int, int],
        fps: int = 30,
        codec: str = "mpeg4",
    ) -> None: ...
    def add_frame(self, image: object) -> None: ...
    def add_frames(self, images: list) -> None: ...
    def save(self) -> str: ...
    def cancel(self) -> None: ...


# Create the mock module structure
mock_video_port = MagicMock()
mock_video_port.VideoPort = MockVideoPort
sys.modules["src.core._01_taxonomy._05_contracts._01_ports.media.video_port"] = (
    mock_video_port
)

# Direct import using exec to avoid triggering __init__.py imports
import importlib.util

spec = importlib.util.spec_from_file_location(
    "Adapter_Video_FFmpeg",
    os.path.join(
        os.path.dirname(__file__),
        "../../../src/infrastructure/_03_external/_01_render/Adapter_Video_FFmpeg.py",
    ),
)
_module = importlib.util.module_from_spec(spec)
sys.modules["Adapter_Video_FFmpeg"] = _module
spec.loader.exec_module(_module)
FFmpegVideoAdapter = _module.FFmpegVideoAdapter
QualityPreset = _module.QualityPreset
EncodingConfig = _module.EncodingConfig


class TestFFmpegVideoAdapterInit:
    """Tests for adapter initialization."""

    def test_default_ffmpeg_path(self):
        adapter = FFmpegVideoAdapter()
        assert adapter._ffmpeg_path == "ffmpeg"

    def test_custom_ffmpeg_path(self):
        adapter = FFmpegVideoAdapter(ffmpeg_path="/usr/local/bin/ffmpeg")
        assert adapter._ffmpeg_path == "/usr/local/bin/ffmpeg"

    def test_initial_state(self):
        adapter = FFmpegVideoAdapter()
        assert adapter.frame_count == 0
        assert adapter.duration_seconds == 0.0
        assert adapter._process is None


class TestFrameConversion:
    """Tests for image-to-bytes conversion."""

    def test_pil_image_to_bytes(self):
        """Test converting PIL Image to raw bytes."""
        adapter = FFmpegVideoAdapter()
        adapter._size = (100, 100)

        # Create mock PIL image
        mock_image = MagicMock()
        mock_image.mode = "RGBA"
        mock_image.size = (100, 100)
        mock_image.tobytes.return_value = b"\x00" * (100 * 100 * 4)

        result = adapter._image_to_bytes(mock_image)
        assert len(result) == 100 * 100 * 4
        mock_image.tobytes.assert_called_once()

    def test_pil_image_auto_converts_to_rgba(self):
        """Test that non-RGBA PIL images are converted."""
        adapter = FFmpegVideoAdapter()
        adapter._size = (50, 50)

        mock_rgba = MagicMock()
        mock_rgba.mode = "RGBA"
        mock_rgba.size = (50, 50)
        mock_rgba.tobytes.return_value = b"\x00" * (50 * 50 * 4)

        mock_image = MagicMock()
        mock_image.mode = "RGB"
        mock_image.size = (50, 50)
        mock_image.convert.return_value = mock_rgba

        result = adapter._image_to_bytes(mock_image)
        mock_image.convert.assert_called_once_with("RGBA")

    def test_numpy_array_to_bytes(self):
        """Test converting numpy array to raw bytes."""
        adapter = FFmpegVideoAdapter()
        adapter._size = (100, 50)

        # Create a mock that doesn't have 'mode' attribute to simulate numpy array
        mock_array = MagicMock(spec=["tobytes", "shape"])
        mock_array.shape = (50, 100, 4)  # H, W, C
        mock_array.tobytes.return_value = b"\x00" * (100 * 50 * 4)

        result = adapter._image_to_bytes(mock_array)
        assert len(result) == 100 * 50 * 4

    def test_size_mismatch_raises_error(self):
        """Test that frame size mismatch raises ValueError."""
        adapter = FFmpegVideoAdapter()
        adapter._size = (1920, 1080)

        mock_image = MagicMock()
        mock_image.mode = "RGBA"
        mock_image.size = (100, 100)  # Wrong size

        with pytest.raises(ValueError, match="Frame size mismatch"):
            adapter._image_to_bytes(mock_image)

    def test_unsupported_type_raises_error(self):
        """Test that unsupported types raise TypeError."""
        adapter = FFmpegVideoAdapter()
        adapter._size = (100, 100)

        with pytest.raises(TypeError, match="Unsupported image type"):
            adapter._image_to_bytes("not an image")


class TestRecordingLifecycle:
    """Tests for recording start/save/cancel lifecycle."""

    def test_start_recording_sets_params(self):
        """Test that start_recording sets recording parameters."""
        adapter = FFmpegVideoAdapter()

        with patch("subprocess.Popen") as mock_popen:
            mock_process = MagicMock()
            mock_popen.return_value = mock_process

            adapter.start_recording("/tmp/test.mp4", (1920, 1080), fps=30)

            assert adapter._size == (1920, 1080)
            assert adapter._fps == 30
            assert adapter._output_path == "/tmp/test.mp4"
            assert adapter._process is not None

    def test_double_start_raises_error(self):
        """Test that starting recording twice raises RuntimeError."""
        adapter = FFmpegVideoAdapter()

        with patch("subprocess.Popen") as mock_popen:
            mock_popen.return_value = MagicMock()
            adapter.start_recording("/tmp/test.mp4", (1920, 1080))

            with pytest.raises(RuntimeError, match="Recording already in progress"):
                adapter.start_recording("/tmp/test2.mp4", (1920, 1080))

    def test_add_frame_without_start_raises_error(self):
        """Test that adding frame without starting raises RuntimeError."""
        adapter = FFmpegVideoAdapter()

        with pytest.raises(RuntimeError, match="Recording not started"):
            adapter.add_frame(MagicMock())

    def test_frame_count_increments(self):
        """Test that frame_count increments on add_frame."""
        adapter = FFmpegVideoAdapter()

        with patch("subprocess.Popen") as mock_popen:
            mock_process = MagicMock()
            mock_process.stdin = MagicMock()
            mock_popen.return_value = mock_process

            adapter.start_recording("/tmp/test.mp4", (100, 100))
            assert adapter.frame_count == 0

            mock_image = MagicMock()
            mock_image.mode = "RGBA"
            mock_image.size = (100, 100)
            mock_image.tobytes.return_value = b"\x00" * (100 * 100 * 4)

            adapter.add_frame(mock_image)
            assert adapter.frame_count == 1

            adapter.add_frame(mock_image)
            assert adapter.frame_count == 2

    def test_duration_calculation(self):
        """Test duration_seconds calculation."""
        adapter = FFmpegVideoAdapter()
        adapter._fps = 30
        adapter._frame_count = 90

        assert adapter.duration_seconds == 3.0

    def test_save_returns_path(self):
        """Test that save() returns the output path."""
        adapter = FFmpegVideoAdapter()
        adapter._output_path = "/tmp/video.mp4"

        with patch("subprocess.Popen") as mock_popen:
            mock_process = MagicMock()
            mock_process.stdin = MagicMock()
            mock_process.communicate.return_value = (b"", b"")
            mock_process.returncode = 0
            mock_popen.return_value = mock_process

            adapter.start_recording("/tmp/video.mp4", (100, 100))
            path = adapter.save()

            assert path == "/tmp/video.mp4"
            assert adapter._process is None

    def test_cancel_cleans_up(self):
        """Test that cancel() kills process and cleans up."""
        adapter = FFmpegVideoAdapter()

        with patch("subprocess.Popen") as mock_popen:
            mock_process = MagicMock()
            mock_process.stdin = MagicMock()
            mock_popen.return_value = mock_process

            adapter.start_recording("/tmp/test.mp4", (100, 100))
            adapter._frame_count = 10

            with patch("os.path.exists", return_value=False):
                adapter.cancel()

            assert adapter._process is None
            assert adapter._frame_count == 0
            mock_process.kill.assert_called_once()

    def test_get_progress_returns_dict(self):
        """Test that get_progress returns expected keys."""
        adapter = FFmpegVideoAdapter()
        adapter._fps = 30
        adapter._size = (1920, 1080)
        adapter._frame_count = 150

        progress = adapter.get_progress()

        assert progress["frame_count"] == 150
        assert progress["duration"] == 5.0
        assert progress["fps"] == 30
        assert progress["size"] == (1920, 1080)
