"""
SCENARIO: DRAG AND DROP
=======================

Tests Drag & Drop interaction in timeline/editor. Ensures visual feedback (ghosting, snapping)
is rendered correctly.

Manifest:
---------
SETUP:
- Worker: setup_drag_test
  - Role: Initialize I/O setup for visual tests.
  - Signature: `setup_drag_test(test_case)`

ACTIONS:
- Worker: execute_drag_sequence
  - Role: Orchestrator simulating drag events.
  - Signature: `execute_drag_sequence(helper)`
- Worker: run_render_loop
  - Role: Render loop workflow for interactive tests.
  - Signature: `run_render_loop(frames, fps, context, save_callback)`
"""

from .action_drag_execution import execute_drag_sequence
from .service_render_workflow import run_render_loop
from .setup_drag_and_drop import setup_drag_test

__all__ = [
    "execute_drag_sequence",
    "run_render_loop",
    "setup_drag_test",
]
