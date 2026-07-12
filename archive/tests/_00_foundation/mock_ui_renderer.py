"""
Module: mock_ui_renderer.py

Tujuan:
    Menyediakan mock UI renderer yang merekam frame render calls tanpa rendering ke screen nyata.

Masalah:
    UI renderer nyata membutuhkan display context yang tidak tersedia di environment headless CI/CD.

Solusi:
    Mock renderer yang mengimplementasikan interface rendering dan menyimpan frame calls untuk diverifikasi post-test.
"""

from tests._00_foundation.domain_imports import Adapter_Pillow_Image


class MockUiRenderer:
    """Mock UI renderer that returns a transparent image."""

    def __init__(self):
        self.image_processor = Adapter_Pillow_Image()

    def render_static_ui(self, layers):
        return self.image_processor.create_empty_image(100, 100, (0, 0, 0, 0))
