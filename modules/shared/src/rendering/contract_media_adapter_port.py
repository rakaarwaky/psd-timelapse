from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import FilePath, ScalarVO, ToggleVO
# PURPOSE: Adapter protocol for media output operations




class MediaAdapterProtocol(ABC):
    """Protocol for generating playable media from frames."""

    @abstractmethod
    def compile_video(
        self, frame_directory: FilePath, output_path: FilePath, fps: ScalarVO
    ) -> ToggleVO: ...
    @abstractmethod
    def extract_frames(self, video_path: FilePath, output_directory: FilePath) -> ScalarVO: ...
