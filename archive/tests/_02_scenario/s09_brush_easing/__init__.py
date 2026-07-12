"""
SCENARIO: BRUSH EASING
======================

Ensures smooth interpolation of brush parameters (size, opacity, flow) between control points
to prevent unnatural "popping".

Manifest:
---------
SETUP & CONFIG:
- Worker: setup_easing_test_env
  - Role: Initialize test environment with DirectorEngine and adapters.
  - Signature: `setup_easing_test_env(test_case)`
- Config: ACTIONS_CONFIG
  - Role: Configuration data for easing actions.
- Config: LAYERS_CONFIG
  - Role: Configuration data for layer setup.

COMPONENTS:
- Factory: create_easing_timeline
  - Role: Create timeline with actions for all easing types.
  - Signature: `create_easing_timeline() -> TimelineEntity`
"""

from .data_easing_config import ACTIONS_CONFIG, LAYERS_CONFIG
from .factory_components import create_easing_timeline
from .setup_brush_easing import setup_easing_test_env

__all__ = [
    "ACTIONS_CONFIG",
    "LAYERS_CONFIG",
    "create_easing_timeline",
    "setup_easing_test_env",
]
