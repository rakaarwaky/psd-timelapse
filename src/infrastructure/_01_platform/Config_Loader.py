"""
Module: Config_Loader.py

Tujuan:
    Singleton untuk memuat, memvalidasi, dan menyediakan akses ke konfigurasi aplikasi.

Masalah:
    Kebutuhan akan mekanisme terpusat untuk membaca variabel environment dengan validasi tipe data yang ketat.

Solusi:
    Implementasi ConfigLoader yang menggunakan PlatformConfig untuk validasi dan menyediakan metode get/update yang aman.
"""
import logging
from typing import Any, Dict, Optional

from pydantic import ValidationError, SecretStr

from .Config_Settings import PlatformConfig

logger = logging.getLogger(__name__)


class ConfigLoader:
    """
    Singleton Config Loader (The Cockpit).
    Handles loading, validation, and runtime updates of configuration.
    """

    _instance = None
    _config: Optional[PlatformConfig] = None
    _validation_error: Optional[ValidationError] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigLoader, cls).__new__(cls)
            cls._instance._load_and_validate()
        return cls._instance

    def _load_and_validate(self):
        try:
            self._config = PlatformConfig()
            print("✅ Config loaded and validated successfully")
        except ValidationError as e:
            # Store error for later handling (Superpower Messaging)
            self._validation_error = e
            # Do NOT raise here to allow Orchestrator to handle it gracefully
        except Exception as e:
            print(f"❌ Unexpected config error: {e}")
            raise

    def validate_or_die(self):
        """
        Check for validation errors and exit gracefully with Superpower Message if found.
        """
        if self._validation_error:
            self._print_superpower_error(self._validation_error)
            import sys
            sys.exit(1)
            
    def _print_superpower_error(self, e: ValidationError):
        """Print a beautiful, actionable error message."""
        from rich.console import Console
        from rich.panel import Panel
        from rich.markdown import Markdown
        
        console = Console()
        
        error_md = ""
        for err in e.errors():
            loc = " -> ".join(str(l) for l in err['loc'])
            msg = err['msg']
            error_md += f"* **{loc}**: {msg}\n"
            
        panel = Panel(
            Markdown(f"# 🛑 Configuration Error\n\nThe application cannot start because the configuration is invalid.\n\n{error_md}\n\n**Action Required:**\nCheck your `.env` file or environment variables."),
            title="[bold red]System Halt[/bold red]",
            border_style="red"
        )
        console.print(panel)

    def get(self, key: str, default: Any = None) -> Any:
        """Get config value by key"""
        if self._config is None:
            raise RuntimeError("Config not loaded")

        if not hasattr(self._config, key):
            if default is not None:
                return default
            raise KeyError(f"Config key '{key}' not found")

        val = getattr(self._config, key)
        if isinstance(val, SecretStr):
            return val.get_secret_value()
        return val

    def get_all(self) -> Dict[str, Any]:
        """Get all config as dict"""
        if self._config is None:
            return {}
        return self._config.model_dump()

    def update(self, key: str, value: Any) -> None:
        """
        Update config at runtime (Restricted).
        Only allows specific keys to be updated.
        """
        RUNTIME_CONFIGURABLE = ["LOG_LEVEL"]

        if key not in RUNTIME_CONFIGURABLE:
            raise ValueError(f"Config key '{key}' cannot be updated at runtime")

        if self._config:
            # Validate input types using Pydantic optionality or manual check
            # For simplicity in this demo, strict update
            setattr(self._config, key, value)
            print(f"🔄 Config updated: {key}={value}")


# Global Instance
config = ConfigLoader()
