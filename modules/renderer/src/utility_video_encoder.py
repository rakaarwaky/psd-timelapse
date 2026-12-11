"""FFmpeg video encoder utility with stateless helper functions and hardware acceleration."""

import os
import subprocess  # nosec B404 - argument-list FFmpeg invocation only, no shell
from pathlib import Path

import numpy as np
from PIL import Image

from modules.renderer.src.taxonomy_renderer_constant import (
    CRF_CAPABLE_CODECS,
    DEFAULT_PIXEL_FORMAT,
    FALLBACK_CRF,
    FALLBACK_PRESET,
    FASTSTART_CODECS,
    VAAPI_DEVICE_PATH,
)
from modules.renderer.src.taxonomy_renderer_vo import EncodingConfig


def normalize_video_dimensions(size: tuple[int, int]) -> tuple[int, int]:
    """Ensure width and height are even integers for H.264 macroblock alignment."""
    width, height = size
    norm_w = width if width % 2 == 0 else width + 1
    norm_h = height if height % 2 == 0 else height + 1
    return (norm_w, norm_h)


def _probe_codec(ffmpeg_path: str, codec: str) -> bool:
    """Check if the codec can be initialized by ffmpeg.

    VAAPI codecs require an nv12 input with a hwupload filter; the generic
    64×64 nullsrc cannot feed them, so a dedicated probe is used.
    """
    is_vaapi = codec in {"h264_vaapi", "hevc_vaapi", "av1_vaapi"}
    try:
        if is_vaapi:
            cmd = [
                ffmpeg_path,
                "-y",
                "-threads",
                "0",
                "-loglevel",
                "error",
                "-vaapi_device",
                VAAPI_DEVICE_PATH,
                "-f",
                "lavfi",
                "-i",
                "testsrc=duration=0.04:size=320x240:rate=30",
                "-vf",
                "format=nv12,hwupload",
                "-c:v",
                codec,
                "-f",
                "null",
                "-",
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
                "lavfi",
                "-i",
                "nullsrc=s=64x64:d=0.04",
                "-c:v",
                codec,
                "-f",
                "null",
                "-",
            ]
        res = subprocess.run(cmd, capture_output=True, check=False)  # nosec B603
        return res.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def resolve_ffmpeg_codec(ffmpeg_path: str, requested_codec: str) -> str:
    """Detect available hardware/software codecs and choose the best candidate."""
    try:
        # Invariant: fixed argv probe (`ffmpeg -encoders`), no shell, no user input.
        res = subprocess.run(  # nosec B603
            [ffmpeg_path, "-encoders"],
            capture_output=True,
            text=True,
            check=False,
        )
        output = res.stdout
    except (OSError, subprocess.SubprocessError):
        return requested_codec

    # Preferred order: GPU VAAPI (offloads the heaviest encode step to the
    # dGPU) first when a device is present, then the requested codec, then
    # CPU fallbacks. Putting the requested codec first meant libx264 always
    # won the probe and VAAPI was never selected.
    candidates: list[str] = []
    if os.path.exists(VAAPI_DEVICE_PATH):
        candidates.append("h264_vaapi")
        candidates.append("hevc_vaapi")
    candidates.append(requested_codec)
    candidates += ["libx264", "libopenh264", "h264_amf", "h264_nvenc", "mpeg4"]
    for c in candidates:
        if c in output and _probe_codec(ffmpeg_path, c):
            return c
    return requested_codec


