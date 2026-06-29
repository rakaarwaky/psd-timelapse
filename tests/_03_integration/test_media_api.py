"""
Module: test_media_api.py

Tujuan:
    Memverifikasi API endpoint media (`/api/media/list` dan `/api/media/content/{path}`) untuk listing file, listing subdirektori, path traversal protection, dan download file yang benar.

Masalah:
    Media API bersentuhan langsung dengan filesystem; bug pada path traversal check atau file serving bisa menyebabkan security issue atau file corruption di lingkungan production.

Solusi:
    Menggunakan `FastAPI TestClient` dengan fixture yang membuat file dan direktori test sementara, memvalidasi HTTP response code dan isi content untuk setiap skenario.
"""

# Assuming main.py is in the engine directory and has 'app' instance
# We need to adjust import based on project structure.
# Based on file listing, main.py is at engine/main.py
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).parents[2]))  # Add engine root to path

from src.surfaces._00_api.api_surface import create_app

app = create_app()
client = TestClient(app)

# Test Data Setup
TEST_MEDIA_ROOT = Path("media")
TEST_SUBDIR = TEST_MEDIA_ROOT / "test_subdir"
TEST_FILE = TEST_MEDIA_ROOT / "test_file.txt"


MAGIC_200 = 200
MAGIC_400 = 400
MAGIC_404 = 404


@pytest.fixture(scope="module", autouse=True)
def setup_test_data():
    """Create temporary test files and directories."""
    # Ensure media dir exists
    TEST_MEDIA_ROOT.mkdir(exist_ok=True)

    # Create a test file
    with open(TEST_FILE, "w") as f:
        f.write("test content")

    # Create a test subdirectory
    TEST_SUBDIR.mkdir(exist_ok=True)
    with open(TEST_SUBDIR / "sub_file.txt", "w") as f:
        f.write("sub content")

    yield

    # Cleanup (Optional: might want to keep for manual inspection if failed,
    # but for auto-tests cleanup is good.
    # NOTE: Be careful not to delete real user data if "media" is the real dir.
    # ideally we should mock MEDIA_DIR in the app, but for integration we use the real one
    # or a safe temp one. Since "media" seems to be the project default,
    # we'll just clean up the *specific* test files we created.)

    if TEST_FILE.exists():
        TEST_FILE.unlink()
    if (TEST_SUBDIR / "sub_file.txt").exists():
        (TEST_SUBDIR / "sub_file.txt").unlink()
    if TEST_SUBDIR.exists():
        TEST_SUBDIR.rmdir()


def test_list_media_root():
    """Verify listing files in the root directory."""
    response = client.get("/api/media/list")
    assert response.status_code == MAGIC_200
    data = response.json()
    assert isinstance(data, list)

    # Check if our test file is present
    filenames = [item["name"] for item in data]
    assert "test_file.txt" in filenames
    assert "test_subdir" in filenames


def test_list_media_subdirectory():
    """Verify listing files in a subdirectory."""
    response = client.get("/api/media/list", params={"path": "test_subdir"})
    assert response.status_code == MAGIC_200
    data = response.json()

    filenames = [item["name"] for item in data]
    assert "sub_file.txt" in filenames


def test_list_media_invalid_path():
    """Verify MAGIC_400 error for invalid/traversal paths."""
    # Attempt directory traversal
    response = client.get("/api/media/list", params={"path": "../"})
    # The current implementation might return MAGIC_200 empty or catch it.
    # Based on media_router.py code:
    # if not str(target_dir).startswith(str(MEDIA_DIR.resolve())): raise HTTPException(MAGIC_400)
    # So it should be MAGIC_400.
    assert response.status_code == MAGIC_400


def test_get_media_content():
    """Verify downloading a valid file."""
    # Note: URL path param needs encoding or proper format
    # The router is @router.get("/content/{file_path:path}")
    response = client.get("/api/media/content/test_file.txt")
    assert response.status_code == MAGIC_200
    assert response.content == b"test content"


def test_get_media_content_subdir():
    """Verify downloading a file from subdirectory."""
    response = client.get("/api/media/content/test_subdir/sub_file.txt")
    assert response.status_code == MAGIC_200
    assert response.content == b"sub content"


def test_get_media_content_not_found():
    """Verify MAGIC_404 for missing files."""
    response = client.get("/api/media/content/non_existent_file.txt")
    assert response.status_code == MAGIC_404
