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
from typing import Any, Dict, List, Type

from modules.shared.src.animator.taxonomy_animator_domain_vo import RenderState
from modules.shared.src.common.taxonomy_common_vo import ResultBox
from modules.shared.src.compositor.contract_compositor_protocol import Compositor
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import Err, Ok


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
        # Dependency references (injected via wire())
        self.viewport_composer: Type[Any] | None = None
        self.psd_content_composer: Type[Any] | None = None
        self._layer_service: Any = None

    def wire(
        self,
        infra: Any,
        capability_deps: Any = None,
        viewport_composer: Type[Any] | None = None,
        psd_content_composer: Type[Any] | None = None,
        layer_retrieval_service: Type[Any] | None = None,
    ) -> None:
        """Inject dependencies via DI container.

        All capability/infrastructure dependencies are injected here —
        the agent MUST NOT import them directly at module or method level.
        """
        self.infra = infra
        self.capability_deps = capability_deps

        # Inject worker classes (or fall back to capability_deps)
        self.viewport_composer = viewport_composer or getattr(capability_deps, "viewport_composer", None) if capability_deps else None
        self.psd_content_composer = psd_content_composer or getattr(capability_deps, "psd_content_composer", None) if capability_deps else None

        # Inject layer retrieval service (class) and instantiate it
        if layer_retrieval_service:
            self._layer_service = layer_retrieval_service()
        elif capability_deps:
            lrs_class = getattr(capability_deps, "layer_retrieval_service", None)
            if lrs_class:
                self._layer_service = lrs_class()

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
        overlay_mode: Any = None,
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

            # Layer service (injected via wire())
            layer_retrieval = self._layer_service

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
                composed_image = self.viewport_composer.compose_viewport_frame(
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
                composed_image = self.viewport_composer.compose_viewport_frame(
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
        layer_service = self._layer_service
        # We bridge any missing args from infra
        image_processor = self.infra["image_processor"] if isinstance(self.infra, dict) else getattr(self.infra, "image_processor", None)
        return self.psd_content_composer.compose_psd_content(
            *args,
            layer_service=layer_service,
            image_processor=image_processor,
            **kwargs,
        )

    def get_composition_pipeline(self) -> Any:
        """Export the composition pipeline."""
        return self.compose_frame
