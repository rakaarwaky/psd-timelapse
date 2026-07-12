"""
Module: test_e2e_execution.py

Tujuan:
    Memverifikasi bahwa seluruh pipeline dari PSD input hingga MP4 output berjalan end-to-end tanpa error.

Masalah:
    Pipeline end-to-end melibatkan semua komponen; kegagalan integrasi sering hanya terdeteksi saat full pipeline dijalankan.

Solusi:
    Menjalankan full pipeline dengan input PSD test dan memvalidasi bahwa output MP4 file valid dan dapat diputar.
"""

import unittest

from tests._00_foundation.base_setup import (
    BaseScenarioTest,
    print_test_header,
)

from .action_execute_e2e_render import execute_e2e_pipeline
from .data_e2e_constants import (
    E2E_RENDER_CONFIG,
    TEST_HEADER_MSG,
    TEST_NAME,
    TEST_PROJECT_ID,
)
from .verify_e2e_results import verify_execution_results


class TestE2EExecution(BaseScenarioTest, unittest.TestCase):
    """E2E Integration Test: Complete render pipeline using DirectorEngine."""

    test_name = TEST_NAME

    def setUp(self):
        super().setUp()
        print_test_header(TEST_HEADER_MSG)
        self.setup_output(TEST_PROJECT_ID)

    def test_e2e_execution(self):
        """Execute the full pipeline via DirectorEngine."""
        # ACTION
        director, output_path = execute_e2e_pipeline(
            self._output_service,
            E2E_RENDER_CONFIG,
        )

        # VERIFY
        verify_execution_results(self, director, output_path)


if __name__ == "__main__":
    unittest.main()
