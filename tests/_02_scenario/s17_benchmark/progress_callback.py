"""
Module: progress_callback.py

Tujuan:
    Menyediakan callback function untuk merekam progress dan metrics selama eksekusi benchmark s17.

Masalah:
    Progress callback yang tidak terdokumentasi mempersulit understanding tentang data apa yang direkam.

Solusi:
    Callback function yang menerima frame_index dan timestamp, menyimpan ke list untuk analisis post-benchmark.
"""

from tests._00_foundation.domain_imports import EngineProgress


def progress_callback(progress: EngineProgress) -> None:
    """Print progress updates."""
    # Reduced verbosity for test runner
    pass
