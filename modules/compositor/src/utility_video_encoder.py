"""FFmpeg video encoder utility with stateless helper functions and hardware acceleration."""

import os
import subprocess

import numpy as np
from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import EncodingConfig


def normalize_video_dimensions(size: tuple[int, int]) -> tuple[int, int]:
    """Ensure width and height are even integers for H.264 macroblock alignment."""
    width, height = size
    norm_w = width if width % 2 == 0 else width + 1
    norm_h = height if height % 2 == 0 else height + 1
    return (norm_w, norm_h)


def resolve_ffmpeg_codec(ffmpeg_path: str, requested_codec: str) -> str:
    """Detect available hardware/software codecs and choose the best candidate."""
    try:
        res = subprocess.run(
            [ffmpeg_path, "-encoders"],
            capture_output=True,
            text=True,
            check=False,
        )
        output = res.stdout
    except (OSError, subprocess.SubprocessError):
        return requested_codec

    has_vaapi = os.path.exists("/dev/dri/renderD128")
    candidates = [
        requested_codec,
        "h264_vaapi" if has_vaapi else None,
        "libx264",
        "libopenh264",
        "h264_amf",
        "h264_nvenc",
        "mpeg4",
    ]
    for c in candidates:
        if c and c in output:
            return c
    return requested_codec


def build_ffmpeg_command_args(
    ffmpeg_path: str,
    output_path: str,
    size: tuple[int, int],
    fps: int,
    codec: str,
    config: EncodingConfig,
    aspect_ratio: str | None = None,
) -> list[str]:
    """Build FFmpeg command line arguments for rawvideo stdin streaming."""
    width, height = normalize_video_dimensions(size)

    if codec == "h264_vaapi":
        cmd = [
            ffmpeg_path,
            "-y",
            "-threads",
            "0",
            "-loglevel",
            "error",
            "-vaapi_device",
            "/dev/dri/renderD128",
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
            "-vf",
            "format=nv12,hwupload",
            "-c:v",
            "h264_vaapi",
            "-b:v",
            "8M",
            "-maxrate",
            "12M",
            "-bufsize",
            "16M",
        ]
    else:
        cmd = [
            ffmpeg_path,
            "-y",
            "-threads",
            "0",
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

    if codec in ("libx264", "libopenh264", "mpeg4", "libx265", "h264_nvenc", "h264_vaapi"):
        cmd.extend(["-movflags", "+faststart"])

    if aspect_ratio:
        cmd.extend(["-aspect", aspect_ratio])

    cmd.append(output_path)
    return cmd


def image_to_raw_bytes(image: object) -> bytes:
    """Convert a PIL Image, raw bytes, or numpy array to raw RGBA bytes."""
    if isinstance(image, (bytes, bytearray, memoryview)):
        return bytes(image)
    if isinstance(image, Image.Image):
        pil_image = image
        if pil_image.mode != "RGBA":
            pil_image = pil_image.convert("RGBA")
        return pil_image.tobytes()
    if isinstance(image, np.ndarray):
        return image.tobytes()
    raise TypeError(f"Unsupported image type: {type(image)}")


def resolve_encoding_config(
    codec: str,
    config: EncodingConfig | None,
    crf: int | None,
    preset: str | None,
) -> EncodingConfig:
    """Return the effective encoding configuration for a recording session."""
    if config is not None:
        return config
    actual_crf = crf if crf is not None else 18
    actual_preset = preset if preset is not None else "medium"
    return EncodingConfig(
        codec=codec,
        crf=actual_crf,
        preset=actual_preset,
        pixel_format="yuv420p",
    )


def normalize_recording_size(size: tuple[int, int] | object) -> tuple[int, int]:
    """Coerce a size tuple or width/height object into even video dimensions."""
    width = getattr(size, "width", None) or (size[0] if isinstance(size, tuple) else 1080)
    height = getattr(size, "height", None) or (size[1] if isinstance(size, tuple) else 1920)
    return normalize_video_dimensions((int(width), int(height)))


def prepare_output_file(output_path: str) -> str:
    """Create the output directory and clear any stale file at the path."""
    abs_output_path = os.path.abspath(output_path)
    output_dir = os.path.dirname(abs_output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    if os.path.exists(abs_output_path):
        try:
            os.remove(abs_output_path)
        except OSError:
            pass
    return abs_output_path


def build_black_video_command_args(
    ffmpeg_path: str,
    path: str,
    width: int,
    height: int,
    duration: int = 1,
) -> list[str]:
    """Build FFmpeg lavfi arguments producing a black placeholder video."""
    return [
        ffmpeg_path,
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
