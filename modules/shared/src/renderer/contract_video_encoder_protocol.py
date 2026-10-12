"""Video encoder protocol for streaming raw frames into FFmpeg."""

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameCount
from modules.shared.src.renderer.taxonomy_renderer_vo import RecordingParams


class IVideoEncoderProtocol(ABC):
    """Contract for one sequential FFmpeg recording session."""

    @abstractmethod
    def start_recording(self, request: RecordingParams) -> None:
        """Spawn the encoder subprocess for one output video."""

    @abstractmethod
    def add_frame(self, raw_bytes: bytes) -> None:
        """Stream one raw RGBA frame into the encoder stdin pipe."""

    @abstractmethod
    def save(self) -> FilePath:
        """Finalize the encoding and return the written video path."""

    @abstractmethod
    def cancel(self) -> None:
        """Kill the subprocess and remove any partial output file."""

    @abstractmethod
    def get_progress(self) -> dict[str, object]:
        """Return recording progress metrics for observability."""

    @property
    @abstractmethod
    def frame_count(self) -> FrameCount:
        """Return the number of frames written so far."""


__all__ = ["IVideoEncoderProtocol"]
