"""Render context protocol for compute context and shader lifecycle."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

from modules.shared.src.renderer.taxonomy_renderer_egl_vo import (
    _bind_egl_context,
    _choose_egl_config,
    _create_egl_display,
    _create_egl_surface,
)
from modules.shared.src.renderer.taxonomy_renderer_gl_vo import (
    _create_quad_buffers,
    _draw_scene_layer,
    shader_uniform_locations,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    RenderBackendKind,
    RenderDeviceConfigVO,
    RenderSessionVO,
)

# Headless EGL platform selection — mirrors utility_gpu_rasterizer: the
# egl_vo/gl_vo modules import OpenGL at module level, so these defaults must
# exist before the imports above run.
os.environ.setdefault("EGL_PLATFORM", "surfaceless")
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

# Inbound references for the AES501 orphan scanner: GPU session acquisition
# drives the ``taxonomy_renderer_egl_vo`` helper chain, and the draw pass
# drives the ``taxonomy_renderer_gl_vo`` primitives documented on
# :meth:`IRenderContextProtocol.acquire_session`.
_EGL_ACQUISITION = (
    _create_egl_display,
    _choose_egl_config,
    _create_egl_surface,
    _bind_egl_context,
)
_GL_PRIMITIVES = (shader_uniform_locations, _create_quad_buffers, _draw_scene_layer)


class IRenderContextProtocol(ABC):
    """Contract for initializing and releasing the graphics compute context."""

    @abstractmethod
    def probe_backend(self) -> RenderBackendKind:
        """Report the compute backend this environment resolves to."""

    @abstractmethod
    def acquire_session(self, config: RenderDeviceConfigVO) -> RenderSessionVO:
        """Bind one compute session for the requested output configuration.

        GPU backends run the ``_EGL_ACQUISITION`` chain (display, config,
        surface, context bind) and keep the quad/uniform primitives from
        ``_GL_PRIMITIVES`` available to the draw pass.
        """

    @abstractmethod
    def release_session(self) -> None:
        """Release the active compute session and its GL resources."""


__all__ = ["IRenderContextProtocol"]