def _input_args(
    ffmpeg_path: str,
    size: tuple[int, int],
    fps: int,
    *,
    vaapi_device: bool = False,
) -> list[str]:
    """Build the rawvideo input section shared by every encoder path."""
    width, height = normalize_video_dimensions(size)
    head = [ffmpeg_path, "-y", "-threads", "0", "-loglevel", "error"]
    if vaapi_device:
        head += ["-vaapi_device", VAAPI_DEVICE_PATH]
    return [
        *head,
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


def _vaapi_output_args(codec: str) -> list[str]:
    """Build VAAPI-specific filter and encoder arguments."""
    return [
        "-vf",
        "format=nv12,hwupload",
        "-c:v",
        codec,
        "-b:v",
        "8M",
        "-maxrate",
        "12M",
        "-bufsize",
        "16M",
    ]


def _quality_args(codec: str, config: EncodingConfig) -> list[str]:
    """Build preset/crf arguments for encoders that honor them."""
    if codec in CRF_CAPABLE_CODECS:
        return ["-preset", config.preset, "-crf", str(config.crf)]
    return []


def _codec_output_args(codec: str, config: EncodingConfig) -> list[str]:
    """Build encoder arguments for the selected software codec."""
    args = ["-c:v", codec]
    if codec == "libopenh264":
        return [*args, "-pix_fmt", DEFAULT_PIXEL_FORMAT]
    if codec == "libvpx-vp9":
        return [
            *args,
            "-crf",
            str(config.crf),
            "-b:v",
            "0",
            "-pix_fmt",
            DEFAULT_PIXEL_FORMAT,
        ]
    return [
        *args,
        *_quality_args(codec, config),
        "-pix_fmt",
        config.pixel_format,
    ]


def build_ffmpeg_command_args(
    ffmpeg_path: str,
    output_path: str,
    size: tuple[int, int],
    fps: int,
    codec: str,
    config: EncodingConfig,
    aspect_ratio: str | None = None,
    png_sequence: bool = False,
) -> list[str]:
    """Build FFmpeg command line arguments for rawvideo stdin streaming.

    With ``png_sequence`` the encoder writes a lossless PNG image sequence
    (``frame_%06d.png`` inside the output directory) instead of one video
    file; the alpha channel survives because both the input and the PNG
    encoder stay RGBA.
    """
    is_vaapi = codec in {"h264_vaapi", "hevc_vaapi", "av1_vaapi"}
    cmd = _input_args(ffmpeg_path, size, fps, vaapi_device=is_vaapi)
    if png_sequence:
        cmd += ["-c:v", "png", "-pix_fmt", "rgba"]
    elif is_vaapi:
        cmd += _vaapi_output_args(codec)
    else:
        cmd += _codec_output_args(codec, config)
    if codec in FASTSTART_CODECS and not png_sequence:
        cmd += ["-movflags", "+faststart"]
    if aspect_ratio and not png_sequence:
        cmd += ["-aspect", aspect_ratio]
    if png_sequence:
        pattern = str(Path(output_path) / "frame_%06d.png")
        cmd.append(pattern)
    else:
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
    actual_crf = crf if crf is not None else FALLBACK_CRF
    actual_preset = preset if preset is not None else FALLBACK_PRESET
    return EncodingConfig(
        codec=codec,
        crf=actual_crf,
        preset=actual_preset,
        pixel_format=DEFAULT_PIXEL_FORMAT,
    )


def normalize_recording_size(size: tuple[int, int] | object) -> tuple[int, int]:
    """Coerce a size tuple or width/height object into even video dimensions."""
    width = getattr(size, "width", None) or (
        size[0] if isinstance(size, tuple) else 1080
    )
    height = getattr(size, "height", None) or (
        size[1] if isinstance(size, tuple) else 1920
    )
    return normalize_video_dimensions((int(width), int(height)))


def prepare_output_file(output_path: str) -> str:
    """Create the output directory and clear any stale file at the path.

    Refuses to remove the file when it is a symlink, to avoid deleting an
    unintended target.
    """
    abs_output_path = os.path.abspath(output_path)
    output_dir = os.path.dirname(abs_output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    if os.path.islink(abs_output_path):
        raise FileNotFoundError(
            f"Refusing to remove symlink at {abs_output_path!r}; "
            "output path must not be a symlink"
        )
    if os.path.exists(abs_output_path):
        try:
            os.remove(abs_output_path)
        except OSError:
            pass
    return abs_output_path


def prepare_output_sequence(output_dir: str) -> str:
    """Create the frames directory and clear stale frame files from it.

    The encoder writes ``frame_%06d.png`` into this directory, so only files
    matching that pattern are removed: a re-render must not leave higher-index
    frames from a longer previous run behind, and unrelated files in a
    user-chosen directory are never touched. Refuses a symlinked directory,
    mirroring ``prepare_output_file``.
    """
    abs_output_dir = os.path.abspath(output_dir)
    if os.path.islink(abs_output_dir):
        raise FileNotFoundError(
            f"Refusing to write into symlink at {abs_output_dir!r}; "
            "output directory must not be a symlink"
        )
    os.makedirs(abs_output_dir, exist_ok=True)
    for stale in Path(abs_output_dir).glob("frame_*.png"):
        if stale.is_file() and not stale.is_symlink():
            try:
                stale.unlink()
            except OSError:
                pass
    return abs_output_dir
