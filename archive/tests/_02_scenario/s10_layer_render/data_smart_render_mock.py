"""
Module: data_smart_render_mock.py

Tujuan:
    Menyediakan data mock (layer, config, expected output) untuk skenario smart render s07.

Masalah:
    Data mock yang tersebar di banyak test file menyebabkan inkonsistensi dan drift antar test.

Solusi:
    Memusat semua test data mock di satu file sehingga mudah diupdate dan konsisten.
"""

from typing import Any

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    LayerEntity,
)

_processor = Adapter_Pillow_Image()


def load_real_layers_from_psd() -> list[LayerEntity]:
    """Load layers from the real test.psd file."""
    from tests._00_foundation.base_setup import load_psd_world

    world = load_psd_world()
    if not world:
        return []

    # Flatten the hierarchy if needed or just iterate visible
    return list(world.scene.calculate_iterate_visible())


def mock_get_image(layer: LayerEntity) -> Any:
    """Generate a mock image for a layer."""
    return _processor.create_empty_image(
        int(layer.bounds.width),
        int(layer.bounds.height),
        (255, 0, 0, 255),
    )
