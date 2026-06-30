"""
Module: layer_compositor_module.py

Tujuan:
    Layer stack config → Layer-level compositor

Masalah:
    Layer-by-layer composition needs proper blend mode and mask support

Solusi:
    Creates layer compositor with blend engine, mask support, and alpha compositing
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from collections.abc import Callable, Generator
from typing import Any

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositeFrame,
    CompositeLayer,
    LayerType,
)

from src.core._02_capabilities._03_compositor._09_compose.merge_layers import (
    merge_layer_images,
)


def _MultiLayerCompositor____init__(
    self,
    width: int,
    height: int,
    image_processor: Any,
    background_color: tuple[Any, ...] = (0, 0, 0, 0),
):
    self.width = width
    self.height = height
    self.image_processor = image_processor
    self.background_color = background_color
    self._layers: list[CompositeLayer] = []
    self._static_cache: dict[str, Any] = {}


def _MultiLayerCompositor__add_static_layer(
    self, name: str, image: Any, z_index: int = 0
) -> None:
    """
    Add a static layer that composes once and is reused.

    Args:
        name: Layer identifier
        image: Pre-composed image for this layer
        z_index: Stacking order (higher = on top)
    """
    layer = CompositeLayer(
        name=name, layer_type=LayerType.STATIC, z_index=z_index, static_image=image
    )
    self._layers.append(layer)
    self._static_cache[name] = image


def _MultiLayerCompositor__add_dynamic_layer(
    self,
    name: str,
    frame_generator: Callable[[int], Any],
    frame_count: int,
    z_index: int = 0,
) -> None:
    """
    Add a dynamic layer that composes each frame.

    Args:
        name: Layer identifier
        frame_generator: Function that generates frame image given frame number
        frame_count: Total number of frames
        z_index: Stacking order (higher = on top)
    """
    layer = CompositeLayer(
        name=name,
        layer_type=LayerType.DYNAMIC,
        z_index=z_index,
        frame_count=frame_count,
        _frame_generator=frame_generator,
    )
    self._layers.append(layer)


def _MultiLayerCompositor___get_sorted_layers(self) -> list[CompositeLayer]:
    """Get layers sorted by z_index (lowest first)."""
    return sorted(self._layers, key=lambda layer: layer.z_index)


def _MultiLayerCompositor__compose_frame(self, frame_number: int) -> Any:
    """
    Compose a single frame by merging all layers.

    Args:
        frame_number: Current frame index

    Returns:
        Composed Abstract Image
    """
    frame = self.image_processor.create_empty_image(
        self.width, self.height, color=self.background_color, mode="RGBA"
    )
    layer_images = []
    for layer in self._get_sorted_layers():
        img = self._get_layer_image(layer, frame_number)
        if img:
            layer_images.append(img)
    return merge_layer_images(base_frame=frame, layer_images=layer_images)


def _MultiLayerCompositor___get_layer_image(
    self, layer: CompositeLayer, frame_number: int
) -> Any | None:
    """Get image for a layer at given frame."""
    if layer.layer_type == LayerType.STATIC:
        return layer.static_image
    elif layer.layer_type == LayerType.DYNAMIC:
        if layer._frame_generator:
            return layer._frame_generator(frame_number)
    return None


def _MultiLayerCompositor__iterate_frames(
    self, total_frames: int
) -> Generator[CompositeFrame, None, None]:
    """
    Iterate and compose all frames.

    Args:
        total_frames: Total number of frames to generate

    Yields:
        CompositeFrame with frame number and composed image
    """
    for frame_num in range(total_frames):
        image = self.compose_frame(frame_num)
        yield CompositeFrame(frame_number=frame_num, image=image)


def _MultiLayerCompositor__get_layer_count(self) -> dict[str, Any]:
    """Get count of layers by type."""
    static_count = sum(
        (1 for layer in self._layers if layer.layer_type == LayerType.STATIC)
    )
    dynamic_count = sum(
        (1 for layer in self._layers if layer.layer_type == LayerType.DYNAMIC)
    )
    return {
        "static": static_count,
        "dynamic": dynamic_count,
        "total": len(self._layers),
    }


def _MultiLayerCompositor__clear(self) -> None:
    """Clear all layers and cache."""
    self._layers.clear()
    self._static_cache.clear()


def MultiLayerCompositor(*args, **kwargs):
    """Factory compatibility wrapper replacing class `MultiLayerCompositor`."""
    _obj = SimpleNamespace(_capability_name="MultiLayerCompositor")
    setattr(
        _obj,
        "add_static_layer",
        MethodType(_MultiLayerCompositor__add_static_layer, _obj),
    )
    setattr(
        _obj,
        "add_dynamic_layer",
        MethodType(_MultiLayerCompositor__add_dynamic_layer, _obj),
    )
    setattr(
        _obj,
        "_get_sorted_layers",
        MethodType(_MultiLayerCompositor___get_sorted_layers, _obj),
    )
    setattr(
        _obj, "compose_frame", MethodType(_MultiLayerCompositor__compose_frame, _obj)
    )
    setattr(
        _obj,
        "_get_layer_image",
        MethodType(_MultiLayerCompositor___get_layer_image, _obj),
    )
    setattr(
        _obj, "iterate_frames", MethodType(_MultiLayerCompositor__iterate_frames, _obj)
    )
    setattr(
        _obj,
        "get_layer_count",
        MethodType(_MultiLayerCompositor__get_layer_count, _obj),
    )
    setattr(_obj, "clear", MethodType(_MultiLayerCompositor__clear, _obj))
    _MultiLayerCompositor____init__(_obj, *args, **kwargs)
    return _obj
