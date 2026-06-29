"""
Module: test_media_path_integration.py

Tujuan:
    Memverifikasi bahwa director pipeline berhasil menghasilkan output di path yang dikonfigurasi melalui MediaOutputPath.

Masalah:
    Path resolution yang salah menyebabkan output file tidak ditemukan oleh consumer downstream.

Solusi:
    Menjalankan pipeline dengan media path terkonfigurasi dan memvalidasi bahwa file output ada di lokasi yang benar.
"""

import unittest

from tests._00_foundation.base_setup import BaseScenarioTest

from .action_media_path_execution import (
    execute_director_run,
)
from .setup_media_path_env import (
    setup_director_with_mocks,
)
from .verify_media_path_results import (
    verify_media_path_integration,
)


class TestDirectorMediaPathOps(BaseScenarioTest, unittest.TestCase):
    """Test Suite for Director Media Path Integration."""

    test_name = "media_path_ops"

    def setUp(self):
        self.setup_output("s15_director_integration")

    def test_integration_flow(self):
        """Orchestrate setup, execution, and verification."""
        # 1. Setup
        director = setup_director_with_mocks(self._output_service)

        # 2. Execution
        strategy_mock = execute_director_run(director)

        # 3. Verification
        verify_media_path_integration(self, director, strategy_mock)


if __name__ == "__main__":
    unittest.main()
