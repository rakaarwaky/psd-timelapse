from __future__ import annotations

import asyncio

import pytest

from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.renderer.src.capabilities_video_encoder import CapabilitiesVideoEncoder
from modules.renderer.src.utility_gpu_rasterizer import render_scene_moderngl
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    Vector3,
)


class _FakeResource:
    def __init__(self, name: str, released: list[str]) -> None:
        self.name = name
        self._released = released

    def use(self, *_args: object, **_kwargs: object) -> None:
        return

    def clear(self, *_args: object, **_kwargs: object) -> None:
        return

    def release(self) -> None:
        self._released.append(self.name)


class _FailingContext:
    BLEND = 1
    DEPTH_TEST = 2
    SRC_ALPHA = 3
    ONE_MINUS_SRC_ALPHA = 4
    LINEAR = 5
    TRIANGLES = 6

    def __init__(self) -> None:
        self.released: list[str] = []
        self.viewport = (0, 0, 0, 0)
        self.blend_func = (0, 0)

    def texture(self, *_args: object, **_kwargs: object) -> _FakeResource:
        return _FakeResource("color", self.released)

    def depth_renderbuffer(self, *_args: object, **_kwargs: object) -> _FakeResource:
        return _FakeResource("depth", self.released)

    def framebuffer(self, *_args: object, **_kwargs: object) -> _FakeResource:
        return _FakeResource("framebuffer", self.released)

    def enable(self, *_args: object, **_kwargs: object) -> None:
        return

    def program(self, **_kwargs: object) -> object:
        raise RuntimeError("shader compilation failed")

    def release(self) -> None:
        self.released.append("context")


class _FakeModernGL:
    BLEND = _FailingContext.BLEND
    DEPTH_TEST = _FailingContext.DEPTH_TEST
    SRC_ALPHA = _FailingContext.SRC_ALPHA
    ONE_MINUS_SRC_ALPHA = _FailingContext.ONE_MINUS_SRC_ALPHA
    LINEAR = _FailingContext.LINEAR
    TRIANGLES = _FailingContext.TRIANGLES

    def __init__(self) -> None:
        self.context = _FailingContext()

    def create_standalone_context(self, **_kwargs: object) -> _FailingContext:
        return self.context


class _FakeProcess:
    def __init__(self) -> None:
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        self.killed = True

    async def wait(self) -> int:
        self.waited = True
        return 0


def _scene() -> SceneFrame:
    return SceneFrame(
        layers=(),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 10.0),
            target=Vector3(),
        ),
        output_size=(16, 16),
        frame_index=0,
    )


def test_rasterize_releases_modern_gl_resources_when_shader_setup_fails() -> None:
    fake_gl = _FakeModernGL()

    capability = CapabilitiesFrameRasterizer(
        render_fn=lambda frame: render_scene_moderngl(frame, fake_gl)
    )

    with pytest.raises(RuntimeError, match="shader compilation failed"):
        capability.rasterize(_scene())

    assert fake_gl.context.released == ["framebuffer", "depth", "color", "context"]


def test_rasterize_release_invokes_injected_release_fn() -> None:
    released: list[bool] = []
    capability = CapabilitiesFrameRasterizer(release_fn=lambda: released.append(True))

    capability.release()

    assert released == [True]


def test_cancel_kills_and_waits_for_ffmpeg_process() -> None:
    capability = CapabilitiesVideoEncoder()
    process = _FakeProcess()
    loop = asyncio.new_event_loop()
    capability._process = process
    capability._loop = loop
    capability._output_path = ""
    capability._frame_count = 4
    capability._fps = 30
    capability._size = (16, 16)
    capability._codec = "libx264"
    capability._target_frame_count = None
    capability._progress_callback = None

    capability.cancel()

    assert process.killed is True
    assert process.waited is True
    assert loop.is_closed() is True
    assert capability._process is None
    assert capability._frame_count == 0
