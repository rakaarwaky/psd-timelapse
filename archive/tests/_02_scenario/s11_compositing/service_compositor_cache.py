"""
Module: service_compositor_cache.py

Tujuan:
    Menyediakan service helper untuk mengelola compositor frame cache dalam skenario s08.

Masalah:
    Cache management yang salah menyebabkan frame staleness atau memory leak dalam test jangka panjang.

Solusi:
    Service helper yang mengekspos clear/invalidate cache API untuk digunakan dalam setup/teardown test.
"""


def initialize_compositor_cache(world, compositor):
    """Initialize compositor layer cache.

    Args:
        world: The PSD world object.
        compositor: The FrameCompositor instance.
    """
    for layer in world.scene.calculate_iterate_all():
        image_data = layer.metadata.get("image")
        if image_data:
            compositor.layer_service._layer_cache[layer.id] = image_data
        else:
            width = int(layer.bounds.width) if layer.bounds.width > 0 else 1
            height = int(layer.bounds.height) if layer.bounds.height > 0 else 1
            compositor.layer_service._layer_cache[layer.id] = (
                compositor.image_processor.create_empty_image(
                    width, height, (0, 0, 0, 0)
                )
            )
