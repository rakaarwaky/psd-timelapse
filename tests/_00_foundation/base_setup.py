"""
Module: base_setup.py

Tujuan:
    Menyediakan base class dan mixin untuk setup/teardown standar di semua test class dalam suite ini.

Masalah:
    Test class yang mendefinisikan setup sendiri tanpa inherit dari base menyebabkan duplikasi dan inkonsistensi teardown.

Solusi:
    Base class dengan setUp/tearDown yang menginisialisasi output dir, mock ports, dan melakukan cleanup otomatis.
"""

import os
import sys
import unittest
from pathlib import Path
from typing import Any

# ============================================================
# Path Setup
# ============================================================

TESTS_DIR = Path(__file__).parent.parent.absolute()  # tests/
ENGINE_DIR = TESTS_DIR.parent
SRC_DIR = ENGINE_DIR / "src"

# Ensure src is in path
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# ============================================================
# Asset Paths
# ============================================================

# Single source of truth for test PSD.
PSD_PATH = TESTS_DIR / "test.psd"
MEDIA_OUTPUT_DIR = ENGINE_DIR / "media"

# ============================================================
# Constants (from test.psd: 1080x1080 RGBA)
# ============================================================

PSD_WIDTH = 1080
PSD_HEIGHT = 1080
DEFAULT_FPS = 30
DEFAULT_VIEWPORT = (1080, 1080)

FINAL_WIDTH = 1080
FINAL_HEIGHT = 1920

# ============================================================
# Domain Import Helper (via orchestrator)
# ============================================================

# Auto-extracted constants
MAGIC_5 = 5
MAGIC_MAGIC_5 = MAGIC_5


def _infer_scenario_name_from_module(module_name: str) -> str | None:
    """
    Infer scenario name from module path.

    Expected modern path:
        tests._02_scenario.<scenario_name>.test_*
    """
    if not module_name:
        return None

    parts = module_name.split(".")

    if "_02_scenario" in parts:
        idx = parts.index("_02_scenario")
        if idx + 1 < len(parts):
            return parts[idx + 1]

    # Legacy fallback for older package layouts.
    if "scenario" in parts:
        idx = parts.index("scenario")
        if idx + 1 < len(parts):
            return parts[idx + 1]

    return None


def get_domain_imports() -> dict[str, Any]:
    """
    Lazy import domain modules via orchestrator.

    Returns commonly needed classes for test setup.
    """
    try:
        from tests._00_foundation.domain_imports import (
            Adapter_Pillow_Image,
            MediaOutputConfig,
            MediaOutputPath,
            MediaOutputService,
            ProjectManifest,
        )

        return {
            "MediaOutputService": MediaOutputService,
            "MediaOutputConfig": MediaOutputConfig,
            "MediaOutputPath": MediaOutputPath,
            "ProjectManifest": ProjectManifest,
            "Adapter_Pillow_Image": Adapter_Pillow_Image,
        }
    except ImportError as e:
        print(f"Warning: Could not import domain modules: {e}")
        return {}


# ============================================================
# Test Runner Utilities
# ============================================================


def load_psd_world() -> Any:
    """
    Load test.psd and return WorldEntity.

    Uses adapter internally but tests don't need to know.
    """
    try:
        from tests._00_foundation.domain_imports import AdapterPsdTools

        adapter = AdapterPsdTools()
        return adapter.load(str(PSD_PATH))
    except ImportError as e:
        print(f"Warning: Could not load psd adapter: {e}")
        return None


def print_test_header(test_name: str) -> None:
    """Print formatted test header."""
    print("\n" + "=" * 60)
    print(f"TEST: {test_name}")
    print("=" * 60)


def print_test_footer(success: bool = True) -> None:
    """Print formatted test footer."""
    status = "✅ PASSED" if success else "❌ FAILED"
    print("\n" + "-" * 60)
    print(f"RESULT: {status}")
    print("-" * 60 + "\n")


# ============================================================
# Base Test Class
# ============================================================


