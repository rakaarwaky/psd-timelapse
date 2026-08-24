from abc import ABC, abstractmethod
from pathlib import Path
from typing import Protocol

from PIL import Image

from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    FrameCount,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    EncodingConfig,
    QualityPreset,
    SceneFrame,
)


class RecordingRequestSpec(Protocol):
    """Structural shape every recording-request data bundle must satisfy."""

    output_path: str
    size: tuple[int, int] | object
    fps: int
    codec: str
    quality: QualityPreset | str
    crf: int | None
    preset: str | None
    progress_callback: object | None
    target_frames: int | None
    aspect_ratio: str | None
    config: EncodingConfig | None


class TechnicalRenderingProtocol(ABC):
    @abstractmethod
    def render(
        self, scene_frame: SceneFrame, work_dir: Path | None = None
    ) -> Image.Image:
        """Render one complete projected scene frame into RGBA pixels."""

    @abstractmethod
    def start_recording(self, request: RecordingRequestSpec) -> None: ...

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
