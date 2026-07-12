"""
SCENARIO: LAYER RENDER
======================

Validates "Smart Render" logic: per-layer rendering with caching strategy. Ensures visual
correctness and efficiency (cache hits/misses).

Manifest:
---------
SETUP & MOCKS:
- Worker: setup_layer_render_env
  - Role: Initialize test environment boundaries.
  - Signature: `setup_layer_render_env(test_instance)`
- Worker: create_mock_layers
  - Role: Create mock layer hierarchy.
  - Signature: `create_mock_layers(width, height) -> list[Layer]`

PIPELINE & ACTIONS:
- Factory: create_smart_pipeline
  - Role: Create render pipeline with caching enabled.
  - Signature: `create_smart_pipeline(width, height, output_dir, output_path_obj) -> Pipeline`
- Worker: execute_render_loop
  - Role: Execute per-layer render sequence.
  - Signature: `execute_render_loop(pipeline, timeline, layers, total_frames) -> list[Manifest]`

VERIFICATION:
- Worker: verify_manifests_and_frames
  - Role: Audit manifests and output frames.
  - Signature: `verify_manifests_and_frames(test_case, manifests)`
"""

from .action_smart_render import execute_render_loop
from .data_smart_render_mock import load_real_layers_from_psd, mock_get_image
from .factory_smart_pipeline import create_smart_pipeline
from .setup_layer_render import setup_layer_render_env
from .verify_smart_render_output import verify_manifests_and_frames

__all__ = [
    "load_real_layers_from_psd",
    "create_smart_pipeline",
    "execute_render_loop",
    "mock_get_image",
    "setup_layer_render_env",
    "verify_manifests_and_frames",
]
