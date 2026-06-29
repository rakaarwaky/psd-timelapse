"""
Module: compositor_agent.py

Tujuan:
    Mengimplementasikan logika utama untuk agen Compositor dalam orkestrasi AES.
    Bertanggung jawab untuk melakukan komposisi layer, mengatur blend mode,
    dan mengelola urutan layer dalam frame.

Masalah:
    Kontrak CompositorProtocol dalam Taxonomy belum memiliki implementasi terpisah di layer Capabilities.
    Logika agen sebelumnya embedded di dalam compositor_director.py.

Solusi:
    Memisahkan implementasi `CompositorAgent` ke file ini agar konsisten dengan pola
    `scripting_agent.py` dan `animator_agent.py`. Agen ini menggunakan sub-layer services
    (CompositeService, VisibilityService, ComposeService) untuk operasi komposisi.

Manifest:
    Compositor Agent Implementation
"""

import dataclasses
import tracemalloc
from types import MethodType, SimpleNamespace
from typing import Any, Dict, List

from src.core._01_taxonomy._01_value_objects._02_visual.static_overlay import (
    HUDOverlay,
)
from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
    OverlayMode,
    UITheme,
)
from src.core._02_capabilities._02_animator._03_generators.apply_mask_to_layer import (
    apply_mask_to_layer,
)

from ._02_viewport.viewport_frame_module import compose_viewport_frame
from ._04_visibility.visibility_service import VisibilityService
from ._05_effects.composite_service import CompositeService
from ._09_compose.compose_psd_content import compose_psd_content
from ._09_compose.compose_service import ComposeService
from .compositor_protocol import (
    Compositor,
    Err,
    FrameData,
    LayerId,
    Ok,
    RenderState,
    ResultBox,
)


# Internal Workers
def _MemoryGuard____init__(self, limit_mb: int = 512):
    self.limit_mb = limit_mb
    self._started = False


def _MemoryGuard__start(self):
    tracemalloc.start()
    self._started = True


def _MemoryGuard__check(self) -> bool:
    if not self._started:
        return True
    current, _peak = tracemalloc.get_traced_memory()
    return current <= self.limit_mb * 1024 * 1024


def _MemoryGuard__stop(self):
    if self._started:
        tracemalloc.stop()
        self._started = False


def MemoryGuard(*args, **kwargs):
    """Classless compatibility wrapper replacing MemoryGuard class."""
    _obj = SimpleNamespace(_capability_name="MemoryGuard")
    setattr(_obj, "start", MethodType(_MemoryGuard__start, _obj))
    setattr(_obj, "check", MethodType(_MemoryGuard__check, _obj))
    setattr(_obj, "stop", MethodType(_MemoryGuard__stop, _obj))
    _MemoryGuard____init__(_obj, *args, **kwargs)
    return _obj


def _CompositorAgent____init__(self, *args, **kwargs):
    self.infra = None
    self.capability_deps = None


def _CompositorAgent__wire(self, infra: Any, capability_deps: Any = None) -> None:
    """Inject dependencies (Synchronous for backward compatibility)."""
    self.infra = infra
    self.capability_deps = capability_deps


async def _CompositorAgent__orchestrate(
    self, infra: Any, capability_deps: Any = None
) -> Dict[str, Any]:
    """Async orchestration entry point."""
    self.wire(infra, capability_deps)
    return {"compositor": self}


def _CompositorAgent__composite_layers(self, layer_ids: list[LayerId]) -> Any:
    """Implementation of Compositor contract."""
    service = CompositeService(self.infra)
    return service.composite(layer_ids)


def _CompositorAgent__set_blend_mode(self, layer_id: str, mode: Any) -> Any:
    service = VisibilityService(self.infra)
    return service.set_blend_mode(layer_id, mode)


def _CompositorAgent__reorder_layer(self, layer_id: str, new_index: int) -> Any:
    service = VisibilityService(self.infra)
    return service.reorder_layer(layer_id, new_index)


def _CompositorAgent__flatten(self) -> Any:
    service = ComposeService(self.infra)
    return service.flatten_all()


