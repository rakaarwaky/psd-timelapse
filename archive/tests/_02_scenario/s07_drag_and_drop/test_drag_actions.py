"""
Module: test_drag_actions.py

Tujuan:
    Memverifikasi bahwa drag-and-drop layer menghasilkan timeline reordering yang benar dan animasi yang smooth.

Masalah:
    Drag-and-drop adalah UX feature kritis; bug di layer reordering langsung terasa oleh user saat preview.

Solusi:
    Mensimulasikan drag sequence dan memvalidasi bahwa timeline.actions setelah drag memiliki urutan yang benar.
"""

import sys
import unittest
from pathlib import Path

from tests._00_foundation.base_setup import BaseScenarioTest

# Constants

# Ensure path if running directly
if __name__ == "__main__":
    file_path = Path(__file__).resolve()
    project_root = file_path.parents[4]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from .action_drag_execution import execute_drag_sequence
from .setup_drag_and_drop import setup_drag_test


class TestDragActions(BaseScenarioTest):
    """Drag and Drop Animation Test."""

    def setUp(self):
        self.setup_output(project_id="s07_drag_and_drop")
        self.output_dir = self._output_path.project_root
        setup_drag_test(self)

    def tearDown(self):
        if hasattr(self, "helper"):
            self.helper.finalize()
        super().tearDown()

    def test_drag_sequence(self):
        execute_drag_sequence(self.helper)


if __name__ == "__main__":
    unittest.main()
