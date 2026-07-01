"""
Module: service_psd_loader.py

Tujuan:
    Menyediakan service helper untuk memuat PSD mock ke dalam format yang dapat diproses compositor.

Masalah:
    Loading PSD secara langsung di setiap test menyebabkan dependency pada file system dan slow test.

Solusi:
    Service helper yang menyediakan pre-loaded mock PSD data tanpa I/O ke file system.
"""

from tests._00_foundation.base_setup import load_psd_world

# Constants
MIN_EXPECTED_LAYERS = 4


def load_psd_and_validate_layers(psd_path: str, fail_callback):
    """Load PSD and validate layer count.

    Args:
        psd_path: Path to the PSD file.
        fail_callback: Callback function to call on failure (e.g., self.fail).

    Returns:
        Tuple of (world, all_layers_list) if successful.
    """
    world = load_psd_world()
    if not world:
        fail_callback(f"Error: PSD not found or failed to load at {psd_path}")

    all_layers_list = list(world.scene.calculate_iterate_all())
    if len(all_layers_list) < MIN_EXPECTED_LAYERS:
        fail_callback(f"Error: Expected at least {MIN_EXPECTED_LAYERS} layers in PSD.")

    return world, all_layers_list
