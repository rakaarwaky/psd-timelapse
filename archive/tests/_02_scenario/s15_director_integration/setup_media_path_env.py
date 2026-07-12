"""
Module: setup_media_path_env.py

Tujuan:
    Menyiapkan environment untuk skenario media path integration: temp directories, mock adapters, dan path variables.

Masalah:
    Environment setup yang tidak konsisten menyebabkan flaky tests karena path collision atau missing directories.

Solusi:
    Fixture yang membuat temp dir, mengkonfigurasi MediaOutputPath, dan melakukan cleanup setelah test selesai.
"""

from pathlib import Path

from tests._00_foundation.domain_imports import (
    Action,
    ActionType,
    DirectorEngine,
    TimelineEntity,
    WorldEntity,
)
from tests._00_foundation.mock_ui_renderer import MockUiRenderer
from tests._00_foundation.mock_video_port import MockVideoPort


def setup_director_with_mocks(output_service):
    """Setup DirectorEngine with all necessary mocks."""
    director = DirectorEngine()
    director.media_output_service = output_service
    director.video_port = MockVideoPort()
    director.ui_renderer_factory = lambda: MockUiRenderer()
    from unittest.mock import MagicMock

    director.psd_port = MagicMock()

    # Mock World
    mock_world = WorldEntity(1080, 1080)
    mock_world.source_path = Path("test_project.psd")
    director.world = mock_world

    # Mock Timeline
    director.timeline = TimelineEntity()
    director.timeline.calculate_add_action(Action("dummy", ActionType.NONE, 0.0, 1.0))

    return director
