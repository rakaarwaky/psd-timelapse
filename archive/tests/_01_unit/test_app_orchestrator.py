"""
Module: test_app_orchestrator.py

Tujuan:
    Memverifikasi urutan startup dan shutdown AppOrchestrator serta kebenaran wiring capability director.

Masalah:
    AppOrchestrator mengorkestrasi banyak Director secara async; tanpa test eksplisit, urutan initialize, orchestrate, dan shutdown bisa salah.

Solusi:
    Menggunakan mock untuk InfrastructureContainer, ModeSelector, dan setiap Director; memverifikasi bahwa hanya Director yang diaktifkan yang di-orchestrate dan bahwa shutdown memanggil semua Director.
"""

import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from src.bootstrap._00_foundation.app_orchestrator import AppOrchestrator
from src.bootstrap._02_production._03_modes.mode_selector import ExecutionMode


class TestAppOrchestrator(unittest.TestCase):
    """Test suite for the AppOrchestrator."""

    @patch(
        "src.bootstrap._00_foundation.app_orchestrator.initialize_infrastructure",
        new_callable=AsyncMock,
    )
    @patch(
        "src.bootstrap._00_foundation.app_orchestrator.shutdown_infrastructure",
        new_callable=AsyncMock,
    )
    @patch(
        "src.bootstrap._00_foundation.app_orchestrator.create_capability_dependencies"
    )
    @patch("src.infrastructure._01_platform._01_config.Config_Loader.config")
    @patch("src.bootstrap._02_production._03_modes.mode_selector.mode_selector")
    @patch("src.infrastructure._01_platform._02_observability.Logger_Structured.logger")
    @patch(
        "src.infrastructure._01_platform._02_observability.Logger_Structured.LogEvent"
    )
    def test_startup_and_shutdown_sequence(
        self,
        mock_log_event,
        mock_logger_instance,
        mock_mode_selector_instance,
        mock_config_instance,
        mock_create_deps,
        mock_shutdown_infra,
        mock_init_infra,
    ):
        """
        Verify the complete startup and shutdown sequence, including dependency wiring and capability orchestration.
        """
        # --- Arrange ---
        # Mock infrastructure
        mock_infra_instance = MagicMock()
        mock_init_infra.return_value = mock_infra_instance

        # Mock dependencies
        mock_deps_instance = MagicMock()
        mock_create_deps.return_value = mock_deps_instance

        # Mock mode selector
        mock_mode_selector_instance.mode = ExecutionMode.DEVELOPMENT
        mock_mode_selector_instance.get_enabled_capabilities.return_value = [
            "system",
            "scripting",
        ]

        # Mock capability agents
        mock_system_agent = MagicMock()
        mock_system_agent.orchestrate = AsyncMock(
            return_value={"system": "system_capability"}
        )
        mock_system_agent.shutdown = AsyncMock()
        mock_scripting_agent = MagicMock()
        mock_scripting_agent.orchestrate = AsyncMock(
            return_value={"scripting": "scripting_capability"}
        )
        mock_scripting_agent.shutdown = AsyncMock()

        # Patch the agent imports to return our mocks
        agent_patch = {
            "SystemAgent": MagicMock(return_value=mock_system_agent),
            "ScriptingAgent": MagicMock(return_value=mock_scripting_agent),
            "AnimatorAgent": MagicMock(),
            "CompositorAgent": MagicMock(),
            "RenderingAgent": MagicMock(),
        }

        orchestrator = AppOrchestrator(
            config=mock_config_instance,
            mode_selector=mock_mode_selector_instance,
            logger=mock_logger_instance,
        )
        mock_logger_instance.info.reset_mock()  # Reset mock calls after init
        mock_logger_instance.error.reset_mock()  # Reset mock calls after init

        async def run_test():
            with patch.dict(
                "src.bootstrap._00_foundation.app_orchestrator.__dict__",
                agent_patch,
                clear=False,
            ):
                # Startup
                await orchestrator.startup()

                # --- Assert Startup ---
                mock_config_instance.validate_or_die.assert_called_once()
                mock_init_infra.assert_awaited_once()
                mock_create_deps.assert_called_once_with(mock_infra_instance)

                # Verify that only enabled agents were orchestrated
                mock_system_agent.orchestrate.assert_awaited_once_with(
                    mock_infra_instance, capability_deps=mock_deps_instance
                )
                mock_scripting_agent.orchestrate.assert_awaited_once_with(
                    mock_infra_instance, capability_deps=mock_deps_instance
                )
                agent_patch["AnimatorAgent"]().orchestrate.assert_not_called()

                self.assertEqual(orchestrator.infra, mock_infra_instance)
                self.assertIn("system", orchestrator.capabilities)
                self.assertIn("scripting", orchestrator.capabilities)

                # Shutdown
                await orchestrator.shutdown()

                # --- Assert Shutdown ---
                mock_system_agent.shutdown.assert_awaited_once()
                mock_scripting_agent.shutdown.assert_awaited_once()
                mock_shutdown_infra.assert_awaited_once_with(mock_infra_instance)

        asyncio.run(run_test())

    def test_get_capability(self):
        """
        Verify that get_capability correctly retrieves initialized capabilities.
        """
        # Arrange
        orchestrator = AppOrchestrator(
            config=MagicMock(), mode_selector=MagicMock(), logger=MagicMock()
        )
        mock_scripting_agent = MagicMock()
        mock_scripting_agent.__class__.__name__ = "ScriptingAgent"
        orchestrator.capabilities = {
            "system": {
                "protocols": {
                    "agent": MagicMock(__class__=MagicMock(__name__="SystemAgent"))
                }
            },
            "scripting_group": {"agent": mock_scripting_agent},
        }

        # Act & Assert
        self.assertIsNotNone(orchestrator.get_capability("system"))
        self.assertEqual(
            orchestrator.get_capability("scripting_agent"), mock_scripting_agent
        )
        self.assertIsNone(orchestrator.get_capability("non_existent"))


if __name__ == "__main__":
    unittest.main()
