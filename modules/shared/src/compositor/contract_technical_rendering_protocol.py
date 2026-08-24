from abc import ABC, abstractmethod
from pathlib import Path
from typing import Protocol

from PIL import Image

from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    FrameCount,
    FrameRate,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    AspectRatio,
    EncodingConfig,
    QualityPreset,
    SceneFrame,
)
from modules.shared.src.system.taxonomy_system_vo import CodecVO, CrfVO, PresetVO


class RecordingRequestSpec(Protocol):
    """Structural shape every recording-request data bundle must satisfy."""

    @property
    def output_path(self) -> FilePath: ...

    @property
    def size(self) -> tuple[int, int] | object: ...

    @property
    def fps(self) -> FrameRate: ...

    @property
    def codec(self) -> CodecVO: ...

    @property
    def quality(self) -> QualityPreset | str: ...

    @property
    def crf(self) -> CrfVO | None: ...

    @property
    def preset(self) -> PresetVO | None: ...

    @property
    def progress_callback(self) -> object: ...

    @property
    def target_frames(self) -> FrameCount | None: ...

    @property
    def aspect_ratio(self) -> AspectRatio | None: ...

    @property
    def config(self) -> EncodingConfig | None: ...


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
