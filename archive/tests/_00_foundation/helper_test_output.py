"""
Module: helper_test_output.py

Tujuan:
    Menyediakan helper untuk mengelola output directory test: membuat, clean-up, dan mengembalikan path yang aman untuk artifact test.

Masalah:
    Test yang menulis output ke sembarang path bisa mempengaruhi file production atau meninggalkan artifact yang tidak ter-cleanup.

Solusi:
    Helper yang membuat temp directory terisolasi per test class dan mengembalikan path yang aman untuk menyimpan PNG/JSON output.
"""

import inspect
import os
from pathlib import Path

from tests._00_foundation.domain_imports import (
    MediaOutputService,
    MediaOutputConfig,
    MediaOutputPath,
    MAGIC_5,
)

from .base_setup import MEDIA_OUTPUT_DIR

# =============================================================================
# Auto-Detection Functions (Decoupled from Domain)
# =============================================================================

# Auto-extracted constants
MAGIC_MAGIC_5 = MAGIC_5


def _get_scenario_name_from_path(file_path: Path) -> str:
    """
    Extract scenario name from test file path.

    Example: .../tests/scenario/brush_easing/test_brush_easing.py → "brush_easing"
    """
    return file_path.parent.name


def _get_test_name_from_class(test_instance) -> str:
    """
    Extract test name from test class name.

    Example: TestBrushEasing → "brush_easing"
    """
    class_name = test_instance.__class__.__name__
    # Remove "Test" prefix if present
    if class_name.startswith("Test"):
        class_name = class_name[4:]
    # Convert CamelCase to snake_case
    result = []
    for char in class_name:
        if char.isupper() and result:
            result.append("_")
        result.append(char.lower())
    return "".join(result)


# =============================================================================
# Public API for Scenario Tests
# =============================================================================


def get_output_dir(test_instance) -> Path:
    """
        Get output directory for a test instance. AUTO-DETECTS everything.

        This is the MAIN function that scenario tests should use.
        Scenarios don't need to know about folder structure at all.

        Args:
    test_instance: The unittest.TestCase instance (pass `self`)

        Returns:
            Path to the test output directory (creates if needed)

        Example:
            def setUp(self):
                self.output_dir = get_output_dir(self)
    """
    # Auto-detect from test file path
    test_file = Path(inspect.getfile(test_instance.__class__))
    scenario_name = _get_scenario_name_from_path(test_file)
    # test_name is no longer used for path generation (Flat Structure)

    # Get session root from env (set by conftest.py) OR find/create one
    session_root = os.environ.get("TEST_SESSION_ROOT")

    if not session_root:
        # Fallback: Find latest session or create new one
        from datetime import datetime

        media_root = Path(MEDIA_OUTPUT_DIR)
        media_root.mkdir(exist_ok=True)

        # Look for existing sessions: MAGIC_5 digits prefix
        session_dirs = sorted(
            [
                d
                for d in media_root.glob("*_*")
                if d.name.split("_")[0].isdigit()
                and len(d.name.split("_")[0]) == MAGIC_5
            ]
        )

        if session_dirs:
            session_root = str(session_dirs[-1])
        else:
            # Create new session if none exists
            timestamp = datetime.now().strftime("%H:%M-%d-%m-%Y")
            session_name = f"00001_{timestamp}"
            session_root = str(media_root / session_name)
            os.makedirs(session_root, exist_ok=True)
            print(f"[Helpler] Created new fallback session: {session_root}")

    # Build path: {session}/{scenario} (FLAT STRUCTURE)
    # User Requirement: No test_name subfolder.
    output_dir = Path(session_root) / scenario_name
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[Helper] Output Dir: {output_dir}")

    return output_dir


def get_session_output_path() -> MediaOutputPath:
    """
    Get the current test session's MediaOutputPath.

    Uses TEST_SESSION_ROOT env var set by conftest.py.
    Falls back to MEDIA_OUTPUT_DIR if not in a pytest session.
    """
    session_root = os.environ.get("TEST_SESSION_ROOT")

    if session_root:
        return MediaOutputPath(base_path=session_root, project_id=".")

    return MediaOutputPath(base_path=str(MEDIA_OUTPUT_DIR), project_id=".")


def create_session_service(base_path: Path | None = None) -> MediaOutputService:
    """
    Create a MediaOutputService for the current session.
    Used by conftest.py to create session folders.
    """
    if base_path is None:
        base_path = MEDIA_OUTPUT_DIR

    config = MediaOutputConfig(base_path=base_path)
    return MediaOutputService(config)


__all__ = [
    "create_session_service",
    "get_output_dir",
    "get_session_output_path",
]
