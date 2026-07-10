from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Adapter protocol for media output operations




class MediaAdapterProtocol(ABC):
    """Protocol for generating playable media from frames."""

    @abstractmethod
    def compile_video(
        self, frame_directory: str, output_path: str, fps: int
    ) -> bool: ...
    @abstractmethod
    def extract_frames(self, video_path: str, output_directory: str) -> int: ...
