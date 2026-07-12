"""
Module: setup_optimized_env.py

Tujuan:
    Menyiapkan environment untuk skenario optimized director: batch size, cache config, dan mock adapters.

Masalah:
    Konfigurasi optimized mode yang tersebar mempersulit understanding tentang parameter mana yang mempengaruhi optimisasi.

Solusi:
    Fixture terpusat yang mengkonfigurasi semua parameter optimisasi dan mengembalikan environment yang siap ditest.
"""

import unittest.mock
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


def setup_director_and_factories(output_service):
    """Setup Director with Mock Factories."""
    director = DirectorEngine()
    director.media_output_service = output_service
    director.video_port = MockVideoPort()
    director.ui_renderer_factory = lambda: MockUiRenderer()
    from unittest.mock import MagicMock

    director.psd_port = MagicMock()
    director.cpu_backend = MagicMock()
    director.gpu_backend = MagicMock()

    mock_world = WorldEntity(100, 100)
    mock_world.source_path = Path("test_project.psd")
    director.world = mock_world

    director.timeline = TimelineEntity()
    director.timeline.calculate_add_action(Action("L1", ActionType.NONE, 0.0, 1.0))

    mock_animator = unittest.mock.MagicMock()
    mock_compositor = unittest.mock.MagicMock()

    director.animator_factory = unittest.mock.MagicMock(return_value=mock_animator)
    director.compositor_factory = unittest.mock.MagicMock(return_value=mock_compositor)

    return director, mock_world
