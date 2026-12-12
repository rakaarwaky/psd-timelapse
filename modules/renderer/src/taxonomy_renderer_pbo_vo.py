"""Triple-buffered PBO readback ring for GPU frame readback.

Extracted from ``utility_gpu_rasterizer`` to keep that file under the
AES301 size budget.  The ring is sized to one frame: ``read_frame`` maps
the next slot while the GPU writes into the current one (asynchronous DMA,
no ``glFinish``).  When the PBO path returns all-zero (the known EGL
driver bug that motivated the original removal) the ring self-disables and
the caller falls back to a direct ``glReadPixels``.

The home is taxonomy for the same AES201 reason as the other GPU helpers:
a utility may not import a sibling utility, so the rasterizer's PBO readback
lives here and the rasterizer (a utility) imports it.  The ring is stateful
(``_PBO_RING`` is process-global); the ``RendererPboHelper`` class carries
the functions that operate on it, mirroring the other GPU helper namespaces.
"""

from __future__ import annotations

import numpy as np

# On headless CI runners (no GPU, no display) PyOpenGL's platform probe
# raises AttributeError at import time.  Stub out every symbol so the
# module degrades to a no-op ring; the caller takes its ``glReadPixels``
# fallback path.
try:
    from OpenGL.error import Error as _GLError
    from OpenGL.GL import (
        GL_DYNAMIC_COPY,
        GL_MAP_READ_BIT,
        GL_PIXEL_PACK_BUFFER,
        GL_RGBA,
        GL_UNSIGNED_BYTE,
        glBindBuffer,
        glBufferData,
        glDeleteBuffers,
        glGenBuffers,
        glMapBufferRange,
        glReadPixels,
        glUnmapBuffer,
    )
    _gl_import_ok = True
except (ImportError, AttributeError):
    _gl_import_ok = False
    _GLError = type("_GLError", (Exception,), {})
    GL_DYNAMIC_COPY = None
    GL_MAP_READ_BIT = None
    GL_PIXEL_PACK_BUFFER = None
    GL_RGBA = None
    GL_UNSIGNED_BYTE = None
    glBindBuffer = None
    glBufferData = None
    glDeleteBuffers = None
    glGenBuffers = None
    glMapBufferRange = None
    glReadPixels = None
    glUnmapBuffer = None

# ─── PBO readback ring state ───────────────────────────────────
# Triple-buffered pixel-pack PBO ring.  Each buffer is sized to one full
# frame (width * height * 4 bytes).  ``read_frame`` maps the next ring slot,
# issues ``glReadPixels`` into it (asynchronous DMA, no ``glFinish``), and
# maps the slot two steps back to copy the previous frame's data out while
# the GPU is still writing the current one.  When the PBO path returns
# all-zero (the known EGL driver bug that motivated the original removal),
# the ring self-disables and the caller falls back to a direct
# ``glReadPixels`` into a Python bytes buffer.
_PBO_RING: list[dict[str, object]] = []
_PBO_INDEX = 0
_PBO_DISABLED = False


