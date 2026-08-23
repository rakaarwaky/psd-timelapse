"""Technical rendering capabilities for 3D camera projection and video encoding."""

import asyncio
import os
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from PIL import Image

from modules.compositor.src.utility_gpu_rasterizer import (
    render_scene_moderngl,
)
from modules.compositor.src.utility_technical_rendering import (
    render_scene_software,
)
from modules.compositor.src.utility_video_encoder import (
    build_ffmpeg_command_args,
    image_to_raw_bytes,
    normalize_video_dimensions,
    resolve_ffmpeg_codec,
)
from modules.shared.src.common.taxonomy_common_vo import Duration, FilePath, FrameCount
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


class CapabilitiesTechnicalRendering(TechnicalRenderingProtocol):
    """Render independent textured planes through GPU EGL/OpenGL with automatic CPU fallback."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, ffmpeg_path: str = "ffmpeg") -> None:
        self._ffmpeg_path = ffmpeg_path
        self._egl_display: object | None = None
        self._egl_context: object | None = None
        self._egl_surface: object | None = None
        self._gl_program: object | None = None
        self._gl_vao: object | None = None
        self._gl_vbo: object | None = None
        self._gl_ebo: object | None = None
        self._gl_size: tuple[int, int] = (0, 0)
        self._moderngl: object | None = None
        self._gpu_initialized: bool = False
        self._gpu_failed: bool = False
        self._gpu_texture_cache: dict[str, int] = {}
        self._gpu_texture_sizes: dict[str, tuple[int, int]] = {}
        self._process: Any | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._output_path: str = ""
        self._size: tuple[int, int] = (0, 0)
        self._fps: int = DEFAULT_FPS
        self._codec: str = "libx264"
        self._frame_count: int = 0
        self._encoding_config: EncodingConfig | None = None
        self._progress_callback: Callable[[dict[str, object]], None] | None = None
        self._target_frame_count: int | None = None
        self._aspect_ratio: str | None = None

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def render(
        self, scene_frame: SceneFrame, work_dir: Path | None = None
    ) -> Image.Image:
        """Render independent textured planes through GPU EGL with automatic CPU fallback."""
        # Step 1: Reuse the cached ModernGL context when available.
        del work_dir
        if getattr(self, "_moderngl", None) is not None:
            return render_scene_moderngl(scene_frame, self._moderngl)
        # Step 2: Attempt GPU rendering once, then disable it on failure.
        if not getattr(self, "_gpu_failed", False):
            try:
                return self._render_gpu(scene_frame)
            except (ImportError, RuntimeError, OSError, TypeError, ValueError):
                self._gpu_failed = True
        # Step 3: Fall back to the CPU software rasterizer.
        return render_scene_software(scene_frame)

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
        config: EncodingConfig | None = None,
    ) -> None:
        """Start asynchronous FFmpeg recording child process."""
        # Step 4: Refuse to start while another recording is active.
        if self._process is not None:
            raise RuntimeError("Recording already in progress. Call save() or cancel() first.")

        # Step 5: Resolve the codec and encoding configuration.
        codec = resolve_ffmpeg_codec(self._ffmpeg_path, codec)
        if config is not None:
            self._encoding_config = config
        else:
            actual_crf = crf if crf is not None else 18
            actual_preset = preset if preset is not None else "medium"
            self._encoding_config = EncodingConfig(
                codec=codec,
                crf=actual_crf,
                preset=actual_preset,
                pixel_format="yuv420p",
            )

        # Step 6: Normalize dimensions and prepare the output location.
        width = getattr(size, "width", None) or (size[0] if isinstance(size, tuple) else 1080)
        height = getattr(size, "height", None) or (size[1] if isinstance(size, tuple) else 1920)
        normalized_size = normalize_video_dimensions((int(width), int(height)))
        abs_output_path = os.path.abspath(output_path)
        output_dir = os.path.dirname(abs_output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        if os.path.exists(abs_output_path):
            try:
                os.remove(abs_output_path)
            except OSError:
                pass

        # Step 7: Reset the recording session state.
        self._output_path = abs_output_path
        self._size = normalized_size
        self._fps = fps
        self._codec = codec
        self._frame_count = 0
        self._progress_callback = (
            progress_callback if callable(progress_callback) else None
        )
        self._target_frame_count = target_frames
        self._aspect_ratio = aspect_ratio

        # Step 8: Build the FFmpeg command arguments.
        cmd = build_ffmpeg_command_args(
            ffmpeg_path=self._ffmpeg_path,
            output_path=abs_output_path,
            size=normalized_size,
            fps=fps,
            codec=codec,
            config=self._encoding_config,
            aspect_ratio=aspect_ratio,
        )

        # Step 9: Spawn the async FFmpeg process and notify listeners.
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
            raise RuntimeError(f"FFmpeg binary not found at '{self._ffmpeg_path}'") from exc

    def add_frame(self, image: object) -> None:
        """Add a single frame to the video stream."""
        # Step 10: Require an active recording stream.
        if self._process is None or self._process.stdin is None:
            raise RuntimeError("Recording not started. Call start_recording() first.")

        # Step 11: Encode the Pillow frame into raw RGBA bytes.
        raw_bytes = image_to_raw_bytes(image)

        # Step 12: Write the bytes to FFmpeg stdin, surfacing stderr on failure.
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

    def add_frames(self, images: Sequence[object]) -> None:
        """Add multiple frames sequentially."""
        # Step 13: Write every frame in order through add_frame().
        for image in images:
            self.add_frame(image)

    def save(self) -> FilePath:
        """Finalize and save the video file."""
        # Step 14: Require an active recording.
        if self._process is None:
            raise RuntimeError("No recording in progress.")

        try:
            # Step 15: Announce finalization and close the stdin pipe.
            self._notify_progress("finalizing")
            proc = self._process
            if self._loop is None:
                raise RuntimeError("FFmpeg event loop is not available")
            if proc.stdin:
                try:
                    proc.stdin.close()
                except OSError as exc:
                    raise RuntimeError(f"FFmpeg stdin close failed: {exc}") from exc

            # Step 16: Drain stderr and wait for FFmpeg to finish.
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

            # Step 17: Fail loudly when FFmpeg exits with an error.
            if proc.returncode != 0:
                error_msg = stderr.decode("utf-8", errors="replace")
                raise RuntimeError(f"FFmpeg encoding failed: {error_msg}")

            # Step 18: Notify completion and return the saved file path.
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
        # Step 19: Kill any running process and release GPU resources.
        if self._process is not None:
            try:
                self._process.kill()
                if self._loop is not None:
                    self._loop.run_until_complete(
                        asyncio.wait_for(self._process.wait(), timeout=5)
                    )
            except OSError:
                pass
            finally:
                self._cleanup_egl_gpu()
                self._process = None
                if self._loop is not None:
                    self._loop.close()
                    self._loop = None
        else:
            self._cleanup_egl_gpu()

        # Step 20: Remove the partial output file when present.
        if self._output_path and os.path.exists(self._output_path):
            try:
                os.remove(self._output_path)
            except OSError:
                pass

        # Step 21: Reset counters and notify cancellation.
        self._frame_count = 0
        self._notify_progress("cancelled")

    def generate_black_video(
        self, path: str, width: int, height: int, duration: int = 1
    ) -> bool:
        """Generate a black video placeholder using FFmpeg."""
        # Step 22: Build the FFmpeg lavfi black-source command.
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

        # Step 23: Run FFmpeg and report whether encoding succeeded.
        try:
            res = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            return res.returncode == 0
        except FileNotFoundError:
            return False

    @property
    def frame_count(self) -> FrameCount:
        """Get current number of frames recorded."""
        # Step 24: Wrap the raw counter in the domain VO.
        return FrameCount(value=self._frame_count)

    @property
    def duration_seconds(self) -> Duration:
        """Get current video duration in seconds."""
        # Step 25: Report zero duration when FPS is not set.
        if self._fps <= 0:
            return Duration(seconds=0.0)
        # Step 26: Convert the recorded frame count into seconds.
        return Duration(seconds=self._frame_count / self._fps)

    def get_progress(self) -> dict[str, object]:
        """Get recording progress info."""
        # Step 27: Collect the base recording metrics.
        progress: dict[str, object] = {
            "frame_count": self.frame_count.value,
            "duration": self.duration_seconds.seconds,
            "fps": self._fps,
            "size": self._size,
            "codec": self._codec,
            "output_path": self._output_path,
            "is_recording": self._process is not None,
        }
        # Step 28: Attach target progress when a target is configured.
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
            except (TypeError, ValueError, RuntimeError, OSError):
                return

    # ─── Block 3: Internal GPU / EGL Helpers ─────────────────
    def _init_egl_gpu_renderer(self, width: int, height: int) -> bool:
        """Initialize offscreen EGL OpenGL context and shader pipeline on GPU."""
        if getattr(self, "_gpu_failed", False):
            return False
        if getattr(self, "_gpu_initialized", False) and getattr(self, "_gl_size", (0, 0)) == (width, height):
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
            if (
                not eglChooseConfig(display, attrib_list, configs, 1, num_configs)
                or num_configs.value == 0
            ):
                self._gpu_failed = True
                return False

            ctx = eglCreateContext(display, configs[0], EGL_NO_CONTEXT, None)
            if ctx == EGL_NO_CONTEXT:
                self._gpu_failed = True
                return False

            pbuf_attribs = (EGLint * 5)(
                EGL_WIDTH, width, EGL_HEIGHT, height, EGL_NONE
            )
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

            import numpy as np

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
            glBufferData(
                GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW
            )
            ebo = glGenBuffers(1)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
            glBufferData(
                GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW
            )

            import ctypes

            pos_loc = glGetAttribLocation(program, "in_position")
            uv_loc = glGetAttribLocation(program, "in_uv")
            glEnableVertexAttribArray(pos_loc)
            glVertexAttribPointer(
                pos_loc, 3, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(0)
            )
            glEnableVertexAttribArray(uv_loc)
            glVertexAttribPointer(
                uv_loc, 2, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(3 * 4)
            )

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

        from modules.compositor.src.utility_gpu_rasterizer import (
            load_layer_texture,
            look_at,
            perspective,
            rotation_xyz,
            scale,
            translation,
        )

        width, height = scene_frame.output_size
        if not self._init_egl_gpu_renderer(width, height):
            raise RuntimeError("GPU EGL initialization failed")

        eglMakeCurrent(
            self._egl_display,
            self._egl_surface,
            self._egl_surface,
            self._egl_context,
        )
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
        glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))

        if not hasattr(self, "_gpu_texture_cache") or self._gpu_texture_cache is None:
            self._gpu_texture_cache = {}
        if not hasattr(self, "_gpu_texture_sizes") or self._gpu_texture_sizes is None:
            self._gpu_texture_sizes = {}

        textures_to_delete: list[int] = []
        try:
            for layer in scene_frame.layers:
                if not layer.visible:
                    continue

                cache_key = None
                if layer.image_data is not None:
                    cache_key = f"{layer.layer_id}_{id(layer.image_data)}"
                elif layer.texture_path:
                    cache_key = f"{layer.layer_id}_{layer.texture_path}"

                if cache_key and cache_key in self._gpu_texture_cache:
                    tex = self._gpu_texture_cache[cache_key]
                    glBindTexture(GL_TEXTURE_2D, tex)
                    width_px, height_px = self._gpu_texture_sizes[cache_key]
                else:
                    image = load_layer_texture(layer)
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
                    if cache_key:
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
                    int(
                        scene_frame.clip_bounds is not None
                        and layer.kind is SceneLayerKind.DESIGN
                    ),
                )
                if scene_frame.clip_bounds is not None:
                    glUniform4f(clip_bounds_loc, *scene_frame.clip_bounds)

                glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
        finally:
            if textures_to_delete:
                glDeleteTextures(textures_to_delete)

        glFinish()
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def _cleanup_egl_gpu(self) -> None:
        """Clean up EGL OpenGL resources safely."""
        if getattr(self, "_gpu_texture_cache", None):
            try:
                from OpenGL.GL import glDeleteTextures

                glDeleteTextures(list(self._gpu_texture_cache.values()))
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gpu_texture_cache.clear()
            if getattr(self, "_gpu_texture_sizes", None) is not None:
                self._gpu_texture_sizes.clear()

        if getattr(self, "_gl_vao", None) is not None:
            try:
                from OpenGL.GL import glDeleteVertexArrays

                glDeleteVertexArrays(1, [self._gl_vao])
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_vao = None

        if getattr(self, "_gl_vbo", None) is not None:
            try:
                from OpenGL.GL import glDeleteBuffers

                glDeleteBuffers(1, [self._gl_vbo])
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_vbo = None

        if getattr(self, "_gl_ebo", None) is not None:
            try:
                from OpenGL.GL import glDeleteBuffers

                glDeleteBuffers(1, [self._gl_ebo])
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_ebo = None

        if getattr(self, "_gl_program", None) is not None:
            try:
                from OpenGL.GL import glDeleteProgram

                glDeleteProgram(self._gl_program)
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._gl_program = None

        if getattr(self, "_egl_context", None) is not None and getattr(self, "_egl_display", None) is not None:
            try:
                from OpenGL.EGL import (
                    EGL_NO_CONTEXT,
                    EGL_NO_SURFACE,
                    eglDestroyContext,
                    eglDestroySurface,
                    eglMakeCurrent,
                )

                eglMakeCurrent(
                    self._egl_display,
                    EGL_NO_SURFACE,
                    EGL_NO_SURFACE,
                    EGL_NO_CONTEXT,
                )
                if getattr(self, "_egl_surface", None) is not None:
                    eglDestroySurface(self._egl_display, self._egl_surface)
                eglDestroyContext(self._egl_display, self._egl_context)
            except (RuntimeError, OSError, TypeError, ValueError, ImportError):
                pass
            self._egl_context = None
            self._egl_surface = None

        self._gpu_initialized = False
