"""
Module: Adapter_Video_FFmpeg.py

Tujuan:
    Adapter konkret untuk encoding video menggunakan FFmpeg melalui piping (stdin).

Masalah:
    Kebutuhan untuk mengubah sequence frame gambar (PIL/Numpy) menjadi format video (MP4/WebM) secara efisien dan in-memory.

Solusi:
    Implementasi FFmpegVideoAdapter yang mengelola proses subprocess FFmpeg, menangani penulisan frame ke stdin, dan mendukung berbagai codec seperti H.264/H.265.
"""

import os
import subprocess
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union


class QualityPreset(str, Enum):
    """Video encoding quality presets."""

    LOW = "low"  # Fast encoding, larger file
    MEDIUM = "medium"  # Balanced
    HIGH = "high"  # Slower encoding, smaller file
    ULTRA = "ultra"  # Slowest encoding, best compression


class VideoCodec(str, Enum):
    """Supported video codecs."""

    H264 = "mpeg4"  # H.264/AVC
    H264_OPEN = "mpeg4"  # H.264 via OpenH264 (no GPL)
    H265 = "libx265"  # H.265/HEVC
    VP9 = "libvpx-vp9"  # VP9 (WebM)
    RAW = "rawvideo"  # No compression


@dataclass
class EncodingConfig:
    """Configuration for video encoding."""

    codec: str = "mpeg4"
    quality: QualityPreset = QualityPreset.MEDIUM
    crf: int = 23  # 0-51, lower = better quality
    preset: str = "medium"  # ultrafast to veryslow
    pixel_format: str = "yuv420p"

    @classmethod
    def from_quality(
        cls, quality: QualityPreset, codec: str = "mpeg4"
    ) -> "EncodingConfig":
        """Create config from quality preset."""
        presets = {
            QualityPreset.LOW: ("ultrafast", 28),
            QualityPreset.MEDIUM: ("medium", 23),
            QualityPreset.HIGH: ("slow", 20),
            QualityPreset.ULTRA: ("veryslow", 18),
        }
        preset, crf = presets[quality]
        return cls(codec=codec, quality=quality, crf=crf, preset=preset)


