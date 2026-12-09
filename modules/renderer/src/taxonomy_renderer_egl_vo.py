"""Raw EGL stack acquisition for the GPU rasterizer.

Device enumeration, display creation, config choice, pbuffer surface and
context binding: every step takes the handles it needs as arguments and returns
the next one, so this module holds no process-global state. That is also why it
lives in taxonomy rather than in a sibling ``utility_*`` module: AES201 forbids
a utility from importing another utility, and the rasterizer that owns
``_PIPELINE`` (decision D3 keeps that pair process-global, in exactly one
module) has to call these helpers.

Device choice is deliberate. With ``EGL_PLATFORM=device`` the enumerators match
the DRM render node from ``PSD_TL_EGL_RENDER_NODE`` (default
``/dev/dri/renderD128``) and open a platform display for that one device only;
nothing here falls back to an arbitrary device, so the display iGPU is never
used for rendering. Any other value — unset or ``surfaceless`` — takes the
legacy ``eglGetDisplay(EGL_DEFAULT_DISPLAY)`` path CI relies on.

``OpenGL.EGL`` is imported at module level, so this module must only ever be
imported after the rasterizer has set ``EGL_PLATFORM`` and
``PYOPENGL_PLATFORM`` at the top of its own import.
"""

from __future__ import annotations

import ctypes
import os
from typing import TYPE_CHECKING

# _GLError: stub for except-blocks that catch it. When OpenGL is available
# the real OpenGL.error.Error is used; otherwise this stub class is the
# fallback. TYPE_CHECKING keeps mypy from seeing two definitions.
if TYPE_CHECKING:
    from OpenGL.error import Error as _GLError
else:
    class _GLError(Exception):
        """Stub for OpenGL.error.Error when the EGL import failed."""


try:
    from OpenGL.EGL import (
        EGL_ALPHA_SIZE,
        EGL_BLUE_SIZE,
        EGL_DEFAULT_DISPLAY,
        EGL_DEPTH_SIZE,
        EGL_GREEN_SIZE,
        EGL_HEIGHT,
        EGL_NO_CONTEXT,
        EGL_NO_SURFACE,
        EGL_NONE,
        EGL_OPENGL_API,
        EGL_OPENGL_BIT,
        EGL_PBUFFER_BIT,
        EGL_RED_SIZE,
        EGL_RENDERABLE_TYPE,
        EGL_SURFACE_TYPE,
        EGL_WIDTH,
        EGLConfig,
        EGLError,
        EGLint,
        eglBindAPI,
        eglChooseConfig,
        eglCreateContext,
        eglCreatePbufferSurface,
        eglGetDisplay,
        eglGetError,
        eglInitialize,
        eglMakeCurrent,
    )
    from OpenGL.error import Error as _GLErrorReal
    _GLError = _GLErrorReal
    _egl_available = True
except (ImportError, AttributeError):
    # PyOpenGL's EGL platform probe calls eglQueryString on a None display
    # when no GPU/EGL is available, raising AttributeError at import time.
    # Stub out the symbols so downstream call sites degrade gracefully.
    _egl_available = False
    EGL_ALPHA_SIZE = EGL_BLUE_SIZE = EGL_DEFAULT_DISPLAY = None
    EGL_DEPTH_SIZE = EGL_GREEN_SIZE = EGL_HEIGHT = None
    EGL_NO_CONTEXT = EGL_NO_SURFACE = EGL_NONE = None
    EGL_OPENGL_API = EGL_OPENGL_BIT = EGL_PBUFFER_BIT = None
    EGL_RED_SIZE = EGL_RENDERABLE_TYPE = EGL_SURFACE_TYPE = None
    EGL_WIDTH = None
    EGLConfig = type("EGLConfig", (), {})
    EGLError = type("EGLError", (Exception,), {})
    EGLint = int
    eglBindAPI = eglChooseConfig = eglCreateContext = None
    eglCreatePbufferSurface = eglGetDisplay = eglGetError = None
    eglInitialize = eglMakeCurrent = None

# EGL constants not provided by PyOpenGL's high-level wrappers.
# EGL_PLATFORM_DEVICE_EXT selects the device platform for
# eglGetPlatformDisplayEXT; EGL_DRM_RENDER_NODE_FILE_EXT queries a
# device's DRM render node (e.g. /dev/dri/renderD128).
# Source: /usr/include/EGL/eglext.h — EGL_EXT_platform_device
EGL_PLATFORM_DEVICE_EXT = 0x313F
EGL_DRM_RENDER_NODE_FILE_EXT = 0x3377


