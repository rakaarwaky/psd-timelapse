"""
Module: capability_wiring.py

Tujuan:
    Menghubungkan (wiring) layer Infrastructure ke layer Core Capability.

Masalah:
    Layer Core tidak boleh mengetahui detail implementasi Infrastructure (Hexagonal Architecture), namun tetap membutuhkan akses ke port teknis.

Solusi:
    Mentransformasikan adapter infrastruktur menjadi dependensi formal yang disuntikkan ke dalam director capability masing-masing.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.core._01_taxonomy._01_value_objects._02_visual.static_overlay import StaticHUD

# Additional extracted dependencies required by Scripting and Rendering capabilities
from src.core._02_capabilities._01_scripting._02_planning.create_timeline import (
    create_timeline,
)
from src.core._02_capabilities._02_animator._02_motion.generate_brush_path import (
    generate_brush_path,
)

# 1. Foreign Minister Imports (Orchestrators/Factories from Capabilities)
from src.core._02_capabilities._02_animator._03_generators.create_animator import (
    create_animator,
)
from src.core._02_capabilities._02_animator._03_generators.create_brush_tool_for_layer import (
    create_brush_tool_for_layer,
)
from src.core._02_capabilities._02_animator._03_generators.generate_reveal_mask import (
    generate_reveal_mask,
)
from src.core._02_capabilities._02_animator._03_generators.iterate_layer_states import (
    iterate_layer_states,
)
from src.core._02_capabilities._03_compositor._06_cursor.create_brush_cursor_drawer import (
    create_brush_cursor_drawer,
)
from src.core._02_capabilities._03_compositor._09_compose.compose_from_render_states import (
    compose_from_render_states,
)
from src.core._02_capabilities._03_compositor._09_compose.compositor_module import (
    FrameCompositor,
)
from src.core._02_capabilities._03_compositor._09_compose.create_frame_compositor import (
    create_frame_compositor,
)
from src.core._02_capabilities._03_compositor._10_services.layer_service import (
    LayerRetrievalService as LayerService,
)
from src.core._02_capabilities._03_compositor._10_services.ui_helper import (
    build_ui_layer_list,
)
from src.core._02_capabilities._04_rendering._04_pipelines.pipeline_manager_module import (
    PipelineManager,
)
from src.core._02_capabilities._04_rendering._05_logic.execute_cpu_render import (
    execute_cpu_render,
)
from src.core._02_capabilities._04_rendering._05_logic.execute_gpu_render import (
    execute_gpu_render,
)
from src.core._02_capabilities._04_rendering._07_services.cursor_overlay_module import (
    create_cursor_overlay,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Composition import (
    PillowCompositionAdapter,
)

# Infrastructure Adapters required by directors directly
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Cursor import (
    PillowCursorAdapter,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Image import (
    Adapter_Pillow_Image,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._04_rendering._05_logic.layer_state_iteration import (
        IterateLayerStatesFunction,
    )

from src.bootstrap._00_foundation.infra_initializer import InfrastructureContainer
from src.bootstrap._02_production._01_governance.audit_logger import audit_logger
from src.core._01_taxonomy._05_contracts._03_adapters.adapter_registry import (
    ExternalAdapters,
)

# Type aliases
AnimationControllerFactory = Any
MaskGeneratorFunction = Any
BrushToolFactoryFunction = Any
PathGeneratorFunction = Any
CompositorFactory = Any
BrushCursorDrawerFactory = Any


class CapabilityDependencies:
    """
    Container for all inter-capability tools (The Workforce).
    Created by the Minister of Manpower and injected into capability directors.
    """

    def __init__(self, external_adapters: ExternalAdapters | None = None):
        # Audit log injection
        audit_logger.log(
            action="WIRING_INJECTION",
            actor="Bootstrap",
            resource="CapabilityDependencies",
            metadata={
                "adapter_count": len(vars(external_adapters))
                if external_adapters
                else 0
            },
        )

        # External Adapters (Ports for Infrastructure)
        self.external_adapters = external_adapters

        # Animator toolset
        self.animator_factory: AnimationControllerFactory = create_animator
        self.iterate_layer_states_fn: IterateLayerStatesFunction = iterate_layer_states
        self.generate_reveal_mask: MaskGeneratorFunction = generate_reveal_mask
        self.create_brush_tool_for_layer: BrushToolFactoryFunction = (
            create_brush_tool_for_layer
        )
        self.generate_brush_path: PathGeneratorFunction = generate_brush_path

        # Compositor toolset
        from src.core._01_taxonomy._01_value_objects._12_compositor.compositor_dependencies import (
            CompositorDependencies,
        )

        # Pack dependencies for the compositor
        compositor_deps = CompositorDependencies(
            mask_generator_fn=self.generate_reveal_mask,
            brush_tool_factory_fn=self.create_brush_tool_for_layer,
            path_generator_fn=self.generate_brush_path,
            image_processor=Adapter_Pillow_Image(),
        )

        self.compositor_factory: CompositorFactory = lambda world, viewport: (
            create_frame_compositor(world, viewport, dependencies=compositor_deps)
        )
        self.create_brush_cursor_drawer: BrushCursorDrawerFactory = (
            create_brush_cursor_drawer
        )
        self.FrameCompositor = FrameCompositor
        self.StaticHUD = StaticHUD

        # Cross-capability function injection
        self.create_timeline_fn = create_timeline
        self.execute_cpu_render_fn = execute_cpu_render
        self.execute_gpu_render_fn = execute_gpu_render
        self.compose_from_render_states_fn = compose_from_render_states
        self.pipeline_manager_factory = PipelineManager
        self.cursor_overlay_factory = create_cursor_overlay
        self.build_ui_layer_list_fn = build_ui_layer_list
        self.layer_service_factory = LayerService

        # Additional graphic backends & adapters
        self.cpu_backend = (
            self.external_adapters.image_lib if self.external_adapters else None
        )
        self.gpu_backend = (
            self.external_adapters.gpu_renderer if self.external_adapters else None
        )
        self.cursor_overlay_adapter = PillowCursorAdapter()
        self.layer_compositor_adapter = PillowCompositionAdapter()


def create_capability_dependencies(
    infra: InfrastructureContainer,
) -> CapabilityDependencies:
    """
    Orchestrate the workforce: Map infrastructure to capability needs.
    """
    # Create Adapter Registry (The Interface between Infra and Workforce)
    external_adapters = ExternalAdapters(
        image_lib=infra.image_lib,
        array_math=infra.array_math,
        psd_reader=infra.psd_reader,
        video_port=infra.video_port,
        gpu_renderer=infra.services.get("gpu_renderer"),
        logger=infra.logger_port,
        notifier=infra.services.get("notifier"),
        time_port=infra.time_port,
        file_system=infra.storage,
        exr_export=infra.services.get("exr_export"),
        system_monitor=infra.system_monitor,
    )

    return CapabilityDependencies(external_adapters=external_adapters)


__all__ = [
    "CapabilityDependencies",
    "create_capability_dependencies",
]
