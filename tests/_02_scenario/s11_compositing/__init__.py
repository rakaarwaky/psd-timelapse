"""
SCENARIO: COMPOSITING
=====================

Tests the "Compositing" process: PSD Layers + Animation + Cursor. Ensure valid layer order
(Z-index), blending modes, and cursor overlay on UI.

Manifest:
---------
SETUP & LOADERS:
- Worker: setup_compositing_env
  - Role: Initialize test environment.
  - Signature: `setup_compositing_env(test_case)`
- Worker: load_psd_and_validate_layers
  - Role: Load PSD and validate structure.
  - Signature: `load_psd_and_validate_layers(psd_path, fail_callback) -> (World, list[Layer])`

COMPONENTS & FACTORIES:
- Factory: build_compositing_timeline
  - Role: Build timeline from layers.
  - Signature: `build_compositing_timeline(layers) -> TimelineEntity`
- Factory: create_renderer_components
  - Role: Create all renderer subsystems.
  - Signature: `create_renderer_components(world, layers) -> (Compositor, CursorRenderer,
    UiRenderer, PipelineManager)`
- Class: SimpleCursorState
  - Role: State management for cursor simulation.
  - Signature: `SimpleCursorState(position)`

ACTIONS:
- Worker: run_compositor_loop
  - Role: Execute frame generation loop.
  - Signature: `run_compositor_loop(total_frames, fps, timeline, anim_controller, world, ...)`
"""

from .action_run_compositor import run_compositor_loop
from .domain_cursor_state import SimpleCursorState
from .factory_renderer_components import create_renderer_components
from .factory_timeline import build_compositing_timeline
from .service_psd_loader import load_psd_and_validate_layers
from .setup_compositing import setup_compositing_env

__all__ = [
    "SimpleCursorState",
    "build_compositing_timeline",
    "create_renderer_components",
    "load_psd_and_validate_layers",
    "run_compositor_loop",
    "setup_compositing_env",
]
