"""
Purpose: DI container that wires all compositor module dependencies together.
"""

from modules.compositor.src.agent_compositor_orchestrator import CompositorAgent
from modules.compositor.src.infrastructure_ffmpeg_adapter import FFmpegVideoAdapter
from modules.compositor.src.infrastructure_pillow_image import Adapter_Pillow_Image


class CompositorContainer:
    """DI container for the compositor module.

    Wires infrastructure adapters into the CompositorAgent orchestrator.
    """

    def __init__(self):
        self._video_port = FFmpegVideoAdapter()
        self._image_processor = Adapter_Pillow_Image()

        self._orchestrator = CompositorAgent(
            video_port=self._video_port,
        )

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def video_port(self):
        return self._video_port

    @property
    def image_processor(self):
        return self._image_processor
