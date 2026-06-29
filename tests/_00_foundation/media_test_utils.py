"""
Module: media_test_utils.py

Tujuan:
    Menyediakan utilitas untuk menghasilkan media (PNG/MP4) dummy guna mengisi placeholder 0-byte dalam pengujian.

Masalah:
    Scenario test sering kali menggunakan `.touch()` untuk membuat file placeholder.
    File 0-byte ini tidak bisa di-preview. Mengimpor library grafis langsung melanggar isolasi.

Solusi:
    Menggunakan ImageProcessingPort dan VideoPort (melalui adapter produksi) untuk generate dummy media.
"""

import sys
from pathlib import Path

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    FFmpegVideoAdapter,
)

# Use production adapters directly for utility scripts (they are in infrastructure layer)
_image_engine = Adapter_Pillow_Image()
_video_engine = FFmpegVideoAdapter()


def generate_dummy_png(path: Path, width: int = 1080, height: int = 1080):
    """Generate a dummy PNG using the production image engine."""
    _image_engine.generate_placeholder(width, height, path.name, str(path))


def generate_dummy_mp4(target_path: Path, width=1080, height=1080, duration=1):
    """Generate a dummy MP4 using the production video engine."""
    return _video_engine.generate_black_video(str(target_path), width, height, duration)


def fill_placeholders(directory: Path):
    """Find 0-byte .png and .mp4 files and replace them with dummy media."""
    if not directory.exists():
        return

    for path in directory.rglob("*"):
        if not path.is_file() or path.stat().st_size > 0:
            continue

        if path.suffix.lower() == ".png":
            generate_dummy_png(path)
            print(f"Filled PNG: {path.name}")
        elif path.suffix.lower() == ".mp4":
            if generate_dummy_mp4(path):
                print(f"Filled MP4: {path.name}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            "Usage: python3 -m tests._00_foundation.media_test_utils <directory_path>"
        )
        sys.exit(1)

    target_dir = Path(sys.argv[1]).absolute()
    fill_placeholders(target_dir)
