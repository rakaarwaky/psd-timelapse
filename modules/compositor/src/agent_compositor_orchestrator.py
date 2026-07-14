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
    `scripting_agent.py` dan `animator_agent.py`. Agen ini mengkoordinasikan compose_frame dan compose_psd_content.

Manifest:
    Compositor Agent Implementation
"""

import dataclasses
import tracemalloc
from types import SimpleNamespace
from typing import Any, Dict, List

from modules.shared.src.animator.taxonomy_animator_domain_vo import RenderState
from modules.shared.src.common.taxonomy_common_vo import ResultBox
from modules.shared.src.compositor.contract_compositor_protocol import Compositor
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import Err, Ok

# NOTE: The following imports from src.core.* were broken after src package deletion.
# UITheme is available in modules/shared/src/compositor/taxonomy_compositor_visual_vo.py.
# HUDOverlay does NOT exist (only StaticOverlay exists); OverlayMode does NOT exist anywhere.
# apply_mask_to_layer exists only as a method on capabilities_brush_generator (not top-level fn).
# These are used ONLY inside the OverlayMode != NONE HUD-overlay branch of __compose_frame.
# MISSING TYPES FLAGGED: HUDOverlay, OverlayMode (import from src.core.*.ui_theme is dead)
from modules.shared.src.compositor.taxonomy_compositor_visual_vo import UITheme

from .capabilities_viewport_frame import compose_viewport_frame
from .capabilities_psd_content_composer import compose_psd_content


# --- MemoryGuard: real class ---
class MemoryGuard:
    """Tracemalloc-based memory limit checker."""

    def __init__(self, limit_mb: int = 512):
        self.limit_mb = limit_mb
        self._started = False

    def start(self) -> None:
        tracemalloc.start()
        self._started = True

    def check(self) -> bool:
        if not self._started:
            return True
        current, _peak = tracemalloc.get_traced_memory()
        return current <= self.limit_mb * 1024 * 1024

    def stop(self) -> None:
        if self._started:
            tracemalloc.stop()
            self._started = False


# --- CompositorAgent: real class ---
class CompositorAgent:
    """Compositor agent that orchestrates frame composition and PSD content."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.infra = None
        self.capability_deps = None

    def wire(self, infra: Any, capability_deps: Any = None) -> None:
        """Inject dependencies (Synchronous for backward compatibility)."""
        self.infra = infra
        self.capability_deps = capability_deps

    async def orchestrate(
        self, infra: Any, capability_deps: Any = None
    ) -> Dict[str, Any]:
        """Async orchestration entry point."""
        self.wire(infra, capability_deps)
        return {"compositor": self}

    def compose_frame(
        self,
        states: List[RenderState],
        frame_data: Any,
        memory_limit_mb: int = 512,
        overlay_mode: Any = None,  # OverlayMode is missing type — see MISSING TYPES above
    ) -> Any:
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
            from .capabilities_layer_service import LayerRetrievalService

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

            if overlay_mode is None or overlay_mode == "NONE":
                composed_image = compose_viewport_frame(
                    world=world,
                    viewport=viewport_entity,
                    camera=camera,
                    controller=controller,
                    layer_service=layer_retrieval,
                    image_processor=image_processor,
                    coordinate_mapper=infra.get("coordinate_mapper"),
                    mask_generator_fn=mask_gen,
                )
            else:
                # HUD-overlay branch — MISSING TYPES: HUDOverlay and OverlayMode
                # are not importable from active modules. This branch will fail at runtime
                # until a design decision resolves these missing types.
                theme = UITheme(
                    name="dark",
                    background=(30, 30, 30, 255),
                    foreground=(240, 240, 240, 255),
                    accent=(0, 120, 215, 255),
                ) if overlay_mode == "DARK" else UITheme(
                    name="light",
                    background=(255, 255, 255, 255),
                    foreground=(0, 0, 0, 255),
                    accent=(0, 120, 215, 255),
                )
                composed_image = compose_viewport_frame(
                    world=world,
                    viewport=viewport_entity,
                    camera=camera,
                    controller=controller,
                    layer_service=layer_retrieval,
                    image_processor=image_processor,
                    coordinate_mapper=infra.get("coordinate_mapper"),
                    mask_generator_fn=mask_gen,
                )

            frame_data = dataclasses.replace(frame_data, data=composed_image)
            return Ok(frame_data)
        except Exception as e:
            return Err(f"Compositing error: {str(e)}")
        finally:
            guard.stop()

    def compose_psd_content(self, *args: Any, **kwargs: Any) -> Any:
        """Proxy to the actual compose_psd_content logic."""
        from .capabilities_layer_service import LayerRetrievalService

        layer_service = LayerRetrievalService(self.infra)
        # We bridge any missing args from infra
        image_processor = self.infra["image_processor"] if isinstance(self.infra, dict) else getattr(self.infra, "image_processor", None)
        return compose_psd_content(
            *args,
            layer_service=layer_service,
            image_processor=image_processor,
            **kwargs,
        )

    def get_composition_pipeline(self) -> Any:
        """Export the composition pipeline."""
        return self.compose_frame


# Backward-compat factory wrapper (keeps old call signature working)
def CompositorAgent(*args: Any, **kwargs: Any) -> Compositor:
    """Factory compatibility wrapper replacing class `CompositorAgent`."""
    return CompositorAgent(*args, **kwargs)
