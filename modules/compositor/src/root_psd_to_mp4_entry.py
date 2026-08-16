"""End-to-end PSD to MP4 composition root for the P0 production path."""

from dataclasses import dataclass
from pathlib import Path
import json

from PIL import Image, ImageEnhance
from psd_tools import PSDImage

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.infrastructure_ffmpeg_adapter import FFmpegVideoAdapter
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)


@dataclass(frozen=True)
class PsdToMp4Config:
    """Canonical P0 render settings."""

    width: int = 1080
    height: int = 1920
    fps: int = 30
    crf: int = 18
    codec: str = "libx264"
    pixel_format: str = "yuv420p"


@dataclass(frozen=True)
class PsdToMp4Result:
    """Artifacts emitted by the end-to-end pipeline."""

    video_path: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path
    total_frames: int
    fps: float


class PsdToMp4Pipeline:
    """Connect the three bounded contexts without mocks or placeholder video."""

    def __init__(
        self,
        scripting: ScriptingContainer | None = None,
        animator: AnimatorContainer | None = None,
        config: PsdToMp4Config | None = None,
    ) -> None:
        self._scripting = scripting or ScriptingContainer()
        self._animator = animator or AnimatorContainer()
        self._config = config or PsdToMp4Config()

    def render(self, psd_path: Path, output_path: Path, work_dir: Path) -> PsdToMp4Result:
        """Parse PSD, generate both manifests, and encode a real MP4."""
        source_path = psd_path.expanduser().resolve()
        if not source_path.is_file():
            raise FileNotFoundError(f"PSD fixture not found: {source_path}")
        if source_path.suffix.lower() not in {".psd", ".psb", ".pdd"}:
            raise ValueError(f"Unsupported PSD extension: {source_path.suffix}")

        work_dir.mkdir(parents=True, exist_ok=True)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        scripting_manifest_path = work_dir / f"scripting-manifest-{source_path.stem}.json"
        animator_manifest_path = work_dir / f"animator-manifest-{source_path.stem}.json"

        self._scripting.orchestrator.orchestrate(
            PsdFilePathVO(value=str(source_path)),
            output_path=ManifestPathVO(value=str(scripting_manifest_path)),
        )
        self._animator.orchestrator.orchestrate(
            search_dir=FilePath(value=str(scripting_manifest_path)),
            output_path=FilePath(value=str(animator_manifest_path)),
            psd_path=str(source_path),
        )

        animator_manifest = json.loads(animator_manifest_path.read_text(encoding="utf-8"))
        total_frames = int(animator_manifest["total_frames"])
        fps = float(animator_manifest["fps"])
        if total_frames <= 0 or fps <= 0:
            raise ValueError("Animator manifest must contain positive frame count and FPS")

        composite = PSDImage.open(source_path).composite()
        if composite is None:
            raise ValueError(f"PSD composite is empty: {source_path}")
        base = self._prepare_canvas(composite.convert("RGBA"))
        encoder = FFmpegVideoAdapter()
        encoder.start_recording(
            str(output_path),
            (self._config.width, self._config.height),
            fps=int(fps),
            codec=self._config.codec,
            quality="medium",
            crf=self._config.crf,
            target_frames=total_frames,
            aspect_ratio="9:16",
        )
        for frame_index in range(total_frames):
            encoder.add_frame(self._frame_at(base, frame_index, total_frames))
        encoder.save()

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg did not produce a non-empty video: {output_path}")
        return PsdToMp4Result(
            video_path=output_path,
            scripting_manifest_path=scripting_manifest_path,
            animator_manifest_path=animator_manifest_path,
            total_frames=total_frames,
            fps=fps,
        )

    def _prepare_canvas(self, image: Image.Image) -> Image.Image:
        scale = max(self._config.width / image.width, self._config.height / image.height)
        resized = image.resize(
            (round(image.width * scale), round(image.height * scale)),
            Image.Resampling.LANCZOS,
        )
        left = (resized.width - self._config.width) // 2
        top = (resized.height - self._config.height) // 2
        return resized.crop(
            (left, top, left + self._config.width, top + self._config.height)
        )

    def _frame_at(self, base: Image.Image, frame_index: int, total_frames: int) -> Image.Image:
        progress = frame_index / max(total_frames - 1, 1)
        zoom = 1.0 + 0.06 * progress
        crop_width = round(self._config.width / zoom)
        crop_height = round(self._config.height / zoom)
        x = round((self._config.width - crop_width) * progress)
        y = round((self._config.height - crop_height) * (1.0 - progress))
        frame = base.crop((x, y, x + crop_width, y + crop_height)).resize(
            (self._config.width, self._config.height), Image.Resampling.LANCZOS
        )
        return ImageEnhance.Brightness(frame).enhance(0.92 + 0.08 * progress)
