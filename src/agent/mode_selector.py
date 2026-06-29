"""
Module: mode_selector.py

Tujuan:
    Selector mode operasional aplikasi (Prod, Dev, Test).

Masalah:
    Aplikasi harus berperilaku berbeda (misal: logging level, database target) berdasarkan lingkungannya dijalankan.

Solusi:
    Membaca variabel lingkungan dan menyediakan flag konfigurasi yang menentukan fitur mana yang diaktifkan.
"""
from enum import Enum
from typing import List, Set
from src.infrastructure._01_platform._01_config.Config_Loader import config

class ExecutionMode(str, Enum):
    """
    Standardizes how the application starts up and which components it loads.
    """
    STANDALONE = "standalone"    # Full UI/API + Worker (Default)
    API_ONLY = "api"             # Just web server (Orchestrates other workers)
    WORKER_ONLY = "worker"       # Just rendering engine (Headless)
    DEVELOPMENT = "dev"          # Verbose, localized, mockable

class ModeSelector:
    """
    Strategic controller to decide which Capability Directors to enable
    based on the current execution mode.
    """
    def __init__(self, mode: str = "standalone"):
        self.mode = ExecutionMode(mode.lower())

    def get_enabled_capabilities(self) -> List[str]:
        """
        Filters out capabilities that are not needed for the current mode.
        """
        # All capabilities defined in AppOrchestrator
        # ["system", "scripting", "animator", "compositor", "rendering"]
        
        if self.mode == ExecutionMode.WORKER_ONLY:
            # Worker doesn't need API surface, but needs everything for rendering
            return ["system", "scripting", "animator", "compositor", "rendering"]
            
        elif self.mode == ExecutionMode.API_ONLY:
            # API only needs system (for health) and networking, but might not need rendering engine
            return ["system"] # Just system and rely on message bus to talk to workers
            
        return ["system", "scripting", "animator", "compositor", "rendering"]

    def should_start_api(self) -> bool:
        """Decides if the FastAPI/Uvicorn server should be launched."""
        return self.mode in [ExecutionMode.STANDALONE, ExecutionMode.API_ONLY]

    @classmethod
    def from_config(cls) -> "ModeSelector":
        """Factory method to load mode from environment."""
        # Use existing config, default to standalone if not set
        mode_str = config.get("APP_MODE", "standalone")
        return cls(mode=mode_str)

# Global Mode Selector
mode_selector = ModeSelector.from_config()
