"""
Module: Adapter_FFmpeg.py

Tujuan:
    Implementasi FrameOutputPort menggunakan FFmpeg untuk output video.

Masalah:
    Pemisahan antarmuka output frame dengan implementasi teknis FFmpeg agar sistem tetap fleksibel.

Solusi:
    AdapterFFmpeg yang membungkus logika pemanggilan FFmpeg dan manajemen siklus hidup proses encoding.
"""

import os
import subprocess
from typing import Optional, Tuple

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    FrameData,
    FrameOutputPort,
    OutputFormat,
)


class AdapterFFmpeg(FrameOutputPort, AdapterMixin):
    """
    Adapter that pipes frames to an FFmpeg subprocess.
    """

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        """
        Initialize adapter.

        Args:
            ffmpeg_path: Path to ffmpeg executable
        """
        self.ffmpeg_path = ffmpeg_path
        self.process: Optional[subprocess.Popen] = None
        self.width = 0
        self.height = 0
        self.output_path = ""
        self.frames_written = 0

    def initialize(
        self, output_path: str, size: Tuple[int, int], fps: int, format: OutputFormat
    ) -> None:
        """
        Start the FFmpeg process.
        """
        self.width = size[0]
        self.height = size[1]
        self.output_path = output_path

        # Ensure output directory exists
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # Build command: rawvideo (rgba) -> ffmpeg -> output
        # Assuming input is RGBA for now, or match FrameData pixel format
        cmd = [
            self.ffmpeg_path,
            "-y",  # Overwrite
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-s",
            f"{self.width}x{self.height}",
            "-pix_fmt",
            "rgba",  # Assuming we send RGBA bytes
            "-r",
            str(fps),
            "-i",
            "-",  # Input from pipe
            "-c:v",
            "mpeg4",  # Default to H.264
            "-pix_fmt",
            "yuv420p",  # For compatibility
            "-preset",
            "medium",
            "-crf",
            "23",
            output_path,
        ]

        try:
            # Open subprocess with stdin pipe
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError:
            raise RuntimeError(f"FFmpeg not found at {self.ffmpeg_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to start FFmpeg: {e}")

    def write_frame(self, frame: FrameData) -> None:
        """
        Write frame bytes to FFmpeg stdin.
        """
        if not self.process:
            raise RuntimeError("FFmpeg process not initialized")

        # Ensure frame size matches initialization
        if frame.size[0] != self.width or frame.size[1] != self.height:
            raise ValueError(
                f"Frame size mismatch: expected {self.width}x{self.height}, got {frame.size[0]}x{frame.size[1]}"
            )

        try:
            self.process.stdin.write(frame.data)
            self.frames_written += 1
        except BrokenPipeError:
            # Capture inputs to debug why pipe broke
            _, stderr = self.process.communicate()
            raise RuntimeError(f"FFmpeg pipe broken: {stderr.decode('utf-8')}")

    def finalize(self) -> str:
        """
        Close stdin and wait for FFmpeg to finish.
        """
        if self.process:
            self.process.stdin.close()
            stdout, stderr = self.process.communicate()

            if self.process.returncode != 0:
                raise RuntimeError(
                    f"FFmpeg failed with error: {stderr.decode('utf-8')}"
                )

            self.process = None

        return self.output_path

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="FFmpeg Render Adapter",
            version="1.0.0",
            library_name="ffmpeg",
            library_version="N/A",
            capabilities=("video_encoding", "rawvideo_pipe"),
        )

    def health_check(self) -> bool:
        """Check if ffmpeg is available in PATH."""
        try:
            subprocess.run(
                [self.ffmpeg_path, "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def get_progress(self) -> float:
        """
        Get progress (simplified).
        Real implementation would parse stderr for 'frame=...' lines.
        """
        # Placeholder
        return 0.0
