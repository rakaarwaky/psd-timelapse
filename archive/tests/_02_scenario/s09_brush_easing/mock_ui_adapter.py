"""
Module: mock_ui_adapter.py

Tujuan:
    Menyediakan mock UI adapter untuk merekam progress update tanpa UI dependency dalam test s10.

Masalah:
    UI adapter nyata membutuhkan display context; tanpa mock, test menghasilkan side effects yang tidak diinginkan.

Solusi:
    Mock yang menyimpan progress callback calls dan mengekspos interface verifikasi.
"""

from tests._00_foundation.domain_imports import Adapter_Pillow_Image

_processor = Adapter_Pillow_Image()

from .data_easing_config import SCENE_HEIGHT, SCENE_WIDTH


class EasingUIRenderer:
    """Mock UI renderer that returns transparent overlay."""

    def render_static_ui(self, layers):
        return _processor.create_empty_image(SCENE_WIDTH, SCENE_HEIGHT, (0, 0, 0, 0))


def ui_factory():
    """Factory function for creating UI renderer."""
    return EasingUIRenderer()
