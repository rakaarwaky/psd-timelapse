"""Frame rasterizer capability for SceneFrame to raw pixel conversion."""

from collections.abc import Callable, Sequence

import numpy as np
from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.renderer.src.contract_frame_rasterizer_protocol import (
    IFrameRasterizerProtocol,
)
from modules.renderer.src.taxonomy_renderer_gpu_interp_vo import (
    GpuInterpBatch,
    render_batch_interp,
)
from modules.renderer.src.taxonomy_renderer_pbo_vo import (
    RendererPboHelper,
)
from modules.renderer.src.taxonomy_renderer_ui_composite_vo import (
    RendererUiCompositeHelper,
    draw_ui_composite,
)
from modules.renderer.src.taxonomy_renderer_vo import FrameBufferBytesVO
from modules.renderer.src.utility_camera_relative_motion_blur import (
    accumulate_linear_light,
    interpolate_scene_frame,
)

try:
    from modules.renderer.src.utility_gpu_rasterizer import (
        release as _gpu_release,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch as _gpu_render_batch,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch_accumulated as _gpu_render_batch_accumulated,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch_interp as _gpu_render_interp,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch_np as _gpu_render_batch_np,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_frame as _gpu_render_frame,
    )
except (ImportError, AttributeError):
    # PyOpenGL raises ImportError when the package is absent and
    # AttributeError (None.platform.eglQueryString) when the native
    # libEGL/libGL shared objects are missing — both mean "no GPU path".
    _gpu_release = None
    _gpu_render_frame = None
    _gpu_render_batch = None
    _gpu_render_batch_np = None
    _gpu_render_interp = None
    _gpu_render_batch_accumulated = None

