"""
Purpose: CLI command entry point for system operations — handles user interaction and delegates to system orchestrator.
"""

from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.common.taxonomy_common_vo import (
    MessageVO, SourceVO, ConfigKeyVO, ConfigDataVO,
)


class SystemCommand:
    """CLI command handler for system operations.

    Frontend layer — handles user interaction and terminal output.
    Delegates all logic to the system orchestrator via aggregate contract.
    """

    def __init__(self, orchestrator: SystemAggregate):
        self._orchestrator = orchestrator

    def run_config_get(self, key: str, default: str = "") -> None:
        """Get a config value by key."""
        try:
            value = self._orchestrator.get_config(ConfigKeyVO(value=key), default)
            print(f"  {key} = {value}")
        except Exception as e:
            print(f"Error: {e}")

    def run_config_load(self) -> None:
        """Load and display all config."""
        print("Loading configuration...")
        try:
            config = self._orchestrator.load_config()
            data = config.data or {}
            if data:
                for key, value in data.items():
                    print(f"  {key} = {value}")
            else:
                print("  (empty config)")
            print("Config loaded.")
        except Exception as e:
            print(f"Error: {e}")

    def run_config_save(self, key: str, value: str) -> None:
        """Save a config value."""
        print(f"Saving config: {key} = {value}")
        try:
            self._orchestrator.save_config(ConfigDataVO(data={key: value}))
            print("Config saved.")
        except Exception as e:
            print(f"Error: {e}")

    def run_status(self) -> None:
        """Check system health."""
        print("Checking system health...")
        try:
            result = self._orchestrator.health_check()
            status = "healthy" if result.value else "unhealthy"
            print(f"  Status: {status}")
        except Exception as e:
            print(f"Error: {e}")

    def run_jobs(self) -> None:
        """Display job queue stats."""
        print("Job queue stats:")
        try:
            stats = self._orchestrator.get_job_stats()
            pending = self._orchestrator.get_pending_count()
            print(f"  Pending: {pending}")
            data = stats.data or {}
            for key, value in data.items():
                print(f"  {key} = {value}")
        except Exception as e:
            print(f"Error: {e}")
