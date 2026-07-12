"""
Module: conftest.py

Tujuan:
    Menyentralisasi konfigurasi Pytest (session start/finish, path setup, dan fixture umum) untuk seluruh test suite.

Masalah:
    Setiap test perlu akses ke direktori output, path PSD, dan inisialisasi sesi media, tanpa menduplikasi setup tersebut.

Solusi:
    `conftest.py` menginisialisasi sesi output media sekali di `pytest_sessionstart`, menyimpan path sesi ke ENV var, dan menyediakan fixture standar (`psd_path`, `media_output_dir`, dll.).
"""

import modules.root_legacy_helper
import os
import sys
from datetime import datetime
from pathlib import Path

import pytest

# Constants
TESTS_DIR = Path(__file__).parent
ENGINE_DIR = TESTS_DIR.parent
SRC_DIR = ENGINE_DIR / "src"

# Add src to sys.path for domain imports
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Domain Imports
from tests._00_foundation.domain_imports import (
    MediaOutputPath,
    MediaOutputService,
    ProjectManifest,
)


def pytest_sessionstart(session):
    """
    Called before running tests.
    Creates a unique Session ID and folder to group all test outputs.
    """
    # Initialize Service
    service = MediaOutputService()

    # Use a fixed 'dev_session' to avoid folder spam during local development
    # Use "auto" only if explicitly requested or in CI
    session_id = "dev_session"
    if os.environ.get("CI") or os.environ.get("USE_AUTO_SESSION"):
        session_id = "auto"

    # Create session path object manually
    session_media_path = MediaOutputPath(
        base_path=ENGINE_DIR / "media", project_id=session_id
    )
    session_media_path.project_root.mkdir(parents=True, exist_ok=True)

    # Only create the 15 Scenario folders
    service.ensure_scenario_structure(session_media_path)

    # Create session manifest
    now = datetime.now()
    manifest = ProjectManifest(
        project_id=session_id,
        created_at=now,
        updated_at=now,
        metadata={
            "fps": 30,
            "width": 1080,
            "height": 1080,
        },
    )
    service._save_manifest(session_media_path, manifest)

    session_path = session_media_path.project_root
    # Store in env var so tests can access it
    os.environ["TEST_SESSION_ROOT"] = str(session_path)

    # Print for visibility
    print(f"\n[SessionStart] Created unified output directory: {session_path}")


def pytest_sessionfinish(session, exitstatus):
    """Called after all tests finish."""
    session_root = os.environ.get("TEST_SESSION_ROOT")
    if session_root:
        print(f"\n[SessionFinish] All test outputs saved to: {session_root}")


# Common Fixtures
# ===========


@pytest.fixture
def psd_path() -> Path:
    """Path to canonical test.psd."""
    return TESTS_DIR / "test.psd"


@pytest.fixture
def media_output_dir() -> Path:
    """Path to media output directory."""
    path = ENGINE_DIR / "media"
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture
def canvas_dimensions() -> tuple[int, int]:
    """Default canvas dimensions from test.psd (1080x1080)."""
    return 1080, 1080


@pytest.fixture
def final_render_dimensions() -> tuple[int, int]:
    """Final render output dimensions."""
    return 1080, 1920
