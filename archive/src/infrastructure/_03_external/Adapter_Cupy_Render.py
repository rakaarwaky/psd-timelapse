"""
Module: Adapter_Cupy_Render.py

Tujuan:
    Adapter untuk proses rendering berbasis GPU menggunakan CuPy dan NVENC.

Masalah:
    Rendering ribuan frame pada CPU terlalu lambat untuk alur kerja produksi timelapse.

Solusi:
    Mengalihkan komposit frame dan konversi warna (RGBA ke NV12) ke GPU menggunakan kernel CUDA kustom, lalu mengirimkan hasilnya ke NVENC encoder.
"""

from typing import Any

import cupy as cp  # type: ignore[import-not-found]
import numpy as np

from src.infrastructure._03_external.external_protocol import AdapterInfo, AdapterMixin

from .Adapter_FFmpeg import FFmpegAdapter
from .Concern_Cupy_ColorConverter import CupyColorConverter
from .Concern_Cupy_Compositor import CupyCompositor


class AdapterCupyRender(AdapterMixin):
    """
    Adapter for GPU Rendering using CuPy and NVENC.
    """

    def __init__(self) -> None:
        print("Initializing CupyRendererAdapter...")
        # Lazy init resources on first render to avoid overhead if unused
        self.compositor = None
        self.converter = None
        self.encoder = None
        self.nv12_buffer = None
        self.canvas = None
        self.width = 0
        self.height = 0

    def _init_resources(self, width: int, height: int, fps: int) -> None:
        if self.compositor and self.width == width and self.height == height:  # type: ignore[unreachable]
            return  # type: ignore[unreachable]

        self.width = width
        self.height = height

        # 1. Compositor (Alpha Blend Kernel)
        self.compositor = CupyCompositor()

        # 2. Converter (RGBA->NV12 Kernel)
        self.converter = CupyColorConverter()

        # 3. Canvas & Buffers
        self.canvas = cp.zeros((height, width, 4), dtype=cp.float32)

        # Pre-allocate NV12 Buffer
        nv12_size = int(width * height * 1.5)
        self.nv12_buffer = cp.zeros(nv12_size, dtype=cp.uint8)

    def render(  # type: ignore[no-untyped-def]
        self,
        composited_frames: list[Any],  # Pre-composited PIL frames from Domain
        config,  # RenderConfig
        progress_callback=None,
    ) -> str:
        """
        Encode pre-composited frames to video using GPU (NVENC).

        GPU adapter only does encoding - all compositing is done in Domain.
        """
        # 0. Lazy Init
        self._init_resources(config.width, config.height, config.fps)

        # 1. Initialize Encoder
        # Use localized adapter
        self.encoder = FFmpegAdapter()
        # Note: FFmpegAdapter.initialize should be called here or handled in constructor

        # Calculate total frames from config (composited_frames may be a generator)
        total_frames = (
            int(config.duration * config.fps) if hasattr(config, "duration") else 0
        )
        print("Starting GPU Encode (streaming mode)")

        # 2. Encode each pre-composited frame
        for i, frame in enumerate(composited_frames):
            if isinstance(frame, cp.ndarray):
                # ZERO COPY PATH: Frame is already on GPU (from GpuPipelineManager)
                # Frame is float32 [0.0, 1.0] RGBA (H, W, 4)
                self.canvas[:] = frame  # type: ignore[index]
            else:
                # CPU FALLBACK PATH: Convert PIL to buffer and upload  # type: ignore[index]
                # Convert PIL to numpy array
                frame_np = np.array(frame.convert("RGB")).astype(np.float32) / 255.0

                # Upload to GPU
                frame_gpu = self._upload_to_pinned_memory(
                    np.concatenate(
                        [frame_np, np.ones((*frame_np.shape[:2], 1), dtype=np.float32)],
                        axis=2,
                    )
                )

                # Copy to canvas
                self.canvas[:] = frame_gpu  # type: ignore[index]

            # Convert colorspace  # type: ignore[index]
            canvas_ptr = self.canvas.data.ptr  # type: ignore[union-attr]
            self.converter.convert(  # type: ignore[attr-defined]
                canvas_ptr,
                self.width,
                self.height,
                output_buffer=self.nv12_buffer,  # type: ignore[union-attr]
            )  # type: ignore[union-attr]

            # Encode
            self.encoder.encode_frame(self.nv12_buffer)  # type: ignore[union-attr]

            if progress_callback and i % 30 == 0:  # type: ignore[union-attr]
                progress_callback(i, total_frames)

        self.encoder.release()  # type: ignore[union-attr]
        return config.output_path

    # type: ignore[union-attr]
    def _upload_to_pinned_memory(self, numpy_img: np.ndarray) -> cp.ndarray:  # type: ignore[no-any-return]
        """Helper to move numpy image to GPU via Pinned Memory."""
        h, w, c = numpy_img.shape
        size_bytes = w * h * c * 4  # Float32
        mem = cp.cuda.alloc_pinned_memory(size_bytes)
        pinned_view = np.ndarray((h, w, c), dtype=np.float32, buffer=mem)  # type: ignore[var-annotated]

        if numpy_img.dtype == np.uint8:
            pinned_view[:] = numpy_img.astype(np.float32) / 255.0
        else:
            pinned_view[:] = numpy_img.astype(np.float32)

        return cp.asarray(pinned_view)

    def _render_batch(
        self,
        static_bg_gpu: cp.ndarray,  # type: ignore[no-untyped-def]
        dynamic_assets_gpu: dict[str, Any],
        timeline_actions: list[Any],
        total_frames: int,
        progress_callback=None,
    ) -> None:
        """Execute the render loop entirely on GPU."""
        print(f"Starting GPU Batch Render: {total_frames} frames")

        canvas_ptr = self.canvas.data.ptr  # type: ignore[union-attr]

        for i, frame_config in enumerate(timeline_actions):  # type: ignore[union-attr]
            # 1. Reset Canvas
            self.canvas[:] = static_bg_gpu  # type: ignore[index]

            # 2. Composite with opacity support
            for asset_key, x, y, opacity in frame_config:
                if asset_key in dynamic_assets_gpu:
                    asset = dynamic_assets_gpu[asset_key]
                    # Apply opacity via compositor.calculate_blend(supports opacity parameter)
                    self.compositor.calculate_blend(
                        self.canvas, asset, int(x), int(y), opacity
                    )  # type: ignore[union-attr]

            # 3. Convert  # type: ignore[union-attr]
            self.converter.convert(  # type: ignore[attr-defined]
                canvas_ptr, self.width, self.height, output_buffer=self.nv12_buffer
            )  # type: ignore[union-attr]

            # 4. Encode
            self.encoder.encode_frame(self.nv12_buffer)  # type: ignore[union-attr]

            if progress_callback and i % 30 == 0:  # type: ignore[union-attr]
                progress_callback(i, total_frames)

        self.encoder.release()  # type: ignore[union-attr]

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="GPU Render Adapter (CuPy)",
            version="1.0.0",
            library_name="cupy",
            library_version="N/A",
            capabilities=("gpu_rendering", "alpha_blending", "nv12_conversion"),
        )

    def health_check(self) -> bool:
        """Check if CuPy and CUDA are available."""
        try:
            import cupy as cp

            return cp.cuda.is_available()
        except ImportError:
            return False
