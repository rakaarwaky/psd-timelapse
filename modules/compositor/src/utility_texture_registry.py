"""In-memory texture registry for compositor-generated scene planes."""

from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import replace

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    lru_lookup,
    lru_store,
)

_texture_store: OrderedDict[str, Image.Image] = OrderedDict()


def store_texture(path_str: str, image: object) -> None:
    """Register one rendered frame texture under its virtual path."""
    if isinstance(image, Image.Image):
        lru_store(_texture_store, path_str, image, TEXTURE_STORE_LIMIT)


def peek_texture(path_str: str) -> Image.Image | None:
    """Return a stored texture copy, or None when absent."""
    image = lru_lookup(_texture_store, path_str)
    if image is not None:
        return image.copy()
    return None


def with_inline_pixels(layers: Sequence[SceneLayer]) -> list[SceneLayer]:
    """Attach registry pixels inline so scene frames are self-contained."""
    resolved: list[SceneLayer] = []
    for layer in layers:
        if layer.image_data is None and layer.texture_path:
            pixels = peek_texture(layer.texture_path)
            if pixels is not None:
                resolved.append(replace(layer, image_data=pixels))
                continue
        resolved.append(layer)
    return resolved
