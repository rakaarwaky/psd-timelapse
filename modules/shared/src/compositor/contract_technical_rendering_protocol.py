from abc import ABC, abstractmethod
from pathlib import Path

from PIL import Image

from modules.shared.src.common.taxonomy_common_constant import DEFAULT_FPS
from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    FrameCount,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    QualityPreset,
    SceneFrame,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame


class TechnicalRenderingProtocol(ABC):
    @abstractmethod
    def render(
        self, scene_frame: SceneFrame, work_dir: Path | None = None
    ) -> Image.Image:
        """Render one complete projected scene frame into RGBA pixels."""

    @abstractmethod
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
    ) -> None: ...

    @abstractmethod
    def add_frame(self, image: object) -> None: ...

    @abstractmethod
    def add_frames(self, images: list[object]) -> None: ...

    @abstractmethod
    def save(self) -> FilePath: ...

    @abstractmethod
    def cancel(self) -> None: ...

    @abstractmethod
    def generate_black_video(
        self, path: str, width: int, height: int, duration: int = 1
    ) -> bool: ...

    @property
    @abstractmethod
    def frame_count(self) -> FrameCount: ...

    @property
    @abstractmethod
    def duration_seconds(self) -> Duration: ...

    @abstractmethod
    def get_progress(self) -> dict[str, object]: ...
