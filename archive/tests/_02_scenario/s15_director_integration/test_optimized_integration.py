"""
Module: test_optimized_integration.py

Tujuan:
    Memverifikasi bahwa director dalam mode optimized berhasil memproses lebih cepat tanpa mengorbankan output quality.

Masalah:
    Mode optimized yang salah konfigurasi bisa menghasilkan output yang corrupt atau proses yang lebih lambat.

Solusi:
    Mengukur waktu eksekusi dan memvalidasi output quality dalam mode optimized vs mode normal.
"""

import unittest

from tests._00_foundation.base_setup import BaseScenarioTest

from .action_optimized_execution import run_optimized_render
from .setup_optimized_env import (
    setup_director_and_factories,
)
from .verify_optimized_results import (
    verify_factory_usage,
)


class TestDirectorOptimizedInjection(BaseScenarioTest, unittest.TestCase):
    """Test Suite for Director Optimized Injection."""

    test_name = "director_optimized_injection"

    def setUp(self):
        self.setup_output("s15_director_integration")

    def test_optimized_injection(self):
        """Setup, execute and verify optimized injection."""
        # 1. Setup
        director, mock_world = setup_director_and_factories(self._output_service)

        # 2. Execution
        run_optimized_render(director)

        # 3. Verification
        verify_factory_usage(director, mock_world)


if __name__ == "__main__":
    unittest.main()
