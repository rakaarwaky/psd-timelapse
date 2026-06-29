"""
SCENARIO: BRUSH MULTI-COORD
===========================

Tests coordination of multi-brush or multi-layer rendering simultaneously, ensuring no race
conditions or state leaks.

Manifest:
---------
SETUP & CONFIG:
- Worker: setup_test_env
  - Role: Initialize test environment.
  - Signature: `setup_test_env(test_case)`
- Config: SCENE_SETTINGS
  - Role: Complex scene definitions.

COMPONENTS:
- Factory: create_timeline_from_config
  - Role: Build timeline from configuration.
  - Signature: `create_timeline_from_config() -> TimelineEntity`
"""

from .data_config_scenes import SCENE_SETTINGS
from .factory_components import create_timeline_from_config
from .setup_brush_multi import setup_test_env

__all__ = [
    "SCENE_SETTINGS",
    "create_timeline_from_config",
    "setup_test_env",
]