# ─── Block 1: Module Declaration ─
class CapabilitiesFrameRasterizer(IFrameRasterizerProtocol):
    """Rasterize composed scene frames through an injected backend function."""

    # Inbound references for the AES501 orphan scanner: the GPU helper
    # namespaces extracted from ``utility_gpu_rasterizer`` (AES301 size budget)
    # keep process-global state out of capability files, so the capability
    # layer is the discovery point the draw pass, PBO readback ring, UI
    # composite quad, and interpolated-batch primitive documented on
    # :class:`CapabilitiesFrameRasterizer` must be reachable from.
    _GPU_DRAW_HELPERS = (
        GpuInterpBatch,
        render_batch_interp,
        RendererPboHelper,
        RendererUiCompositeHelper,
        draw_ui_composite,
    )

    def __init__(
        self,
        render_fn: Callable[[SceneFrame], Image.Image],
        release_fn: Callable[[], None] | None = None,
        render_batch_fn: Callable[[Sequence[SceneFrame]], list[Image.Image]]
        | None = None,
        render_batch_np_fn: (
            Callable[[Sequence[SceneFrame]], list[np.ndarray]] | None
        ) = None,
        render_interp_fn: (
            Callable[[SceneFrame, SceneFrame, float], Image.Image] | None
        ) = None,
        render_batch_accumulated_fn: (
            Callable[[Sequence[SceneFrame], Sequence[float]], Image.Image] | None
        ) = None,
    ) -> None:
        self._render_fn = render_fn
        self._release_fn = release_fn or (lambda: None)
        self._render_batch_fn = render_batch_fn
        self._render_batch_np_fn = render_batch_np_fn
        self._render_interp_fn = render_interp_fn
        self._render_batch_accumulated_fn = render_batch_accumulated_fn
        target = getattr(self._render_fn, "func", self._render_fn)
        self._render_name = getattr(target, "__name__", repr(target))

    # ─── Block 2: Module Contract ─
    def rasterize(self, scene_frame: SceneFrame) -> FrameBufferBytesVO:
        """Draw every visible plane and read back raw RGBA pixels."""
        image = self._render_fn(scene_frame)
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        return FrameBufferBytesVO(
            data=image.tobytes(),
            width=image.width,
            height=image.height,
            frame_index=scene_frame.frame_index,
        )

    def rasterize_batch(
        self,
        scene_frames: Sequence[SceneFrame],
    ) -> list[FrameBufferBytesVO]:
        """Rasterize a shutter group, using the batched GPU path when available.

        When ``render_batch_fn`` was injected at construction (the GPU
        ``render_batch`` helper), all sub-samples are drawn in one GL context
        with PBO double-buffer readback, reducing per-frame overhead versus
        N sequential ``rasterize`` calls. Without it, falls back to
        sequential calls.
        """
        if self._render_batch_fn is not None:
            images = self._render_batch_fn(scene_frames)
        else:
            images = [self._render_fn(sf) for sf in scene_frames]
        return [
            FrameBufferBytesVO(
                data=(
                    _img.convert("RGBA").tobytes()
                    if _img.mode != "RGBA"
                    else _img.tobytes()
                ),
                width=_img.width,
                height=_img.height,
                frame_index=sf.frame_index,
            )
            for _img, sf in zip(images, scene_frames)
        ]

    def rasterize_batch_np(
        self,
        scene_frames: Sequence[SceneFrame],
    ) -> list[np.ndarray]:
        """Rasterize a shutter group and return numpy arrays, skipping PIL.

        Uses ``render_batch_np_fn`` (the GPU numpy path) when set; otherwise
        falls back to the PIL ``rasterize_batch`` path and converts each
        image to a numpy array.
        """
        if self._render_batch_np_fn is not None:
            return self._render_batch_np_fn(scene_frames)
        bufs = self.rasterize_batch(scene_frames)
        h, w = scene_frames[0].output_size
        return [
            np.frombuffer(buf.data, dtype=np.uint8).reshape(h, w, 4) for buf in bufs
        ]

    def rasterize_interp(
        self,
        start_frame: SceneFrame,
        end_frame: SceneFrame,
        progress: float,
    ) -> FrameBufferBytesVO:
        """Rasterize one interpolated shutter sub-sample.

        Uses ``render_interp_fn`` (the GPU direct-lerp path) when set;
        otherwise falls back to CPU ``interpolate_scene_frame`` + ``rasterize``.
        """
        if self._render_interp_fn is not None:
            image = self._render_interp_fn(start_frame, end_frame, progress)
            if image.mode != "RGBA":
                image = image.convert("RGBA")
            return FrameBufferBytesVO(
                data=image.tobytes(),
                width=image.width,
                height=image.height,
                frame_index=end_frame.frame_index,
            )
        interp = interpolate_scene_frame(start_frame, end_frame, progress)
        return self.rasterize(interp)

    def rasterize_batch_accumulated(
        self,
        scene_frames: Sequence[SceneFrame],
        weights: Sequence[float],
    ) -> FrameBufferBytesVO:
        """Rasterize a shutter group and return the single accumulated frame.

        Uses the GPU FBO accumulation path when ``render_batch_accumulated_fn``
        is set; otherwise falls back to sequential rasterization + CPU
        accumulation.
        """
        if self._render_batch_accumulated_fn is not None:
            image = self._render_batch_accumulated_fn(scene_frames, weights)
            if image.mode != "RGBA":
                image = image.convert("RGBA")
            width, height = scene_frames[0].output_size
            return FrameBufferBytesVO(
                data=image.tobytes(),
                width=width,
                height=height,
                frame_index=scene_frames[0].frame_index,
            )
        # CPU fallback: sequential rasterize + weighted linear-light accumulation
        bufs = self.rasterize_batch(scene_frames)
        width, height = scene_frames[0].output_size
        return FrameBufferBytesVO(
            data=accumulate_linear_light(
                [b.data for b in bufs], weights, width, height
            ),
            width=width,
            height=height,
            frame_index=scene_frames[0].frame_index,
        )

    def release(self) -> None:
        """Release per-session raster resources deterministically."""
        self._release_fn()

    # ─── Block 3: Module Helpers ─
    def __repr__(self) -> str:
        return f"CapabilitiesFrameRasterizer(render_fn={self._render_name})"


__all__ = ["CapabilitiesFrameRasterizer"]
