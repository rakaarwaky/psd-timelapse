import asyncio
import os
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from PIL import Image

from modules.shared.src.common.contract_adapter_protocol import VideoPort
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameBufferVO,
    FrameRate,
    QualityPreset,
    Resolution,
    ToggleVO,
    VideoWriterVO,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_FPS
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
)

_VERTEX_SHADER = """
#version 330
in vec3 in_position;
in vec2 in_uv;
uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
out vec2 uv;
out vec2 world_xy;
void main() {
    uv = vec2(in_uv.x, 1.0 - in_uv.y);
    world_xy = (model * vec4(in_position, 1.0)).xy;
    gl_Position = projection * view * model * vec4(in_position, 1.0);
}
"""

_FRAGMENT_SHADER = """
#version 330
uniform sampler2D source_texture;
uniform int clip_enabled;
uniform vec4 clip_bounds;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    if (clip_enabled == 1 && (world_xy.x < clip_bounds.x || world_xy.x > clip_bounds.z || world_xy.y < clip_bounds.y || world_xy.y > clip_bounds.w)) {
        discard;
    }
    frag_color = texture(source_texture, uv);
}
"""


def _normalize(vector: np.ndarray) -> np.ndarray:
    length = np.linalg.norm(vector)
    if length == 0.0:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def _look_at(camera: CameraState) -> np.ndarray:
    position = np.array([camera.position.x, camera.position.y, camera.position.z], dtype=np.float32)
    target = np.array([camera.target.x, camera.target.y, camera.target.z], dtype=np.float32)
    up = np.array([camera.up.x, camera.up.y, camera.up.z], dtype=np.float32)
    forward = _normalize(target - position)
    right = _normalize(np.cross(forward, up))
    corrected_up = np.cross(right, forward)
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, :3] = right
    matrix[1, :3] = corrected_up
    matrix[2, :3] = -forward
    matrix[:3, 3] = -matrix[:3, :3] @ position
    return matrix


def _perspective(camera: CameraState, output_size: tuple[int, int]) -> np.ndarray:
    width, height = output_size
    aspect = width / height
    field_of_view = 2.0 * np.arctan(36.0 / (2.0 * camera.focal_length))
    focal = 1.0 / np.tan(field_of_view / 2.0)
    near = camera.near_clip
    far = camera.far_clip
    matrix = np.zeros((4, 4), dtype=np.float32)
    matrix[0, 0] = focal / aspect
    matrix[1, 1] = focal
    matrix[2, 2] = (far + near) / (near - far)
    matrix[2, 3] = (2.0 * far * near) / (near - far)
    matrix[3, 2] = -1.0
    return matrix


def _translation(position: tuple[float, float, float]) -> np.ndarray:
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, 3] = np.array(position, dtype=np.float32)
    return matrix


def _scale(scale: tuple[float, float, float]) -> np.ndarray:
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, 0], matrix[1, 1], matrix[2, 2] = scale
    return matrix