def _CompositorAgent__compose_frame(
    self,
    states: List[RenderState],
    frame_data: FrameData,
    memory_limit_mb: int = 512,
    overlay_mode: OverlayMode = OverlayMode.CLEAN,
) -> ResultBox[FrameData, str]:
    """Compose a single frame."""
    guard = MemoryGuard(limit_mb=memory_limit_mb)
    guard.start()
    try:
        infra = self.infra
        if not infra:
            return Err("Infrastructure not wired.")

        # Port retrieval
        port = infra.get("compositor_port")
        image_processor = infra.get("image_processor")
        ui_renderer = infra.get("ui_renderer")

        # Core taxonomy entities
        world = infra.get("world")
        viewport_entity = infra.get("viewport")
        camera = infra.get("camera")
        controller = infra.get("animation_controller")

        # Layer service
        from ._10_services.layer_service import LayerRetrievalService

        layer_retrieval = LayerRetrievalService(infra)

        if not all([world, viewport_entity, camera, controller, port, image_processor]):
            return Err(
                "Missing required composition dependencies (World/Viewport/Camera/Controller/Ports)."
            )

        deps = infra.get("compositor_dependencies")
        mask_gen = (
            getattr(deps, "mask_generator_fn", None)
            if deps
            else infra.get("mask_generator_fn")
        )

        if overlay_mode == OverlayMode.NONE:
            composed_image = compose_viewport_frame(
                world=world,
                viewport=viewport_entity,
                camera=camera,
                controller=controller,
                layer_service=layer_retrieval,
                image_processor=image_processor,
                coordinate_mapper=infra.get("coordinate_mapper"),
                mask_generator_fn=mask_gen,
                apply_mask_fn=apply_mask_to_layer,
            )
        else:
            theme = (
                UITheme.default_dark()
                if overlay_mode == OverlayMode.DARK
                else UITheme.default_light()
            )
            hud = HUDOverlay(canvas_size=viewport_entity.resolution, theme=theme)

            composed_image = compose_viewport_frame(
                world=world,
                viewport=viewport_entity,
                camera=camera,
                controller=controller,
                layer_service=layer_retrieval,
                image_processor=image_processor,
                coordinate_mapper=infra.get("coordinate_mapper"),
                mask_generator_fn=mask_gen,
                apply_mask_fn=apply_mask_to_layer,
            )

            if hasattr(hud, "calculate_render_overlay"):
                active_layers = [
                    {"name": "Layer 1", "visible": True},
                    {"name": "Background", "visible": True, "locked": True},
                ]
                composed_image = hud.calculate_render_overlay(
                    composed_image,
                    image_processor,
                    ui_renderer=ui_renderer,
                    layers=active_layers,
                )

        frame_data = dataclasses.replace(frame_data, data=composed_image)
        return Ok(frame_data)
    except Exception as e:
        return Err(f"Compositing error: {str(e)}")
    finally:
        guard.stop()


def _CompositorAgent__compose_psd_content(self, *args, **kwargs) -> Any:
    """Proxy to the actual compose_psd_content logic."""
    from ._10_services.layer_service import LayerRetrievalService

    layer_service = LayerRetrievalService(self.infra)
    # We bridge any missing args from infra
    return compose_psd_content(
        *args,
        layer_service=layer_service,
        image_processor=self.infra["image_processor"],
        **kwargs,
    )


def _CompositorAgent__get_composition_pipeline(self) -> Any:
    """Export the composition pipeline."""
    return self.compose_frame


def CompositorAgent(*args, **kwargs) -> Compositor:
    """Factory compatibility wrapper replacing class `CompositorAgent`."""
    _obj = SimpleNamespace(_capability_name="CompositorAgent")

    setattr(_obj, "wire", MethodType(_CompositorAgent__wire, _obj))
    setattr(
        _obj, "composite_layers", MethodType(_CompositorAgent__composite_layers, _obj)
    )
    setattr(_obj, "set_blend_mode", MethodType(_CompositorAgent__set_blend_mode, _obj))
    setattr(_obj, "reorder_layer", MethodType(_CompositorAgent__reorder_layer, _obj))
    setattr(_obj, "flatten", MethodType(_CompositorAgent__flatten, _obj))
    setattr(_obj, "compose_frame", MethodType(_CompositorAgent__compose_frame, _obj))
    setattr(_obj, "composite_frame", MethodType(_CompositorAgent__compose_frame, _obj))
    setattr(
        _obj,
        "compose_psd_content",
        MethodType(_CompositorAgent__compose_psd_content, _obj),
    )
    setattr(
        _obj,
        "get_composition_pipeline",
        MethodType(_CompositorAgent__get_composition_pipeline, _obj),
    )
    setattr(_obj, "orchestrate", MethodType(_CompositorAgent__orchestrate, _obj))
    _CompositorAgent____init__(_obj, *args, **kwargs)
    return _obj