class BaseScenarioTest(unittest.TestCase):
    """
    Base class for all scenario tests.

    Provides common setup/teardown and output management.
    """

    test_name: str = "base_test"
    _output_service: Any | None = None
    _output_path: Any | None = None

    @classmethod
    def get_psd_path(cls) -> Path:
        """Get absolute path to test.psd."""
        if not PSD_PATH.exists():
            raise FileNotFoundError(f"Test PSD not found: {PSD_PATH}")
        return PSD_PATH

    def setup_output(
        self,
        project_id: str | None = None,
        width: int = 1080,
        height: int = 1920,
        fps: int = 30,
    ) -> Any:
        """
        Initialize output using MediaOutputService.

        Session = Project: No extra subfolder created.
        If scenario name can be inferred, it's used for organization.
        """
        imports = get_domain_imports()
        if not imports:
            return None

        # 1. Check for Unified Session Root (from conftest.py)
        session_root = os.environ.get("TEST_SESSION_ROOT")
        if session_root:
            target_base_path = session_root
            print(f"[Setup] Using Unified Session: {target_base_path}")

        else:
            # 2. Fallback: Check for existing session folders (Legacy/Manual run)
            media_root = str(MEDIA_OUTPUT_DIR)
            dev_session_path = os.path.join(media_root, "dev_session")

            import glob

            session_dirs = sorted(
                [
                    d
                    for d in glob.glob(os.path.join(media_root, "*_*"))
                    if os.path.basename(d).split("_")[0].isdigit()
                    and len(os.path.basename(d).split("_")[0]) == MAGIC_5
                ]
            )

            # PRIORITIZE 'dev_session' if it exists!
            if os.path.exists(dev_session_path):
                target_base_path = dev_session_path
                print(f"[Setup] Using Dev Session (Clean): {target_base_path}")
            elif session_dirs:
                target_base_path = session_dirs[-1]
                print(f"[Setup] Using Existing Session (Fallback): {target_base_path}")
            else:
                target_base_path = media_root
                print(
                    f"[Setup] No session found, using root (Fallback): {target_base_path}"
                )

        module_name = getattr(self, "__module__", "")
        inferred_scenario_name = _infer_scenario_name_from_module(module_name)

        # Strict contract for modern scenario tests:
        # tests._02_scenario.<scenario_name>.*
        if inferred_scenario_name and "tests._02_scenario." in module_name:
            if project_id is None or not str(project_id).strip():
                final_project_id = inferred_scenario_name
            elif project_id == inferred_scenario_name:
                final_project_id = inferred_scenario_name
            else:
                raise ValueError(
                    "Scenario output project_id mismatch: "
                    f"module={module_name}, inferred={inferred_scenario_name}, "
                    f"provided={project_id}. "
                    "Use scenario folder name or omit project_id."
                )
        else:
            # Preserve legacy behavior outside tests._02_scenario.*
            final_project_id = inferred_scenario_name or "unknown_scenario"
            if project_id:
                final_project_id = project_id

        # 3. Scope Service to the Scenario Folder
        # This ensures DirectorEngine (using project_id=".") writes INSIDE this folder
        scenario_base_path = Path(target_base_path) / final_project_id
        scenario_base_path.mkdir(parents=True, exist_ok=True)
        print(f"[Setup] Scoping output to: {scenario_base_path}")

        config = imports["MediaOutputConfig"](
            base_path=str(scenario_base_path),
            fps=fps,
        )
        self._output_service = imports["MediaOutputService"](config)

        # 4. Use Service to Create Project
        # Delegate creation to service (Architecture Fix)
        # This will create the root folder, but NOT the subfolders (due to our Domain Fix)
        # Pass "auto" logic or specific if needed, but here we usually scope by base_path
        # so "." is correct for "Root of this helper"
        self._output_path = self._output_service.create_project(project_id=".")

        # 5. Initialize Image Processor
        self.image_processor = imports["Adapter_Pillow_Image"]()

        # MAGIC_5. Structure creation is now handled lazily by the Service/Domain
        # We do NOT call ensure_structure() here manually anymore.

        # 6. Create Initial Manifest
        from datetime import datetime

        now = datetime.now()
        manifest_cls = imports["ProjectManifest"]
        manifest = manifest_cls(
            project_id=final_project_id,
            created_at=now,
            updated_at=now,
            metadata={
                "fps": fps,
                "width": width,
                "height": height,
            },
        )

        # Manually save manifest using service logic (or direct write)
        manifest_path = self._output_path.manifest_path
        with open(manifest_path, "w") as f:
            import json

            json.dump(manifest.to_dict(), f, indent=2)

        return self._output_path

    def tearDown(self) -> None:
        """Automatic cleanup."""
        self.teardown_output()

    def teardown_output(self) -> None:
        """Clean up output after test."""
        if self._output_path and self._output_service:
            # Delegate standardization to domain service
            self._output_service.organize_output_files(self._output_path)

        self._output_service = None
        self._output_path = None


__all__ = [
    # Paths
    "TESTS_DIR",
    "ENGINE_DIR",
    "SRC_DIR",
    "PSD_PATH",
    "MEDIA_OUTPUT_DIR",
    # Constants
    "PSD_WIDTH",
    "PSD_HEIGHT",
    "DEFAULT_FPS",
    "DEFAULT_VIEWPORT",
    "FINAL_WIDTH",
    "FINAL_HEIGHT",
    # Functions
    "get_domain_imports",
    "load_psd_world",
    "print_test_header",
    "print_test_footer",
    # Classes
    "BaseScenarioTest",
    "write_scenario_log",
]


def write_scenario_log(category: str, filename: str, content: str) -> None:
    """
    Write a JSON log for scenarios that don't produce media.

    Args:
        category: The scenario category (folder name in engine/media)
        filename: The requested log filename (normalized to .json)
        content: The text content to store in JSON payload
    """
    # Audit: Use TEST_SESSION_ROOT to contain logs within the session (dev_session)
    # instead of polluting engine/media root.
    session_root = os.environ.get("TEST_SESSION_ROOT")
    if session_root:
        base_dir = Path(session_root)
    else:
        # Fallback to dev_session if not running via pytest
        base_dir = MEDIA_OUTPUT_DIR / "dev_session"

    output_dir = base_dir / category
    output_dir.mkdir(parents=True, exist_ok=True)

    requested = Path(filename)
    normalized_name = (
        f"{requested.stem}.json"
        if requested.suffix.lower() != ".json"
        else requested.name
    )
    file_path = output_dir / normalized_name

    payload = {"message": content}
    with open(file_path, "w", encoding="utf-8") as f:
        import json

        json.dump(payload, f, indent=2)

    print(f"[Log] Written to: {file_path}")