def _rotation_xyz(rotation: tuple[float, float, float]) -> np.ndarray:
    rx, ry, rz = np.deg2rad(rotation)
    x_matrix = np.array(
        [[1, 0, 0, 0], [0, np.cos(rx), -np.sin(rx), 0], [0, np.sin(rx), np.cos(rx), 0], [0, 0, 0, 1]],
        dtype=np.float32,
    )
    y_matrix = np.array(
        [[np.cos(ry), 0, np.sin(ry), 0], [0, 1, 0, 0], [-np.sin(ry), 0, np.cos(ry), 0], [0, 0, 0, 1]],
        dtype=np.float32,
    )
    z_matrix = np.array(
        [[np.cos(rz), -np.sin(rz), 0, 0], [np.sin(rz), np.cos(rz), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        dtype=np.float32,
    )
    return z_matrix @ y_matrix @ x_matrix


def _load_texture_image(layer: SceneLayer) -> Image.Image:
    image = Image.open(Path(layer.texture_path)).convert("RGBA")
    if layer.mask_texture_path is not None:
        mask = Image.open(Path(layer.mask_texture_path)).convert("L")
        if mask.size != image.size:
            mask = mask.resize(image.size, Image.Resampling.LANCZOS)
        alpha = image.getchannel("A")
        image.putalpha(Image.fromarray(np.minimum(np.asarray(alpha), np.asarray(mask)).astype(np.uint8)))
    if layer.opacity < 1.0:
        alpha = image.getchannel("A")
        image.putalpha(alpha.point(lambda value: round(value * layer.opacity)))
    return image


class ModernGLSceneRenderer:
    """Render independent textured planes through a real perspective camera."""

    def __init__(self) -> None:
        import moderngl

        self._moderngl = moderngl

    def render(self, scene: SceneFrame) -> Image.Image:
        moderngl = self._moderngl
        width, height = scene.output_size
        context = moderngl.create_standalone_context(require=330)
        color = context.texture((width, height), 4)
        depth = context.depth_renderbuffer((width, height))
        framebuffer = context.framebuffer(color_attachments=[color], depth_attachment=depth)
        framebuffer.use()
        context.viewport = (0, 0, width, height)
        context.enable(moderngl.BLEND | moderngl.DEPTH_TEST)
        context.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        framebuffer.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        program = context.program(vertex_shader=_VERTEX_SHADER, fragment_shader=_FRAGMENT_SHADER)
        vertices = np.array(
            [
                -0.5, -0.5, 0.0, 0.0, 0.0,
                 0.5, -0.5, 0.0, 1.0, 0.0,
                 0.5,  0.5, 0.0, 1.0, 1.0,
                -0.5,  0.5, 0.0, 0.0, 1.0,
            ], dtype="f4"
        )
        indices = np.array([0, 1, 2, 0, 2, 3], dtype="i4")
        vertex_buffer = context.buffer(vertices.tobytes())
        index_buffer = context.buffer(indices.tobytes())
        vertex_array = context.vertex_array(program, [(vertex_buffer, "3f 2f", "in_position", "in_uv")], index_buffer)
        view = _look_at(scene.camera)
        projection = _perspective(scene.camera, scene.output_size)
        program["view"].write(view.T.tobytes())
        program["projection"].write(projection.T.tobytes())
        if scene.clip_bounds is not None:
            program["clip_bounds"].value = scene.clip_bounds

        for layer in scene.layers:
            if not layer.visible:
                continue
            image = _load_texture_image(layer)
            texture = context.texture(image.size, 4, image.tobytes())
            texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
            texture.use(0)
            width_px, height_px = image.size
            transform = layer.transform
            model = (
                _translation((transform.position.x, transform.position.y, transform.position.z))
                @ _rotation_xyz((transform.rotation.x, transform.rotation.y, transform.rotation.z))
                @ _scale((width_px * transform.scale.x, height_px * transform.scale.y, transform.scale.z))
            )
            program["model"].write(model.T.tobytes())
            program["clip_enabled"].value = int(scene.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN)
            program["source_texture"].value = 0
            vertex_array.render(moderngl.TRIANGLES)
            texture.release()

        pixels = framebuffer.read(components=4, alignment=1)
        image = Image.frombytes("RGBA", (width, height), pixels)
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        vertex_array.release()
        index_buffer.release()
        vertex_buffer.release()
        program.release()
        framebuffer.release()
        depth.release()
        color.release()
        context.release()
        return image


@dataclass(frozen=True)
class EncodingConfig:
    """Configuration for video encoding."""
    codec: str = "libx264"
    crf: int = 18
    preset: str = "medium"
    pixel_format: str = "yuv420p"

    @classmethod
    def from_quality(cls, quality: QualityPreset, codec: str = "libx264") -> EncodingConfig:
        """Create config from quality preset."""
        preset_map = {
            QualityPreset.LOW: ("low", 28),
            QualityPreset.MEDIUM: ("medium", 23),
            QualityPreset.HIGH: ("high", 18),
            QualityPreset.ULTRA: ("ultra", 0),
        }
        preset_name, crf = preset_map.get(quality, ("high", 18))
        return cls(codec=codec, crf=crf, preset=preset_name)


class FFmpegVideoAdapter(VideoPort):
    """
    Adapter implementing VideoPort via FFmpeg subprocess.

    Pipes raw RGBA frames to FFmpeg stdin for encoding.
    Supports H.264 (mpeg4), H.265/HEVC (libx265), and other codecs.

    Usage:
        adapter = FFmpegVideoAdapter()
        adapter.start_recording("output.mp4", (1920, 1080), fps=30)
        for frame in frames:
            adapter.add_frame(frame)
        path = adapter.save()
    """

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self._ffmpeg_path = ffmpeg_path
        self._process: asyncio.subprocess.Process | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._output_path: str = ""
        self._size: tuple[int, int] = (0, 0)
        self._fps: int = DEFAULT_FPS
        self._codec: str = "libx264"
        self._frame_count: int = 0
        self._encoding_config: EncodingConfig | None = None
        self._progress_callback: object | None = None
        self._target_frame_count: int | None = None
        self._aspect_ratio: str | None = None

    def create_writer(
        self, path: FilePath, fps: FrameRate, size: Resolution
    ) -> VideoWriterVO:
        """Create a VideoPort writer backed by this FFmpeg recording session."""
        self.start_recording(
            path.value,
            (size.width, size.height),
            fps=int(fps.fps),
            codec="libx264",
            quality=QualityPreset.MEDIUM,
            crf=18,
        )
        return VideoWriterVO(handle=self)

    def write_frame(self, writer: VideoWriterVO, frame: FrameBufferVO) -> ToggleVO:
        """Write one frame through the canonical VideoPort contract."""
        if writer.handle is not self:
            raise ValueError("Video writer handle does not belong to this adapter")
        self.add_frame(frame.data)
        return ToggleVO(value=True)

    def close_writer(self, writer: VideoWriterVO) -> ToggleVO:
        """Close the canonical VideoPort writer and finalize the MP4."""
        if writer.handle is not self:
            raise ValueError("Video writer handle does not belong to this adapter")
        self.save()
        return ToggleVO(value=True)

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

        normalized_size = self._normalize_size(size)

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

    def _normalize_size(self, size: tuple[int, int] | object) -> tuple[int, int]:
        """Normalize size input to (width, height) tuple."""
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

        raise TypeError(f"Unsupported size type for video recording: {type(size)!r}")

    def _build_ffmpeg_command(self, size: tuple[int, int], fps: int) -> list[str]:
        """Build the FFmpeg command based on encoding config."""
        width, height = size
        config = self._encoding_config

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

        if self._codec in ("libx264", "libx265", "mpeg4"):
            cmd.extend([
                "-c:v",
                self._codec,
                "-preset",
                config.preset,
                "-crf",
                str(config.crf),
                "-pix_fmt",
                config.pixel_format,
            ])
            if self._codec == "libx265":
                cmd.extend(["-tag:v", "hvc1"])

        elif self._codec == "libvpx-vp9":
            cmd.extend([
                "-c:v",
                "libvpx-vp9",
                "-crf",
                str(config.crf),
                "-b:v",
                "0",
                "-pix_fmt",
                "yuv420p",
            ])
        else:
            cmd.extend([
                "-c:v",
                self._codec,
                "-pix_fmt",
                config.pixel_format,
            ])

        if self._codec in ("libx264", "mpeg4", "libx265"):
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
        except BrokenPipeError as exc:
            stderr = b""
            if self._loop is not None and self._process.stderr is not None:
                stderr = self._loop.run_until_complete(self._process.stderr.read())
            raise RuntimeError(
                f"FFmpeg pipe broken: {stderr.decode('utf-8', errors='replace')}"
            ) from exc

    def add_frames(self, images: list[object]) -> None:
        """Add multiple frames at once."""
        for image in images:
            self.add_frame(image)

    def save(self) -> str:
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
                except OSError:
                    return self._output_path

            stderr = b""
            try:
                if proc.stderr is not None:
                    stderr = self._loop.run_until_complete(
                        asyncio.wait_for(proc.stderr.read(), timeout=300)
                    )
                self._loop.run_until_complete(asyncio.wait_for(proc.wait(), timeout=300))
            except TimeoutError:
                proc.kill()
                self._loop.run_until_complete(proc.wait())
                raise RuntimeError("FFmpeg encoding timed out after 300 seconds.")

            if proc.returncode != 0:
                error_msg = stderr.decode("utf-8", errors="replace")
                raise RuntimeError(f"FFmpeg encoding failed: {error_msg}")

            self._notify_progress("completed")
            return self._output_path
        finally:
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
            except (TimeoutError, OSError):
                return
            finally:
                self._process = None
                if self._loop is not None:
                    self._loop.close()
                    self._loop = None

        if self._output_path and os.path.exists(self._output_path):
            try:
                os.remove(self._output_path)
            except OSError:
                # File may already be deleted
                return

        self._frame_count = 0
        self._notify_progress("cancelled")
        return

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
    def frame_count(self) -> int:
        """Get current number of frames recorded."""
        return self._frame_count

    @property
    def duration_seconds(self) -> float:
        """Get current video duration in seconds."""
        if self._fps <= 0:
            return 0.0
        return self._frame_count / self._fps

    def get_progress(self) -> dict[str, object]:
        """Get recording progress info."""
        progress: dict[str, object] = {
            "frame_count": self._frame_count,
            "duration": self.duration_seconds,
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
        """Notify progress callback if set."""
        if self._progress_callback:
            try:
                progress_info = self.get_progress()
                progress_info["status"] = status
                self._progress_callback(progress_info)
            except (TypeError, ValueError):
                # Callback may not accept the dict or value
                return
        return

    def _image_to_bytes(self, image: object) -> bytes:
        """Convert a PIL Image or numpy array to raw RGBA bytes."""
        if hasattr(image, "mode") and hasattr(image, "tobytes"):
            pil_image = image
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            if pil_image.size != self._size:
                raise ValueError(
                    f"Frame size mismatch: expected {self._size[0]}x{self._size[1]}, "
                    f"got {pil_image.size[0]}x{pil_image.size[1]}"
                )
            return pil_image.tobytes()

        if hasattr(image, "tobytes") and hasattr(image, "shape"):
            arr = image
            if len(arr.shape) == 3:
                h, w = arr.shape[0], arr.shape[1]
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

    @classmethod
    def with_h264(cls, ffmpeg_path: str = "ffmpeg") -> FFmpegVideoAdapter:
        """Create adapter configured for H.264 encoding."""
        adapter = cls(ffmpeg_path)
        adapter._codec = "mpeg4"
        return adapter

    @classmethod
    def with_h264_open(cls, ffmpeg_path: str = "ffmpeg") -> FFmpegVideoAdapter:
        """Create adapter configured for H.264 via OpenH264."""
        adapter = cls(ffmpeg_path)
        adapter._codec = "mpeg4"
        return adapter

    @classmethod
    def with_h265(cls, ffmpeg_path: str = "ffmpeg") -> FFmpegVideoAdapter:
        """Create adapter configured for H.265/HEVC encoding."""
        adapter = cls(ffmpeg_path)
        adapter._codec = "libx265"
        return adapter


__all__ = ["EncodingConfig", "FFmpegVideoAdapter", "ModernGLSceneRenderer"]

