"""
Module: action_media_path_execution.py

Tujuan:
    Mengeksekusi skenario media path integration: menjalankan director pipeline dengan media output path terkonfigurasi.

Masalah:
    Action file tanpa metadata mempersulit tracing saat skenario gagal dalam CI/CD pipeline.

Solusi:
    Memusat action execution dengan media path env sehingga test dapat mengidentifikasi tahap mana yang gagal.
"""

import os
from pathlib import Path
from unittest.mock import patch

from tests._00_foundation.domain_imports import RenderConfig


def execute_director_run(director):
    """Execute director run with mocked strategy."""
    session_root = Path(os.environ.get("TEST_SESSION_ROOT", "media/dev_session"))
    output_path = session_root / "s15_director_integration" / "media_path_execution.mp4"
    config = RenderConfig(output_path=str(output_path), width=100, height=100, fps=10)

    with patch(
        "src.core._02_capabilities._04_rendering._03_engines.director_engine_module.CPURenderStrategy"
    ) as mock_cls:
        strategy = mock_cls.return_value
        strategy.execute.return_value = "/final/path.mp4"

        director.run(config)

        return strategy
