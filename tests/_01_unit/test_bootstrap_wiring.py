"""
Module: test_bootstrap_wiring.py

Tujuan:
    Memvalidasi bahwa `create_capability_dependencies` memetakan adapter dari `InfrastructureContainer` ke `CapabilityDependencies` secara tepat.

Masalah:
    Wiring manual di bootstrap rawan kesalahan (adapter salah slot, typo field name) yang hanya terdeteksi saat runtime.

Solusi:
    Menggunakan `MagicMock(spec=InfrastructureContainer)` untuk memeriksa setiap property mapping secara eksplisit.
"""

import unittest
from unittest.mock import MagicMock

from src.bootstrap._00_foundation.capability_wiring import (
    CapabilityDependencies,
    create_capability_dependencies,
)
from src.bootstrap._00_foundation.infra_initializer import InfrastructureContainer


class TestBootstrapWiring(unittest.TestCase):
    """Test suite for bootstrap wiring."""

    def setUp(self):
        """Set up the test environment."""
        # Create a mock for the InfrastructureContainer
        self.mock_infra = MagicMock(spec=InfrastructureContainer)
        self.mock_infra.image_lib = MagicMock()
        self.mock_infra.array_math = MagicMock()
        self.mock_infra.psd_reader = MagicMock()
        self.mock_infra.video_port = MagicMock()
        self.mock_infra.logger_port = MagicMock()
        self.mock_infra.time_port = MagicMock()
        self.mock_infra.storage = MagicMock()
        self.mock_infra.system_monitor = MagicMock()

        # Mock services dictionary
        self.mock_infra.services = {
            "gpu_renderer": MagicMock(),
            "notifier": MagicMock(),
            "exr_export": MagicMock(),
        }

    def test_create_capability_dependencies_returns_correct_type(self):
        """
        Verify that create_capability_dependencies returns an instance of CapabilityDependencies.
        """
        # When
        deps = create_capability_dependencies(self.mock_infra)

        # Then
        self.assertIsInstance(deps, CapabilityDependencies)

    def test_capability_dependencies_are_wired_correctly(self):
        """
        Verify that the adapters and functions from the infra container are correctly
        assigned to the properties of the CapabilityDependencies instance.
        """
        # When
        deps = create_capability_dependencies(self.mock_infra)

        # Then
        # Check if external adapters are wired from the infra container
        self.assertEqual(deps.external_adapters.image_lib, self.mock_infra.image_lib)
        self.assertEqual(deps.external_adapters.array_math, self.mock_infra.array_math)
        self.assertEqual(deps.external_adapters.psd_reader, self.mock_infra.psd_reader)
        self.assertEqual(deps.external_adapters.video_port, self.mock_infra.video_port)
        self.assertEqual(deps.external_adapters.logger, self.mock_infra.logger_port)
        self.assertEqual(deps.external_adapters.time_port, self.mock_infra.time_port)
        self.assertEqual(deps.external_adapters.file_system, self.mock_infra.storage)
        self.assertEqual(
            deps.external_adapters.system_monitor, self.mock_infra.system_monitor
        )

        # Check services
        self.assertEqual(
            deps.external_adapters.gpu_renderer,
            self.mock_infra.services["gpu_renderer"],
        )
        self.assertEqual(
            deps.external_adapters.notifier, self.mock_infra.services["notifier"]
        )
        self.assertEqual(
            deps.external_adapters.exr_export, self.mock_infra.services["exr_export"]
        )

        # Check backends
        self.assertEqual(deps.cpu_backend, self.mock_infra.image_lib)
        self.assertEqual(deps.gpu_backend, self.mock_infra.services["gpu_renderer"])


if __name__ == "__main__":
    unittest.main()
