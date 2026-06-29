# PURPOSE: Adapter protocol for media output operations

from typing import Protocol, runtime_checkable


@runtime_checkable
class MediaAdapterProtocol(Protocol):
    """Protocol for generating playable media from frames."""

    def compile_video(
        self, frame_directory: str, output_path: str, fps: int
    ) -> bool: ...
    def extract_frames(self, video_path: str, output_directory: str) -> int: ...
