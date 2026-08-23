"""Technical rendering capabilities for 3D camera projection and video encoding."""

import asyncio
import ctypes
import os

# subprocess drives the local FFmpeg binary via argument lists (no shell)
import subprocess  # nosec B404
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from modules.compositor.src.utility_technical_rendering import (
    load_texture_image,
    look_at,
    normalize_video_size,
    perspective,
    render_scene_software,
    rotation_xyz,
    scale,
    translation,
)
from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    FrameCount,
)
from modules.shared.src.compositor.contract_technical_rendering_protocol import (
    TechnicalRenderingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DEFAULT_FPS,
    FRAGMENT_SHADER,
    VERTEX_SHADER,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    EncodingConfig,
    QualityPreset,
    SceneFrame,
    SceneLayerKind,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesTechnicalRendering(TechnicalRenderingProtocol):
    """Render independent textured planes through a real perspective camera."""

    _egl_display: object | None = None
    _egl_context: object | None = None
    _egl_surface: object | None = None
    _gl_program: object | None = None
    _gl_vao: object | None = None
    _gl_vbo: object | None = None
    _gl_ebo: object | None = None
    _gl_size: tuple[int, int] = (0, 0)
    _gpu_initialized: bool = False
    _gpu_failed: bool = False
    _moderngl: Any = None
    _gpu_texture_cache: dict[str, int] | None = None
    _gpu_texture_sizes: dict[str, tuple[int, int]] | None = None
    _process: asyncio.subprocess.Process | None = None
    _loop: asyncio.AbstractEventLoop | None = None
    _output_path: str = ""
    _size: tuple[int, int] = (0, 0)
    _fps: int = DEFAULT_FPS
    _codec: str = "libx264"
    _frame_count: int = 0
    _encoding_config: EncodingConfig | None = None
    _progress_callback: object | None = None
    _target_frame_count: int | None = None
    _aspect_ratio: str | None = None

    def __init__(self, ffmpeg_path: str = "ffmpeg") -> None:
        try:
            import importlib

            self._moderngl = importlib.import_module("moderngl")
        except ImportError:
            self._moderngl = None
        self._ffmpeg_path = ffmpeg_path
        self._egl_display = None
        self._egl_context = None
        self._egl_surface = None
        self._gl_program = None
        self._gl_vao = None
        self._gl_vbo = None
        self._gl_ebo = None
        self._gl_size = (0, 0)
        self._gpu_initialized = False
        self._gpu_failed = False
        self._gpu_texture_cache = {}
        self._gpu_texture_sizes = {}
        self._process = None
        self._loop = None
        self._output_path = ""
        self._size = (0, 0)
        self._fps = DEFAULT_FPS
        self._codec = "libx264"
        self._frame_count = 0
        self._encoding_config = None
        self._progress_callback = None
        self._target_frame_count = None
        self._aspect_ratio = None

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def render(
        self, scene_frame: SceneFrame, work_dir: Path | None = None
    ) -> Image.Image:
        """Render independent textured planes through GPU EGL/OpenGL with automatic CPU fallback."""
        del work_dir
        if self._moderngl is not None:
            return self._render_moderngl(scene_frame)
        if not self._gpu_failed:
            try:
                return self._render_gpu(scene_frame)
            except (ImportError, RuntimeError, OSError, TypeError, ValueError):
                self._gpu_failed = True
        return render_scene_software(scene_frame)

    def _render_moderngl(self, scene_frame: SceneFrame) -> Image.Image:
        """Render scene frame using standalone ModernGL context."""
        moderngl = self._moderngl
        if moderngl is None:
            return render_scene_software(scene_frame)
        width, height = scene_frame.output_size
        context = None
        color = None
        depth = None
        framebuffer = None
        program = None
        vertex_buffer = None
        index_buffer = None
        vertex_array = None
        textures: list[object] = []
        try:
            context = moderngl.create_standalone_context(require=330)
            color = context.texture((width, height), 4)
            depth = context.depth_renderbuffer((width, height))
            framebuffer = context.framebuffer(
                color_attachments=[color], depth_attachment=depth
            )
            framebuffer.use()
            context.viewport = (0, 0, width, height)
            context.enable(moderngl.BLEND | moderngl.DEPTH_TEST)
            context.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
            framebuffer.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
            program = context.program(
                vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER
            )
            vertices = np.array(
                [
                    -0.5, -0.5, 0.0, 0.0, 0.0,
                     0.5, -0.5, 0.0, 1.0, 0.0,
                     0.5,  0.5, 0.0, 1.0, 1.0,
                    -0.5,  0.5, 0.0, 0.0, 1.0,
                ],
                dtype="f4",
            )
            indices = np.array([0, 1, 2, 0, 2, 3], dtype="i4")
            vertex_buffer = context.buffer(vertices.tobytes())
            index_buffer = context.buffer(indices.tobytes())
            vertex_array = context.vertex_array(
                program,
                [(vertex_buffer, "3f 2f", "in_position", "in_uv")],
                index_buffer,
            )
            view = look_at(scene_frame.camera)
            projection = perspective(scene_frame.camera, scene_frame.output_size)
            program["view"].write(view.T.tobytes())
            program["projection"].write(projection.T.tobytes())
            if scene_frame.clip_bounds is not None:
                program["clip_bounds"].value = scene_frame.clip_bounds

            for layer in scene_frame.layers:
                if not layer.visible:
                    continue
                image = load_texture_image(layer)
                texture = context.texture(image.size, 4, image.tobytes())
                textures.append(texture)
                texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
                texture.use(0)
                width_px, height_px = image.size
                transform = layer.transform
                model = (
                    translation(
                        (
                            transform.position.x,
                            transform.position.y,
                            transform.position.z,
                        )
                    )
                    @ rotation_xyz(
                        (
                            transform.rotation.x,
                            transform.rotation.y,
                            transform.rotation.z,
                        )
                    )
                    @ scale(
                        (
                            width_px * transform.scale.x,
                            height_px * transform.scale.y,
                            transform.scale.z,
                        )
                    )
                )
                program["model"].write(model.T.tobytes())
                program["clip_enabled"].value = int(
                    scene_frame.clip_bounds is not None
                    and layer.kind is SceneLayerKind.DESIGN
                )
                program["source_texture"].value = 0
                vertex_array.render(moderngl.TRIANGLES)

            pixels = framebuffer.read(components=4, alignment=1)
            image = Image.frombytes("RGBA", (width, height), pixels)
            return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        finally:
            for resource in reversed(textures):
                self._release_render_resource(resource)
            for resource in (
                vertex_array,
                index_buffer,
                vertex_buffer,
                program,
                framebuffer,
                depth,
                color,
                context,
            ):
                self._release_render_resource(resource)

    @staticmethod
    def _release_render_resource(resource: object | None) -> None:
        """Safely release ModernGL OpenGL resources."""
        release = getattr(resource, "release", None)
        if callable(release):
            try:
                release()
            except (AttributeError, RuntimeError):
                return

    def _init_egl_gpu_renderer(self, width: int, height: int) -> bool:
        """Initialize offscreen EGL OpenGL context and shader pipeline on GPU."""
        if self._gpu_failed:
            return False
        if self._gpu_initialized and self._gl_size == (width, height):
            return True
        self._cleanup_egl_gpu()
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
                EGLint,
                eglBindAPI,
                eglChooseConfig,
                eglCreateContext,
                eglCreatePbufferSurface,
                eglGetDisplay,
                eglInitialize,
                eglMakeCurrent,
            )
            from OpenGL.GL import (
                GL_ARRAY_BUFFER,
                GL_ELEMENT_ARRAY_BUFFER,
                GL_FALSE,
                GL_FLOAT,
                GL_FRAGMENT_SHADER,
                GL_STATIC_DRAW,
                GL_VERTEX_SHADER,
                glBindBuffer,
                glBindVertexArray,
                glBufferData,
                glEnableVertexAttribArray,
                glGenBuffers,
                glGenVertexArrays,
                glGetAttribLocation,
                glVertexAttribPointer,
                shaders,
            )

            display = eglGetDisplay(EGL_DEFAULT_DISPLAY)
            if not eglInitialize(display, None, None):
                self._gpu_failed = True
                return False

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
            if not eglChooseConfig(display, attrib_list, configs, 1, num_configs) or num_configs.value == 0:
                self._gpu_failed = True
                return False

            ctx = eglCreateContext(display, configs[0], EGL_NO_CONTEXT, None)
            if ctx == EGL_NO_CONTEXT:
                self._gpu_failed = True
                return False

            pbuf_attribs = (EGLint * 5)(EGL_WIDTH, width, EGL_HEIGHT, height, EGL_NONE)
            surface = eglCreatePbufferSurface(display, configs[0], pbuf_attribs)
            if surface == EGL_NO_SURFACE:
                self._gpu_failed = True
                return False

            if not eglMakeCurrent(display, surface, surface, ctx):
                self._gpu_failed = True
                return False

            program = shaders.compileProgram(
                shaders.compileShader(VERTEX_SHADER, GL_VERTEX_SHADER),
                shaders.compileShader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
            )

            vertices = np.array(
                [
                    -0.5, -0.5, 0.0, 0.0, 0.0,
                     0.5, -0.5, 0.0, 1.0, 0.0,
                     0.5,  0.5, 0.0, 1.0, 1.0,
                    -0.5,  0.5, 0.0, 0.0, 1.0,
                ],
                dtype=np.float32,
            )
            indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)

            vao = glGenVertexArrays(1)
            glBindVertexArray(vao)
            vbo = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo)
            glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
            ebo = glGenBuffers(1)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
            glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)

            pos_loc = glGetAttribLocation(program, "in_position")
            uv_loc = glGetAttribLocation(program, "in_uv")
            glEnableVertexAttribArray(pos_loc)
            glVertexAttribPointer(pos_loc, 3, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(0))
            glEnableVertexAttribArray(uv_loc)
            glVertexAttribPointer(uv_loc, 2, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(3 * 4))

            self._egl_display = display
            self._egl_context = ctx
            self._egl_surface = surface
            self._gl_program = program
            self._gl_vao = vao
            self._gl_vbo = vbo
            self._gl_ebo = ebo
            self._gl_size = (width, height)
            self._gpu_initialized = True
            return True
        except (RuntimeError, OSError, TypeError, ValueError, ImportError):
            self._cleanup_egl_gpu()
            self._gpu_failed = True
            return False

    def _render_gpu(self, scene_frame: SceneFrame) -> Image.Image:
        """Render a single scene frame directly on the GPU framebuffer."""
        from OpenGL.EGL import eglMakeCurrent
        from OpenGL.GL import (
            GL_BLEND,
            GL_COLOR_BUFFER_BIT,
            GL_DEPTH_BUFFER_BIT,
            GL_DEPTH_TEST,
            GL_LINEAR,
            GL_ONE_MINUS_SRC_ALPHA,
            GL_RGBA,
            GL_SRC_ALPHA,
            GL_TEXTURE_2D,
            GL_TEXTURE_MAG_FILTER,
            GL_TEXTURE_MIN_FILTER,
            GL_TRIANGLES,
            GL_TRUE,
            GL_UNSIGNED_BYTE,
            GL_UNSIGNED_INT,
            glBindTexture,
            glBindVertexArray,
            glBlendFunc,
            glClear,
            glClearColor,
            glDeleteTextures,
            glDrawElements,
            glEnable,
            glFinish,
            glGenTextures,
            glGetUniformLocation,
            glReadPixels,
            glTexImage2D,
            glTexParameteri,
            glUniform1i,
            glUniform4f,
            glUniformMatrix4fv,
            glUseProgram,
            glViewport,
        )

        width, height = scene_frame.output_size
        if not self._init_egl_gpu_renderer(width, height):
            raise RuntimeError("GPU EGL initialization failed")

        eglMakeCurrent(self._egl_display, self._egl_surface, self._egl_surface, self._egl_context)
        glViewport(0, 0, width, height)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)

        program = self._gl_program
        glUseProgram(program)
        glBindVertexArray(self._gl_vao)

        view = look_at(scene_frame.camera)
        projection = perspective(scene_frame.camera, scene_frame.output_size)

        view_loc = glGetUniformLocation(program, "view")
        proj_loc = glGetUniformLocation(program, "projection")
        model_loc = glGetUniformLocation(program, "model")
        clip_enabled_loc = glGetUniformLocation(program, "clip_enabled")
        clip_bounds_loc = glGetUniformLocation(program, "clip_bounds")
        tex_loc = glGetUniformLocation(program, "source_texture")

        glUniform1i(tex_loc, 0)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, projection)
        glClearColor(0.0, 0.0, 0.0, 0.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        if self._gpu_texture_cache is None:
            self._gpu_texture_cache = {}
        if self._gpu_texture_sizes is None:
            self._gpu_texture_sizes = {}

        textures_to_delete = []
        try:
            for layer in scene_frame.layers:
                if not layer.visible:
                    continue
                is_static = (
                    layer.mask_texture_path is None
                    and layer.opacity >= 0.999
                    and layer.kind in {SceneLayerKind.CANVAS}
                )
                cache_key = layer.layer_id if is_static else None
                if is_static and cache_key and cache_key in self._gpu_texture_cache:
                    tex = self._gpu_texture_cache[cache_key]
                    glBindTexture(GL_TEXTURE_2D, tex)
                    width_px, height_px = self._gpu_texture_sizes[cache_key]
                else:
                    image = load_texture_image(layer)
                    width_px, height_px = image.size
                    tex = glGenTextures(1)
                    glBindTexture(GL_TEXTURE_2D, tex)
                    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
                    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
                    glTexImage2D(
                        GL_TEXTURE_2D,
                        0,
                        GL_RGBA,
                        image.width,
                        image.height,
                        0,
                        GL_RGBA,
                        GL_UNSIGNED_BYTE,
                        image.tobytes(),
                    )
                    if is_static and cache_key:
                        self._gpu_texture_cache[cache_key] = tex
                        self._gpu_texture_sizes[cache_key] = (width_px, height_px)
                    else:
                        textures_to_delete.append(tex)
                t = layer.transform
                model = (
                    translation((t.position.x, t.position.y, t.position.z))
                    @ rotation_xyz((t.rotation.x, t.rotation.y, t.rotation.z))
                    @ scale((width_px * t.scale.x, height_px * t.scale.y, t.scale.z))
                )
                glUniformMatrix4fv(model_loc, 1, GL_TRUE, model)
                glUniform1i(
                    clip_enabled_loc,
                    int(scene_frame.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN),
                )
                if scene_frame.clip_bounds is not None:
                    glUniform4f(clip_bounds_loc, *scene_frame.clip_bounds)

                glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
        finally:
            if textures_to_delete:
                glDeleteTextures(textures_to_delete)

        glFinish()
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def _cleanup_egl_gpu(self) -> None:
        """Clean up EGL OpenGL resources safely."""
        if self._gl_vao is not None:
            try:
                from OpenGL.GL import glDeleteVertexArrays
                glDeleteVertexArrays(1, [self._gl_vao])
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_vao = None

        if self._gl_vbo is not None:
            try:
                from OpenGL.GL import glDeleteBuffers
                glDeleteBuffers(1, [self._gl_vbo])
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_vbo = None

        if self._gl_ebo is not None:
            try:
                from OpenGL.GL import glDeleteBuffers
                glDeleteBuffers(1, [self._gl_ebo])
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_ebo = None

        if self._gl_program is not None:
            try:
                from OpenGL.GL import glDeleteProgram
                glDeleteProgram(self._gl_program)
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_program = None

        if self._egl_display is not None:
            try:
                from OpenGL.EGL import (
                    EGL_NO_CONTEXT,
                    EGL_NO_SURFACE,
                    eglDestroyContext,
                    eglDestroySurface,
                    eglMakeCurrent,
                    eglTerminate,
                )
                eglMakeCurrent(self._egl_display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT)
                if self._egl_surface is not None and self._egl_surface != EGL_NO_SURFACE:
                    eglDestroySurface(self._egl_display, self._egl_surface)
                if self._egl_context is not None and self._egl_context != EGL_NO_CONTEXT:
                    eglDestroyContext(self._egl_display, self._egl_context)
                eglTerminate(self._egl_display)
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._egl_display = None
            self._egl_context = None
            self._egl_surface = None

        self._gpu_initialized = False

    def start_recording(
        self,
        output_path: str,
        size: tuple[int, int] | object,
        fps: int = DEFAULT_FPS,
        codec: str = "libx264",
        quality: QualityPreset | str = QualityPreset.MEDIUM,
        crf: int | None = None,
        preset: str | None = None,
        progress_callback: object | None = None,
        target_frames: int | None = None,
        aspect_ratio: str | None = None,
    ) -> None:
        """Initialize video recording session."""
        if self._process is not None:
            raise RuntimeError("Recording already in progress")

        if isinstance(quality, str):
            quality = QualityPreset(quality.lower())

        encoding_config = EncodingConfig.from_quality(quality, codec)
        if crf is not None:
            encoding_config = replace(
                encoding_config,
                crf=max(0, min(51, crf)),
            )
        if preset is not None:
            encoding_config = replace(encoding_config, preset=preset)
        self._encoding_config = encoding_config

        normalized_size = normalize_video_size(size)

        self._output_path = output_path
        self._size = normalized_size
        self._fps = fps
        self._codec = codec
        self._frame_count = 0
        self._progress_callback = progress_callback
        self._target_frame_count = target_frames
        self._aspect_ratio = aspect_ratio

        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        cmd = self._build_ffmpeg_command(normalized_size, fps)

        self._loop = asyncio.new_event_loop()
        try:
            self._process = self._loop.run_until_complete(
                asyncio.create_subprocess_exec(
                    *cmd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.PIPE,
                )
            )
            self._notify_progress("started")
        except FileNotFoundError as exc:
            self._loop.close()
            self._loop = None
            raise RuntimeError(
                f"FFmpeg not found at '{self._ffmpeg_path}'. "
                "Install FFmpeg or provide the correct path."
            ) from exc

    def _resolve_video_codec(self) -> str:
        """Resolve the active H.264 encoder supported by local FFmpeg."""
        if self._codec == "libx264":
            try:
                # ffmpeg_path comes from trusted local config; argument list form
                proc = subprocess.run(  # nosec B603
                    [self._ffmpeg_path, "-encoders"],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=5,
                )
                if "libx264" in proc.stdout:
                    return "libx264"
                if "libopenh264" in proc.stdout:
                    return "libopenh264"
                if "h264_nvenc" in proc.stdout:
                    return "h264_nvenc"
            except (OSError, subprocess.SubprocessError):
                return self._codec
        return self._codec

    def _build_ffmpeg_command(self, size: tuple[int, int], fps: int) -> list[str]:
        """Build the FFmpeg command based on encoding config."""
        width, height = size
        config = self._encoding_config
        if config is None:
            raise RuntimeError("Encoding configuration is unavailable")

        codec = self._resolve_video_codec()

        cmd = [
            self._ffmpeg_path,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-s",
            f"{width}x{height}",
            "-pix_fmt",
            "rgba",
            "-r",
            str(fps),
            "-i",
            "-",
        ]

        if codec == "libx264":
            cmd.extend(
                [
                    "-c:v",
                    "libx264",
                    "-preset",
                    config.preset,
                    "-crf",
                    str(config.crf),
                    "-pix_fmt",
                    config.pixel_format,
                ]
            )
        elif codec == "libopenh264":
            cmd.extend(
                [
                    "-c:v",
                    "libopenh264",
                    "-pix_fmt",
                    "yuv420p",
                ]
            )
        elif codec in ("libx265", "mpeg4"):
            cmd.extend(
                [
                    "-c:v",
                    codec,
                    "-preset",
                    config.preset,
                    "-crf",
                    str(config.crf),
                    "-pix_fmt",
                    config.pixel_format,
                ]
            )
            if codec == "libx265":
                cmd.extend(["-tag:v", "hvc1"])

        elif codec == "libvpx-vp9":
            cmd.extend(
                [
                    "-c:v",
                    "libvpx-vp9",
                    "-crf",
                    str(config.crf),
                    "-b:v",
                    "0",
                    "-pix_fmt",
                    "yuv420p",
                ]
            )
        else:
            cmd.extend(
                [
                    "-c:v",
                    codec,
                    "-pix_fmt",
                    config.pixel_format,
                ]
            )

        if codec in ("libx264", "libopenh264", "mpeg4", "libx265", "h264_nvenc"):
            cmd.extend(["-movflags", "+faststart"])

        if self._aspect_ratio:
            cmd.extend(["-aspect", self._aspect_ratio])

        cmd.append(self._output_path)
        return cmd

    def add_frame(self, image: object) -> None:
        """Add a single frame to the video stream."""
        if self._process is None or self._process.stdin is None:
            raise RuntimeError("Recording not started. Call start_recording() first.")

        raw_bytes = self._image_to_bytes(image)

        try:
            self._process.stdin.write(raw_bytes)
            if self._loop is None:
                raise RuntimeError("FFmpeg event loop is not available")
            self._loop.run_until_complete(self._process.stdin.drain())
            self._frame_count += 1
            if self._frame_count % 10 == 0:
                self._notify_progress("encoding")
        except OSError as exc:
            stderr = b""
            if self._loop is not None and self._process.stderr is not None:
                try:
                    stderr = self._loop.run_until_complete(self._process.stderr.read())
                except (TimeoutError, OSError):
                    pass
            raise RuntimeError(
                f"FFmpeg pipe error: {exc} | stderr: {stderr.decode('utf-8', errors='replace')}"
            ) from exc

    def add_frames(self, images: list[object]) -> None:
        """Add multiple frames at once."""
        for image in images:
            self.add_frame(image)

    def save(self) -> FilePath:
        """Finalize and save the video file."""
        if self._process is None:
            raise RuntimeError("No recording in progress.")

        try:
            self._notify_progress("finalizing")

            proc = self._process
            if self._loop is None:
                raise RuntimeError("FFmpeg event loop is not available")
            if proc.stdin:
                try:
                    proc.stdin.close()
                except OSError as exc:
                    raise RuntimeError(
                        f"FFmpeg stdin close failed: {exc}"
                    ) from exc

            stderr = b""
            try:
                if proc.stderr is not None:
                    stderr = self._loop.run_until_complete(
                        asyncio.wait_for(proc.stderr.read(), timeout=300)
                    )
                self._loop.run_until_complete(
                    asyncio.wait_for(proc.wait(), timeout=300)
                )
            except TimeoutError as exc:
                proc.kill()
                self._loop.run_until_complete(proc.wait())
                raise RuntimeError("FFmpeg encoding timed out after 300 seconds.") from exc

            if proc.returncode != 0:
                error_msg = stderr.decode("utf-8", errors="replace")
                raise RuntimeError(f"FFmpeg encoding failed: {error_msg}")

            self._notify_progress("completed")
            return FilePath(value=self._output_path)
        finally:
            self._cleanup_egl_gpu()
            self._process = None
            if self._loop is not None:
                self._loop.close()
                self._loop = None

    def cancel(self) -> None:
        """Cancel recording and clean up resources."""
        if self._process is not None:
            try:
                self._process.kill()
                if self._loop is not None:
                    self._loop.run_until_complete(
                        asyncio.wait_for(self._process.wait(), timeout=5)
                    )
            except OSError:
                return
            finally:
                self._cleanup_egl_gpu()
                self._process = None
                if self._loop is not None:
                    self._loop.close()
                    self._loop = None
        else:
            self._cleanup_egl_gpu()

        if self._output_path and os.path.exists(self._output_path):
            try:
                os.remove(self._output_path)
            except OSError:
                # File may already be deleted
                return

        self._frame_count = 0
        self._notify_progress("cancelled")

    def generate_black_video(
        self, path: str, width: int, height: int, duration: int = 1
    ) -> bool:
        """Generate a black video placeholder using FFmpeg."""
        cmd = [
            self._ffmpeg_path,
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s={width}x{height}:d={duration}",
            "-vcodec",
            "mpeg4",
            "-pix_fmt",
            "yuv420p",
            "-b:v",
            "2M",
            "-t",
            str(duration),
            path,
        ]

        async def run_command() -> int:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await process.wait()
            return process.returncode if process.returncode is not None else 1

        try:
            return asyncio.run(run_command()) == 0
        except FileNotFoundError:
            return False

    @property
    def frame_count(self) -> FrameCount:
        """Get current number of frames recorded."""
        return FrameCount(value=self._frame_count)

    @property
    def duration_seconds(self) -> Duration:
        """Get current video duration in seconds."""
        if self._fps <= 0:
            return Duration(seconds=0.0)
        return Duration(seconds=self._frame_count / self._fps)

    def get_progress(self) -> dict[str, object]:
        """Get recording progress info."""
        progress: dict[str, object] = {
            "frame_count": self.frame_count.value,
            "duration": self.duration_seconds.seconds,
            "fps": self._fps,
            "size": self._size,
            "codec": self._codec,
            "output_path": self._output_path,
            "is_recording": self._process is not None,
        }
        if self._target_frame_count and self._target_frame_count > 0:
            progress["target_frames"] = self._target_frame_count
            progress["progress_percent"] = min(
                100.0, (self._frame_count / self._target_frame_count) * 100
            )
        return progress

    def _notify_progress(self, status: str) -> None:
        """Notify progress callback if set. Never propagates callback errors."""
        if callable(self._progress_callback):
            try:
                progress_info = self.get_progress()
                progress_info["status"] = status
                self._progress_callback(progress_info)
            except (
                AttributeError,
                KeyError,
                OSError,
                RuntimeError,
                TypeError,
                ValueError,
            ):
                # Callback may not accept the dict or value
                return

    def _image_to_bytes(self, image: object) -> bytes:
        """Convert a PIL Image or numpy array to raw RGBA bytes."""
        if isinstance(image, Image.Image):
            pil_image = image
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            if pil_image.size != self._size:
                raise ValueError(
                    f"Frame size mismatch: expected {self._size[0]}x{self._size[1]}, "
                    f"got {pil_image.size[0]}x{pil_image.size[1]}"
                )
            return pil_image.tobytes()

        if isinstance(image, np.ndarray):
            arr = image
            if len(arr.shape) == 3:
                h, w, channels = arr.shape
                if channels != 4:
                    raise ValueError(
                        f"Expected 4-channel RGBA array, got {channels} channels"
                    )
            else:
                raise ValueError(f"Expected 3D array (H, W, C), got shape {arr.shape}")
            if (w, h) != self._size:
                raise ValueError(
                    f"Frame size mismatch: expected {self._size[0]}x{self._size[1]}, "
                    f"got {w}x{h}"
                )
            return arr.tobytes()

        raise TypeError(
            f"Unsupported image type: {type(image).__name__}. "
            "Expected PIL Image or numpy array."
        )

    # ── Factory Methods ───────────────────────────────────────────

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        """Return human-readable representation of the technical rendering capability."""
        return "CapabilitiesTechnicalRendering()"


__all__ = ["CapabilitiesTechnicalRendering"]