class RendererPboHelper:
    """Stateful PBO readback ring and its readback helpers."""

    @staticmethod
    def ring_available() -> bool:
        """Return True when the PBO ring is enabled and initialised."""
        if _PBO_DISABLED:
            return False
        if glMapBufferRange is None or glBindBuffer is None:
            return False
        return bool(_PBO_RING)

    @staticmethod
    def initialize(width: int, height: int) -> None:
        """Allocate the triple-buffer PBO ring for one (width, height) pipeline."""
        global _PBO_RING, _PBO_INDEX
        release()
        # Headless CI: when the GL symbols degrade to None stubs the ring
        # cannot allocate; leave it empty so ring_available() returns False
        # and the caller falls back to the direct glReadPixels path.
        if glGenBuffers is None or glBindBuffer is None or glBufferData is None:
            _PBO_RING = []
            _PBO_INDEX = 0
            return
        byte_count = width * height * 4
        buffers: list[dict[str, object]] = []
        for _ in range(3):
            buf = glGenBuffers(1)
            glBindBuffer(GL_PIXEL_PACK_BUFFER, buf)
            glBufferData(GL_PIXEL_PACK_BUFFER, byte_count, None, GL_DYNAMIC_COPY)
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
            buffers.append({"id": int(buf), "bytes": byte_count})
        _PBO_RING = buffers
        _PBO_INDEX = 0

    @staticmethod
    def release() -> None:
        """Destroy every PBO in the ring and reset the state flags."""
        global _PBO_RING, _PBO_DISABLED
        for entry in _PBO_RING:
            try:
                glDeleteBuffers(1, [entry["id"]])
            except (
                RuntimeError,
                OSError,
                TypeError,
                ValueError,
                _GLError,
            ):
                pass
        _PBO_RING = []
        _PBO_DISABLED = False

    @staticmethod
    def read_frame(width: int, height: int) -> np.ndarray | None:
        """Read the current default framebuffer through the PBO ring.

        Returns a top-to-bottom RGBA uint8 numpy array on success, or
        ``None`` when the PBO path is unavailable, disabled, or returned
        all-zero (the caller then falls back to the direct
        ``glReadPixels`` path).

        The caller issues ``glFinish()`` before readback, so the DMA write
        into the current slot is fully resident by the time this runs:
        this function maps the slot it just wrote and copies the *current*
        frame out.  (An earlier revision mapped the previous slot — a
        one-frame lag that returned stale pixels — and let
        ``glMapBufferRange`` raise ``GLError`` uncaught; on the surfaceless
        EGL driver the map fails with ``err 1282``, which killed the whole
        render instead of falling back.)

        GL state is restored to a clean state (PBO unbound) before any
        ``None`` return so the caller's fallback ``glReadPixels`` is safe.
        """
        global _PBO_INDEX, _PBO_DISABLED
        if not ring_available():
            return None
        write_slot = _PBO_RING[_PBO_INDEX % 3]
        # Issue the DMA write into the current slot, then map that same slot
        # to copy this frame out (the caller already issued glFinish()).
        try:
            glBindBuffer(GL_PIXEL_PACK_BUFFER, write_slot["id"])
            glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        except _GLError:
            # The PBO is not compatible with the current FBO (size mismatch
            # after a re-init, or a driver quirk).  Drop to the fallback path.
            _PBO_DISABLED = True
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
            return None
        _PBO_INDEX += 1
        try:
            ptr = glMapBufferRange(
                GL_PIXEL_PACK_BUFFER, 0, write_slot["bytes"], GL_MAP_READ_BIT
            )
        except _GLError:
            # Driver rejected the map (err 1282 on surfaceless EGL when the
            # buffer is still flagged in-use): disable the ring and restore
            # clean GL state so the caller's fallback readback is safe.
            _PBO_DISABLED = True
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
            return None
        if not ptr:
            # Driver returned null (all-zero PBO bug): disable and restore
            # clean GL state so the caller's glReadPixels fallback is safe.
            _PBO_DISABLED = True
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
            return None
        try:
            arr = np.ctypeslib.as_array(ptr, shape=(height, width, 4))
            # The PBO maps bottom-up; flip to top-to-bottom.
            flipped = arr[::-1].copy()
        finally:
            glUnmapBuffer(GL_PIXEL_PACK_BUFFER)
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
        # Detect the all-zero driver bug: a legitimate render always has at
        # least one non-zero pixel (the background plane covers the full
        # canvas).  When the PBO returns all-zero, disable the ring so the
        # caller's glReadPixels fallback produces correct output.
        if not flipped.any():
            _PBO_DISABLED = True
            return None
        return flipped.astype(np.uint8)


# Module-level aliases so existing call sites keep working unchanged.
ring_available = RendererPboHelper.ring_available
initialize = RendererPboHelper.initialize
release = RendererPboHelper.release
read_frame = RendererPboHelper.read_frame

__all__ = [
    "RendererPboHelper",
    "initialize",
    "read_frame",
    "release",
    "ring_available",
]
