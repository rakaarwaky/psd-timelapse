"""Render context capability for compute backend resolution and lifecycle."""

import logging
from typing import Any

from modules.shared.src.renderer.contract_render_context_protocol import (
    RenderContextProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    RenderBackendKind,
    RenderContextVO,
    RenderDeviceConfigVO,
    RenderSessionVO,
)

_LOGGER = logging.getLogger(__name__)

# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesRenderContext(RenderContextProtocol):
    """Resolve and manage the graphics compute context (GPU or CPU fallback)."""

    def __init__(self, device_config: RenderDeviceConfigVO | None = None) -> None:
        self._device_config = device_config or RenderDeviceConfigVO()
        self._session: RenderSessionVO | None = None
        self._gpu_release: Any = None

    # ─── Block 2: Protocol ABC Method Implementation ──────────
    def probe_backend(self) -> RenderBackendKind:
        """Report the compute backend this environment resolves to."""
        if self._probe_gpu_pipeline():
            return RenderBackendKind.GPU
        return RenderBackendKind.CPU

    def acquire_session(self, config: RenderDeviceConfigVO) -> RenderSessionVO:
        """Bind one compute session for the requested output configuration."""
        if (
            self._session is not None
            and self._session.context.width == config.width
            and self._session.context.height == config.height
            and self._session.active
        ):
            return self._session
        self.release_session()
        context = RenderContextVO(
            backend=self.probe_backend(),
            width=config.width,
            height=config.height,
        )
        self._session = RenderSessionVO(context=context)
        return self._session

    def release_session(self) -> None:
        """Release the active compute session and its GL resources."""
        if self._gpu_release is not None:
            try:
                self._gpu_release()
            except (RuntimeError, OSError):
                pass
            self._gpu_release = None
        if self._session is not None:
            self._session = RenderSessionVO(
                context=self._session.context, active=False
            )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def _probe_gpu_pipeline(self) -> bool:
        """Return whether the EGL/PyOpenGL GPU pipeline imports and initializes."""
        try:
            from modules.renderer.src.utility_gpu_rasterizer import init_pipeline

            return init_pipeline(
                self._device_config.width, self._device_config.height
            )
        except (ImportError, RuntimeError, OSError, ValueError, AttributeError):
            _LOGGER.warning(
                "GPU pipeline probe failed, falling back to CPU backend",
                exc_info=True,
            )
            return False

    def __repr__(self) -> str:
        session = "active" if self._session and self._session.active else "idle"
        return f"CapabilitiesRenderContext(session={session})"


__all__ = ["CapabilitiesRenderContext"]