class FFmpegVideoAdapter:
    """
    Adapter implementing VideoPort via FFmpeg subprocess.

    Pipes raw RGBA frames to FFmpeg stdin for encoding.
    Supports H.264 (mpeg4), H.265/HEVC (libx265), and other codecs.

    Usage:
        adapter = FFmpegVideoAdapter()
        adapter.start_recording("output.mp4", (1920, 1080), fps=30)
        for frame in frames:
            adapter.add_frame(frame)
        path = adapter.save()
    """

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        """
        Initialize the adapter.

        Args:
            ffmpeg_path: Path to ffmpeg executable. Defaults to "ffmpeg".
        """
        self._ffmpeg_path = ffmpeg_path
        self._process: Optional[subprocess.Popen] = None
        self._output_path: str = ""
        self._size: Tuple[int, int] = (0, 0)
        self._fps: int = 30
        self._codec: str = "mpeg4"
        self._frame_count: int = 0
        self._encoding_config: Optional[EncodingConfig] = None
        self._progress_callback: Optional[Callable[[Dict], None]] = None
        self._target_frame_count: Optional[int] = None

    def start_recording(
        self,
        output_path: str,
        size: Union[Tuple[int, int], Any],
        fps: int = 30,
        codec: str = "mpeg4",
        quality: Union[QualityPreset, str] = QualityPreset.MEDIUM,
        crf: Optional[int] = None,
        progress_callback: Optional[Callable[[Dict], None]] = None,
        target_frames: Optional[int] = None,
        aspect_ratio: Optional[str] = None,
    ) -> None:
        """
        Initialize video recording session.

        Spawns an FFmpeg subprocess that reads raw RGBA frames from stdin
        and encodes them to the specified output path.

        Args:
            output_path: Destination file path (.mp4 recommended).
            size: Video dimensions as (width, height).
            fps: Frames per second. Default 30.
            codec: Video codec (mpeg4, libx265). Default mpeg4.
            quality: Quality preset (low, medium, high, ultra). Default medium.
            crf: Custom CRF value (0-51). Overrides quality preset if set.
            progress_callback: Callback function for progress updates.
            target_frames: Expected total frames for progress calculation.

        Raises:
            RuntimeError: If recording already in progress.
            RuntimeError: If FFmpeg not found.
        """
        if self._process is not None:
            raise RuntimeError("Recording already in progress")

        # Normalize quality preset
        if isinstance(quality, str):
            quality = QualityPreset(quality.lower())

        # Create encoding config
        self._encoding_config = EncodingConfig.from_quality(quality, codec)
        if crf is not None:
            self._encoding_config.crf = max(0, min(51, crf))

        normalized_size = self._normalize_size(size)

        self._output_path = output_path
        self._size = normalized_size
        self._fps = fps
        self._codec = codec
        self._frame_count = 0
        self._progress_callback = progress_callback
        self._target_frame_count = target_frames
        self._aspect_ratio = aspect_ratio

        # Ensure output directory exists
        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # Build FFmpeg command
        cmd = self._build_ffmpeg_command(normalized_size, fps)

        try:
            self._process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            # Notify callback of recording start
            self._notify_progress("started")

        except FileNotFoundError:
            raise RuntimeError(
                f"FFmpeg not found at '{self._ffmpeg_path}'. "
                "Install FFmpeg or provide the correct path."
            )

    def _normalize_size(self, size: Union[Tuple[int, int], Any]) -> Tuple[int, int]:
        """
        Normalize size input to a simple (width, height) tuple.

        Accepts:
        - Tuple[int, int]
        - Viewport-like object with `.width/.height`
        - Viewport-like object with `.dimensions.width/.dimensions.height`
        """
        if isinstance(size, tuple) and len(size) == 2:
            return int(size[0]), int(size[1])

        width = getattr(size, "width", None)
        height = getattr(size, "height", None)
        if width is not None and height is not None:
            return int(width), int(height)

        dimensions = getattr(size, "dimensions", None)
        if dimensions is not None:
            d_width = getattr(dimensions, "width", None)
            d_height = getattr(dimensions, "height", None)
            if d_width is not None and d_height is not None:
                return int(d_width), int(d_height)

        raise TypeError(f"Unsupported size type for video recording: {type(size)!r}")

    def _build_ffmpeg_command(self, size: Tuple[int, int], fps: int) -> List[str]:
        """Build the FFmpeg command based on encoding config."""
        width, height = size
        config = self._encoding_config

        cmd = [
            self._ffmpeg_path,
            "-y",  # Overwrite output
            "-loglevel",
            "error",  # Keep stderr small to avoid pipe back-pressure
            "-f",
            "rawvideo",  # Input format
            "-vcodec",
            "rawvideo",
            "-s",
            f"{width}x{height}",  # Frame size
            "-pix_fmt",
            "rgba",  # Input pixel format (PIL RGBA)
            "-r",
            str(fps),  # Frame rate
            "-i",
            "-",  # Read from stdin
        ]

        # Codec-specific options
        if self._codec in ("libx265", "mpeg4"):
            cmd.extend(
                [
                    "-c:v",
                    self._codec,
                    "-preset",
                    config.preset,
                    "-crf",
                    str(config.crf),
                    "-pix_fmt",
                    config.pixel_format,
                ]
            )

            # H.265 specific options
            if self._codec == "libx265":
                cmd.extend(["-tag:v", "hvc1"])  # Better compatibility

        elif self._codec == "mpeg4":
            cmd.extend(
                [
                    "-c:v",
                    "mpeg4",
                    "-pix_fmt",
                    config.pixel_format,
                    "-b:v",
                    "2M",  # Bitrate for OpenH264 (doesn't support CRF well)
                ]
            )

        elif self._codec == "libvpx-vp9":
            # VP9 for WebM
            cmd.extend(
                [
                    "-c:v",
                    "libvpx-vp9",
                    "-crf",
                    str(config.crf),
                    "-b:v",
                    "0",  # Use CRF mode
                    "-pix_fmt",
                    "yuv420p",
                ]
            )
        else:
            # Generic codec
            cmd.extend(
                [
                    "-c:v",
                    self._codec,
                    "-pix_fmt",
                    config.pixel_format,
                ]
            )

        # Add web-optimized MP4 flags for H.264 variants
        if self._codec in ("mpeg4", "libx265", "mpeg4"):
            cmd.extend(["-movflags", "+faststart"])

        # Enforce aspect ratio if specified (e.g. "9:16" for portrait)
        if self._aspect_ratio:
            cmd.extend(["-aspect", self._aspect_ratio])

        cmd.append(self._output_path)

        return cmd

    def add_frame(self, image: object) -> None:
        """
        Add a single frame to the video stream.

        Accepts PIL Image or numpy array. Converts to raw RGBA bytes
        and pipes to FFmpeg stdin.

        Args:
            image: Frame image (PIL Image or numpy array with shape HxWxC).

        Raises:
            RuntimeError: If recording not started.
            RuntimeError: If FFmpeg pipe is broken.
            ValueError: If frame dimensions don't match recording size.
        """
        if self._process is None or self._process.stdin is None:
            raise RuntimeError("Recording not started. Call start_recording() first.")

        raw_bytes = self._image_to_bytes(image)

        try:
            self._process.stdin.write(raw_bytes)
            self._frame_count += 1

            # Notify progress callback
            if self._frame_count % 10 == 0:  # Notify every 10 frames to reduce overhead
                self._notify_progress("encoding")

        except BrokenPipeError:
            _, stderr = self._process.communicate()
            raise RuntimeError(
                f"FFmpeg pipe broken: {stderr.decode('utf-8', errors='replace')}"
            )

    def add_frames(self, images: List[object]) -> None:
        """
        Add multiple frames at once.

        Args:
            images: List of frame images.
        """
        for image in images:
            self.add_frame(image)

    def save(self) -> str:
        """
        Finalize and save the video file.

        Closes FFmpeg stdin and waits for the process to complete.

        Returns:
            Path to the saved video file.

        Raises:
            RuntimeError: If no recording in progress.
            RuntimeError: If FFmpeg encoding fails.
        """
        if self._process is None:
            raise RuntimeError("No recording in progress.")

        try:
            # Notify final encoding progress
            self._notify_progress("finalizing")

            proc = self._process
            if proc.stdin:
                try:
                    proc.stdin.close()
                except Exception:
                    # Already closed by upstream flow.
                    pass
                proc.stdin = None

            stderr = b""
            try:
                _, stderr = proc.communicate(timeout=300)  # 5 min timeout
            except subprocess.TimeoutExpired:
                proc.kill()
                _, stderr = proc.communicate(timeout=10)
                raise RuntimeError("FFmpeg encoding timed out after 300 seconds.")

            if proc.returncode != 0:
                error_msg = stderr.decode("utf-8", errors="replace")
                raise RuntimeError(f"FFmpeg encoding failed: {error_msg}")

            # Notify completion
            self._notify_progress("completed")

            return self._output_path
        finally:
            self._process = None

    def cancel(self) -> None:
        """
        Cancel recording and clean up resources.

        Kills the FFmpeg process and removes any partial output file.
        """
        if self._process is not None:
            try:
                self._process.kill()
                self._process.communicate(timeout=5)
            except Exception:
                pass
            finally:
                self._process = None

        # Clean up partial output file
        if self._output_path and os.path.exists(self._output_path):
            try:
                os.remove(self._output_path)
            except OSError:
                pass

        self._frame_count = 0

        # Notify cancellation
        self._notify_progress("cancelled")

    def generate_black_video(
        self, path: str, width: int, height: int, duration: int = 1
    ) -> bool:
        """Generate a black video placeholder using FFmpeg."""
        cmd = [
            self._ffmpeg_path,
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s={width}x{height}:d={duration}",
            "-vcodec",
            "mpeg4",
            "-pix_fmt",
            "yuv420p",
            "-b:v",
            "2M",
            "-t",
            str(duration),
            path,
        ]
        try:
            subprocess.run(
                cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    @property
    def frame_count(self) -> int:
        """Get current number of frames recorded."""
        return self._frame_count

    @property
    def duration_seconds(self) -> float:
        """Get current video duration in seconds."""
        if self._fps <= 0:
            return 0.0
        return self._frame_count / self._fps

    def get_progress(self) -> Dict[str, object]:
        """
        Get recording progress info.

        Returns:
            Dict with frame_count, duration, fps, size, codec, output_path,
            is_recording, and optionally progress_percent if target_frames was set.
        """
        progress = {
            "frame_count": self._frame_count,
            "duration": self.duration_seconds,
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

    def _notify_progress(self, status: str) -> None:
        """Notify progress callback if set."""
        if self._progress_callback:
            try:
                progress_info = self.get_progress()
                progress_info["status"] = status
                self._progress_callback(progress_info)
            except Exception:
                pass  # Don't let callback errors break encoding

    # ─── Internal Helpers ───────────────────────────────────────────

    def _image_to_bytes(self, image: object) -> bytes:
        """
        Convert a PIL Image or numpy array to raw RGBA bytes.

        Validates that the frame dimensions match the recording size.

        Args:
            image: PIL Image or numpy array.

        Returns:
            Raw RGBA bytes.

        Raises:
            ValueError: If frame size doesn't match recording size.
            TypeError: If image type is not supported.
        """
        # Check if it's a PIL Image (check first — 'mode' is a specific discriminator)
        if hasattr(image, "mode") and hasattr(image, "tobytes"):
            pil_image = image
            # Ensure RGBA mode
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")

            if pil_image.size != self._size:
                raise ValueError(
                    f"Frame size mismatch: expected {self._size[0]}x{self._size[1]}, "
                    f"got {pil_image.size[0]}x{pil_image.size[1]}"
                )
            return pil_image.tobytes()

        # Check if it's a numpy array
        if hasattr(image, "tobytes") and hasattr(image, "shape"):
            arr = image
            if len(arr.shape) == 3:
                h, w = arr.shape[0], arr.shape[1]
            else:
                raise ValueError(f"Expected 3D array (H, W, C), got shape {arr.shape}")

            if (w, h) != self._size:
                raise ValueError(
                    f"Frame size mismatch: expected {self._size[0]}x{self._size[1]}, "
                    f"got {w}x{h}"
                )
            return arr.tobytes()

        raise TypeError(
            f"Unsupported image type: {type(image).__name__}. "
            "Expected PIL Image or numpy array."
        )

    # ─── Factory Methods ───────────────────────────────────────────

    @classmethod
    def with_h264(cls, ffmpeg_path: str = "ffmpeg") -> "FFmpegVideoAdapter":
        """Create adapter configured for H.264 encoding."""
        adapter = cls(ffmpeg_path)
        adapter._codec = "mpeg4"
        return adapter

    @classmethod
    def with_h264_open(cls, ffmpeg_path: str = "ffmpeg") -> "FFmpegVideoAdapter":
        """Create adapter configured for H.264 via OpenH264."""
        adapter = cls(ffmpeg_path)
        adapter._codec = "mpeg4"
        return adapter

    @classmethod
    def with_h265(cls, ffmpeg_path: str = "ffmpeg") -> "FFmpegVideoAdapter":
        """Create adapter configured for H.265/HEVC encoding."""
        adapter = cls(ffmpeg_path)
        adapter._codec = "libx265"
        return adapter
