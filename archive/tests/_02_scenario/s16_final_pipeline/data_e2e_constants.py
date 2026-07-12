"""
Module: data_e2e_constants.py

Tujuan:
    Mendefinisikan konstanta untuk test end-to-end pipeline final: path, resolution, duration, dan expected checksums.

Masalah:
    Konstanta hardcoded yang tersebar di test file sulit di-maintain ketika spec berubah.

Solusi:
    Memusat semua konstanta E2E di satu module sehingga perubahan spec hanya perlu dilakukan di satu tempat.
"""

import os
from pathlib import Path

from tests._00_foundation.domain_imports import RenderConfig

TEST_NAME = "s16_final_pipeline"
TEST_PROJECT_ID = "s16_final_pipeline"
TEST_HEADER_MSG = "Final Pipeline E2E Test (DirectorEngine)"

# Small resolution config for speed
_SESSION_ROOT = Path(os.environ.get("TEST_SESSION_ROOT", "media/dev_session"))
E2E_RENDER_CONFIG = RenderConfig(
    output_path=str(_SESSION_ROOT / TEST_PROJECT_ID / "final_pipeline_e2e.mp4"),
    width=1080,
    height=1080,
    fps=10,
    use_gpu=True,
)
