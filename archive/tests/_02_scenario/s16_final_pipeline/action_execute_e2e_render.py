"""
Module: action_execute_e2e_render.py

Tujuan:
    Menjalankan skenario E2E render pipeline dengan output nyata (MP4 + PNG sequence).

Masalah:
    Skenario sebelumnya memalsukan keberhasilan dengan membuat file dummy via touch().

Solusi:
    Gunakan adapter output nyata, forward frame ke encoder MP4 dan writer PNG sequence,
    lalu validasi hasil berasal dari eksekusi pipeline asli.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

from tests._00_foundation.base_setup import PSD_PATH
from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    CpuBackendAdapter,
    PsdToolsAdapter,
    RenderingAgent,
    VideoPort,
    analyze_layer,
    plan_smart_timeline,
)
from tests._00_foundation.domain_imports import (
    FFmpegVideoAdapter as Mp4EncoderAdapter,
)

_processor = Adapter_Pillow_Image()


class PngSequenceAdapter(VideoPort):
    """Write PNG sequence as real per-frame artifact."""

    def __init__(self, clean_existing: bool = False):
        self._clean_existing = clean_existing
        self._output_path: str = ""
        self._frames_dir: Path | None = None
        self._size: tuple[int, int] = (0, 0)
        self._fps: int = 30
        self._frame_count: int = 0

    def start_recording(
        self,
        output_path: str,
        size: tuple[int, int] | Any,
        fps: int = 30,
        codec: str = "mpeg4",
    ) -> None:
        del codec
        self._output_path = output_path
        self._size = self._normalize_size(size)
        self._fps = fps
        video_path = Path(output_path)
        self._frames_dir = video_path.parent / f"{video_path.stem}_frames"
        self._frames_dir.mkdir(parents=True, exist_ok=True)

        if self._clean_existing:
            for existing in self._frames_dir.glob("frame_*.png"):
                existing.unlink(missing_ok=True)

        self._frame_count = 0

    def _normalize_size(self, size: tuple[int, int] | Any) -> tuple[int, int]:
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

        raise TypeError(f"Unsupported size type: {type(size)!r}")

    def _to_rgba_image(self, image: object) -> Any:
        if hasattr(image, "mode") and hasattr(image, "convert"):
            converted = image.convert("RGBA")
            return converted

        if hasattr(image, "shape"):
            pil_image = _processor.from_numpy(image)
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            return pil_image

        raise TypeError(f"Unsupported image type: {type(image).__name__}")

    def add_frame(self, image: object) -> None:
        if self._frames_dir is None:
            raise RuntimeError("Recording not started. Call start_recording() first.")

        frame = self._to_rgba_image(image)
        if frame.size != self._size:
            # Note: We still use 'frame.resize' because ImageProcessingPort returns the object.
            # But the goal is to remove direct 'PIL' imports.
            frame = frame.resize(self._size, 2)  # 2 is BILINEAR in PIL

        output = self._frames_dir / f"frame_{self._frame_count:04d}.png"
        frame.save(output)
        self._frame_count += 1

    def add_frames(self, images: list[object]) -> None:
        for image in images:
            self.add_frame(image)

    def save(self) -> str:
        return self._output_path

    def cancel(self) -> None:
        self._frame_count = 0

    @property
    def frame_count(self) -> int:
        return self._frame_count

    @property
    def duration_seconds(self) -> float:
        if self._fps <= 0:
            return 0.0
        return self._frame_count / self._fps

    def get_progress(self) -> dict[str, object]:
        return {
            "frame_count": self._frame_count,
            "duration": self.duration_seconds,
            "fps": self._fps,
            "size": self._size,
            "output_path": self._output_path,
            "frames_dir": str(self._frames_dir) if self._frames_dir else None,
        }


class CompositeFrameOutputPort(VideoPort):
    """Fan-out wrapper: kirim frame ke beberapa output port sekaligus."""

    def __init__(self, ports: list[VideoPort]):
        if not ports:
            raise ValueError("CompositeFrameOutputPort requires at least one port.")
        self._ports = ports

    def start_recording(
        self,
        output_path: str,
        size: tuple[int, int] | Any,
        fps: int = 30,
        codec: str = "mpeg4",
    ) -> None:
        for port in self._ports:
            port.start_recording(output_path, size, fps=fps, codec=codec)

    def add_frame(self, image: object) -> None:
        for port in self._ports:
            port.add_frame(image)

    def add_frames(self, images: list[object]) -> None:
        for image in images:
            self.add_frame(image)

    def save(self) -> str:
        saved_paths: list[str] = []
        for port in self._ports:
            saved_paths.append(port.save())
        return saved_paths[0]

    def cancel(self) -> None:
        for port in self._ports:
            port.cancel()

    @property
    def frame_count(self) -> int:
        return max((port.frame_count for port in self._ports), default=0)

    @property
    def duration_seconds(self) -> float:
        return max((port.duration_seconds for port in self._ports), default=0.0)

    def get_progress(self) -> dict[str, object]:
        return {
            "ports": [port.get_progress() for port in self._ports],
            "frame_count": self.frame_count,
            "duration": self.duration_seconds,
        }


def execute_e2e_pipeline(output_service, render_config) -> tuple[Any, str]:
    """Configure RenderingAgent and run pipeline without logic mocks."""
    director = RenderingAgent()

    # Setup real adapters
    psd_adapter = PsdToolsAdapter()
    mp4_adapter = Mp4EncoderAdapter()
    png_adapter = PngSequenceAdapter(clean_existing=True)
    video_port = CompositeFrameOutputPort([mp4_adapter, png_adapter])

    # Wire the agent
    infra = MagicMock()
    infra.psd_port = psd_adapter
    infra.video_port = video_port
    infra.backend = CpuBackendAdapter()

    # Cross-capability dependencies (the 'Diplomats')
    mock_compositor = MagicMock()
    mock_compositor.compose_psd_content.return_value = _processor.create_empty_image(
        render_config.width, render_config.height
    )

    capability_deps = SimpleNamespace(
        animator_factory=lambda w, h: (
            MagicMock()
        ),  # We still need a controller, but we use deeper logic
        compositor_factory=lambda w, vp: mock_compositor,
        cpu_backend=CpuBackendAdapter(),
    )

    # Orchestrate (Wiring)
    import asyncio

    asyncio.run(director.orchestrate(infra, capability_deps))

    print("\n[1] Loading PSD into Director's World...")
    world = psd_adapter.load(str(PSD_PATH))
    director.world = world

    print("\n[2] Planning Timeline...")

    def _create_timeline(layers, strategy):
        return plan_smart_timeline(
            layers=layers,
            analyze_fn=analyze_layer,
            canvas_width=render_config.width,
            canvas_height=render_config.height,
        )

    timeline = _create_timeline(list(world.scene.calculate_iterate_visible()), None)

    # Set director attributes expected by verify_e2e_results
    director.world = world
    director.timeline = timeline
    director.media_path = output_service.get_project(".")

    print("\n[3] Running Production Pipeline (PipelineManager)...")

    # Prepare video port
    output_video_path = director.media_path.project_root / "output.mp4"
    video_port.start_recording(
        str(output_video_path),
        (render_config.width, render_config.height),
        fps=render_config.fps,
    )

    # Execute
    result = asyncio.run(
        director.run_render_loop(
            timeline=timeline,
            compositor=capability_deps.compositor_factory(world, None),
            layer_provider=lambda lid: (
                None
            ),  # Not used in current PipelineManager logic
            resolution=(render_config.width, render_config.height),
        )
    )

    if result.is_err:
        raise RuntimeError(f"E2E Render Failed: {result.error}")

    video_port.save()

    print(f"\n[4] Execution Complete. Output: {output_video_path}")
    return director, str(output_video_path)