class RendererEglHelper:
    """Namespace class holding the stateless EGL acquisition helpers."""

    @staticmethod
    def _target_render_node() -> str:
        """Return the DRM render node path to match, from env or default."""
        return os.environ.get("PSD_TL_EGL_RENDER_NODE", "/dev/dri/renderD128")

    @staticmethod
    def _device_render_node(device: object) -> str | None:
        """Query a device's EGL_DRM_RENDER_NODE_FILE_EXT attribute as a string."""
        try:
            eglGetError()  # clear any stale error before the call
            from OpenGL.EGL.EXT.device_query import eglQueryDeviceStringEXT

            raw = eglQueryDeviceStringEXT(device, EGL_DRM_RENDER_NODE_FILE_EXT)
        except (
            ImportError,
            AttributeError,
            EGLError,
            RuntimeError,
            TypeError,
            ValueError,
        ):
            return None
        if raw is None:
            return None
        return raw.decode() if isinstance(raw, bytes) else str(raw)

    @staticmethod
    def _enumerate_egl_devices() -> list:
        """Return a list of EGLDeviceEXT handles via EXT_device_enumeration, or []."""
        try:
            from OpenGL.EGL.EXT.device_enumeration import eglQueryDevicesEXT
            from OpenGL.raw.EGL._types import EGLDeviceEXT
        except (
            ImportError,
            AttributeError,
        ):
            return []

        num = EGLint(0)
        try:
            if not eglQueryDevicesEXT(0, None, ctypes.byref(num)):
                return []
            count = num.value
            if count <= 0:
                return []
            arr = (EGLDeviceEXT * count)()
            if not eglQueryDevicesEXT(count, arr, ctypes.byref(num)):
                return []
            return [arr[i] for i in range(num.value)]
        except (
            EGLError,
            RuntimeError,
            TypeError,
            ValueError,
        ):
            eglGetError()
            return []

    @staticmethod
    def _get_preferred_device() -> object | None:
        """Return the EGL device whose DRM render node matches, or None.

        The target node defaults to /dev/dri/renderD128 (the headless RX 6800
        XT) and can be overridden via PSD_TL_EGL_RENDER_NODE. Returns None when
        no device matches — callers must NOT fall back to an arbitrary device
        (the display iGPU must never be used for rendering).
        """
        target = _target_render_node()
        for device in _enumerate_egl_devices():
            node = _device_render_node(device)
            if node is not None and node == target:
                return device
        return None

    @staticmethod
    def _open_device_display() -> object | None:
        """Open an EGL display via the device platform extension, or None.

        Requires EGL_PLATFORM=device. Enumerates devices, finds the one whose
        render node matches _target_render_node(), and opens a platform display
        for it. Returns None (not the iGPU!) when the device cannot be found
        or when eglGetPlatformDisplayEXT / eglInitialize fails.
        """
        if os.environ.get("EGL_PLATFORM") != "device":
            return None

        preferred_device = _get_preferred_device()
        if preferred_device is None:
            return None

        # eglGetPlatformDisplayEXT may raise EGLError while .result holds the
        # valid display handle — a known PyOpenGL quirk — so we must catch it.
        display = None
        try:
            from OpenGL.EGL.EXT.platform_base import eglGetPlatformDisplayEXT

            display = eglGetPlatformDisplayEXT(
                EGL_PLATFORM_DEVICE_EXT,
                preferred_device,
                None,
            )
        except EGLError as e:
            display = getattr(e, "result", None)
            eglGetError()  # clear any residual error from the quirk
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
        ):
            return None

        # Validate: must be non-null and distinct from EGL_NO_DISPLAY.
        from OpenGL.raw.EGL._types import EGL_NO_DISPLAY

        if display is None or display == EGL_NO_DISPLAY or not bool(display):
            eglGetError()
            return None

        try:
            ok = eglInitialize(display, None, None)
        except EGLError:
            eglGetError()
            return None
        if not ok:
            eglGetError()
            return None
        return display

    @staticmethod
    def _create_egl_display() -> object | None:
        """Create and initialize an EGL display, preferring the discrete GPU.

        When EGL_PLATFORM is 'device': open a device-platform display on the
        GPU whose render node matches PSD_TL_EGL_RENDER_NODE (default
        /dev/dri/renderD128). Returns None — never the iGPU — on failure.

        Otherwise (unset / 'surfaceless'): the existing surfaceless fallback
        path runs eglGetDisplay(EGL_DEFAULT_DISPLAY) as before, preserving
        CI behaviour.
        """
        device_display = _open_device_display()
        if device_display is not None:
            return device_display

        # Legacy surfaceless path — EGL_PLATFORM must be set before
        # eglGetDisplay(EGL_DEFAULT_DISPLAY) succeeds on headless boxes.
        os.environ["EGL_PLATFORM"] = "surfaceless"
        try:
            display = eglGetDisplay(EGL_DEFAULT_DISPLAY)
        except EGLError:
            return None
        if display is None or not eglInitialize(display, None, None):
            return None
        return display

    @staticmethod
    def _choose_egl_config(display: object) -> object | None:
        """Bind the OpenGL API and choose one RGBA8888/depth-24 EGL config."""
        attrib_list = (EGLint * 15)(
            EGL_SURFACE_TYPE,
            EGL_PBUFFER_BIT,
            EGL_RENDERABLE_TYPE,
            EGL_OPENGL_BIT,
            EGL_RED_SIZE,
            8,
            EGL_GREEN_SIZE,
            8,
            EGL_BLUE_SIZE,
            8,
            EGL_ALPHA_SIZE,
            8,
            EGL_DEPTH_SIZE,
            24,
            EGL_NONE,
        )
        configs = (EGLConfig * 1)()
        num_configs = EGLint()
        eglBindAPI(EGL_OPENGL_API)
        if (
            not eglChooseConfig(display, attrib_list, configs, 1, num_configs)
            or num_configs.value == 0
        ):
            return None
        return configs[0]

    def _create_egl_surface(
        display: object, config: object, width: int, height: int
    ) -> object | None:
        """Create the pbuffer surface for the requested pipeline size."""
        pbuf_attribs = (EGLint * 5)(EGL_WIDTH, width, EGL_HEIGHT, height, EGL_NONE)
        surface = eglCreatePbufferSurface(display, config, pbuf_attribs)
        if surface == EGL_NO_SURFACE:
            return None
        return surface

    def _bind_egl_context(
        display: object, config: object, surface: object
    ) -> object | None:
        """Create the EGL context, make it current, and return it, or None."""
        ctx = eglCreateContext(display, config, EGL_NO_CONTEXT, None)
        if ctx == EGL_NO_CONTEXT:
            return None
        if not eglMakeCurrent(display, surface, surface, ctx):
            return None

        # Register the EGL context with PyOpenGL's contextdata so GL wrappers
        # (e.g. glVertexAttribPointer's pointer keeper) can resolve the current
        # context on headless systems. The PyOpenGL egl platform plugin exposes
        # this through the PYOPENGL_PLATFORM=egl selection at module load time;
        # this call is a belt-and-suspenders fallback for any runtime changes.
        _register_pyopengl_context(ctx)
        return ctx

    def _register_pyopengl_context(ctx: object) -> None:
        """Register the current EGL context in PyOpenGL's contextdata store."""
        try:
            from OpenGL.contextdata import setValue

            context_id = getattr(ctx, "address", None)
            if context_id is None:
                return
            setValue("egl_context_id", context_id)
        except (
            ImportError,
            AttributeError,
            TypeError,
            ValueError,
            _GLError,
        ):
            pass


# Module-level aliases so existing call sites keep working unchanged.
_target_render_node = RendererEglHelper._target_render_node
_device_render_node = RendererEglHelper._device_render_node
_enumerate_egl_devices = RendererEglHelper._enumerate_egl_devices
_get_preferred_device = RendererEglHelper._get_preferred_device
_open_device_display = RendererEglHelper._open_device_display
_create_egl_display = RendererEglHelper._create_egl_display
_choose_egl_config = RendererEglHelper._choose_egl_config
_create_egl_surface = RendererEglHelper._create_egl_surface
_bind_egl_context = RendererEglHelper._bind_egl_context
_register_pyopengl_context = RendererEglHelper._register_pyopengl_context

__all__ = [
    "EGL_DRM_RENDER_NODE_FILE_EXT",
    "EGL_PLATFORM_DEVICE_EXT",
    "RendererEglHelper",
    "_bind_egl_context",
    "_choose_egl_config",
    "_create_egl_display",
    "_create_egl_surface",
    "_device_render_node",
    "_enumerate_egl_devices",
    "_get_preferred_device",
    "_open_device_display",
    "_register_pyopengl_context",
    "_target_render_node",
]
