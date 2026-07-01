"""
Module: __main__.py

Tujuan:
    Menyediakan entry point untuk menjalankan seluruh test suite via `python -m tests` dengan konfigurasi pytest yang sudah disiapkan.

Masalah:
    Menjalankan test tanpa entry point terpusat membutuhkan konfigurasi pytest berulang di CLI, rentan terhadap perbedaan konfigurasi antar developer.

Solusi:
    Mendefinisikan fungsi `main()` yang memanggil pytest dengan default args (verbose, short traceback) dan meneruskan CLI args dari user.
"""

import sys
from pathlib import Path

# Ensure src is in path for all test discovery
ENGINE_DIR = Path(__file__).parent.parent.absolute()
SRC_DIR = ENGINE_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    """Run pytest with sensible defaults."""
    import pytest  # noqa: PLC0415

    # Default args: run from tests directory with verbose output
    test_dir = Path(__file__).parent
    args = [
        str(test_dir),
        "-v",
        "--tb=short",
    ]

    # Forward any CLI args
    args.extend(sys.argv[1:])

    return pytest.main(args)


if __name__ == "__main__":
    sys.exit(main())
