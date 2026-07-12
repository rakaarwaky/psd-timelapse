"""
Module: factory_smart_pipeline.py

Tujuan:
    Menyediakan factory function untuk membangun pipeline komponen smart render dalam skenario s07.

Masalah:
    Duplikasi instantiasi komponen di setiap test file mengurangi keterbacaan dan maintainability.

Solusi:
    Factory function yang menerima parameter konfigurasi dan mengembalikan pipeline yang ter-wire.
"""

import os
from pathlib import Path
from typing import Any

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    FFmpegVideoAdapter,
    LayerAnimationService,
    LayerRenderConfig,
    LayerRenderPipeline,
    MediaOutputPath,
    VideoPort,
)

# Use mock adapters for testing (avoid real FFmpeg/OpenEXR dependency)
from .mock_exr_adapter import MockExrAdapter

_processor = Adapter_Pillow_Image()


class PngSequenceAdapter(VideoPort):
    """Write PNG sequence as real per-frame artifact."""

    def __init__(self, clean_existing: bool = True):
        self._clean_existing = clean_existing
        self._output_path: str = ""
        self._frames_dir: Path | None = None
        self._frame_count: int = 0

    def start_recording(
        self,
        output_path: str,
        size: tuple[int, int] | Any,
        fps: int = 30,
        codec: str = "mpeg4",
    ) -> None:
        self._output_path = output_path
        video_path = Path(output_path)
        # Use parent folder directly as frames dir
        self._frames_dir = video_path.parent
        self._frames_dir.mkdir(parents=True, exist_ok=True)
        if self._clean_existing:
            for existing in self._frames_dir.glob("*.png"):
                existing.unlink(missing_ok=True)
        self._frame_count = 0

    def write_frame(self, frame: Any, path: str) -> None:
        """Write frame to disk as PNG using absolute frame number from path."""
        import re

        if hasattr(frame, "state") and frame.state:
            if self._frames_dir:
                # Extract frame number from path (e.g. frame_0119.exr)
                match = re.search(r"frame_(\d+)\.", os.path.basename(path))
                frame_idx = int(match.group(1)) if match else self._frame_count

                filename = f"frame_{frame_idx:05d}.png"
                out_path = self._frames_dir / filename
                frame.state.save(out_path)
            else:
                # Fallback if start_recording wasn't called
                os.makedirs(os.path.dirname(path), exist_ok=True)
                frame.state.save(path.replace(".exr", ".png"))
            self._frame_count += 1

    def add_frame(self, image: object) -> None:
        """Compatibility with VideoPort but unused by current pipeline."""
        pass

    def add_frames(self, images: list[object]) -> None:
        pass

    def save(self) -> str:
        return self._output_path

    def finalize(self) -> str:
        """Compatibility with real adapters."""
        return self.save()

    def cancel(self) -> None:
        self._frame_count = 0

    @property
    def frame_count(self) -> int:
        return self._frame_count

    @property
    def duration_seconds(self) -> float:
        return self._frame_count / 24.0

    def get_progress(self) -> dict:
        return {"frame_count": self._frame_count}


class MultiVideoPort(VideoPort):
    """Broadcasts VideoPort calls to multiple child ports."""

    def __init__(self, ports: list[VideoPort]):
        self._ports = ports

    def start_recording(
        self,
        output_path: str,
        size: tuple[int, int],
        fps: int = 30,
        codec: str = "mpeg4",
    ) -> None:
        for port in self._ports:
            # For FFmpeg, we want the actual .mp4 path
            # For PNG sequence, the adapter handles its own subfolder logic
            port.start_recording(output_path, size, fps, codec)

    def write_frame(self, frame: Any, path: str) -> None:
        for port in self._ports:
            # FFmpegAdapter (via add_frame check) or PngAdapter
            if hasattr(port, "add_frame"):
                # Real VideoPort implementation usually expects image data
                if hasattr(frame, "state") and frame.state:
                    port.add_frame(frame.state)
            if hasattr(port, "write_frame"):
                port.write_frame(frame, path)

    def finalize(self) -> str:
        results = []
        for port in self._ports:
            if hasattr(port, "finalize"):
                results.append(port.finalize())
            elif hasattr(port, "save"):
                results.append(port.save())
        return results[0] if results else ""

    def cancel(self) -> None:
        for port in self._ports:
            port.cancel()

    @property
    def frame_count(self) -> int:
        return self._ports[0].frame_count if self._ports else 0

    @property
    def duration_seconds(self) -> float:
        return self._ports[0].duration_seconds if self._ports else 0.0

    def get_progress(self) -> dict:
        return self._ports[0].get_progress() if self._ports else {}


def create_smart_pipeline(
    width: int,
    height: int,
    output_dir: str,
    output_path_obj: MediaOutputPath,
) -> LayerRenderPipeline:
    """Create the full render pipeline."""

    # 1. Create shared config
    render_config = LayerRenderConfig(
        output_dir=output_dir,
        fps=24,
        canvas_width=width,
        canvas_height=height,
        enable_video=True,
    )

    # 2. Create animation service
    animation_service = LayerAnimationService(render_config)

    # 3. Configure Ports (Dual Output: PNG + MP4)
    exr_adapter = MockExrAdapter()
    png_adapter = PngSequenceAdapter(clean_existing=True)
    ffmpeg_adapter = FFmpegVideoAdapter()

    video_port = MultiVideoPort([png_adapter, ffmpeg_adapter])

    # 4. Create Pipeline
    from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Cursor import (
        PillowCursorAdapter,
    )

    cursor_adapter = PillowCursorAdapter(icon_size=48)

    pipeline = LayerRenderPipeline(
        config=render_config,
        animation_service=animation_service,
        exr_port=exr_adapter,
        video_port=video_port,
        media_output=output_path_obj,
        cursor_port=cursor_adapter,
    )
    return pipeline
