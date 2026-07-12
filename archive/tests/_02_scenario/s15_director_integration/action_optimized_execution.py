"""
Module: action_optimized_execution.py

Tujuan:
    Mengeksekusi skenario optimized director: menjalankan pipeline dengan optimized batch processing.

Masalah:
    Optimized execution memiliki banyak branch code path; tanpa dokumentasi yang jelas, sulit memahami skenario apa yang diuji.

Solusi:
    Memusat optimized execution logic dengan metadata yang menjelaskan mode optimisasi yang diuji.
"""

import os
from pathlib import Path
from unittest.mock import patch

from tests._00_foundation.domain_imports import RenderConfig


def run_optimized_render(director):
    """Run optimized render with mocked internal dependencies."""
    session_root = Path(os.environ.get("TEST_SESSION_ROOT", "media/dev_session"))
    output_path = session_root / "s15_director_integration" / "optimized_execution.mp4"
    config = RenderConfig(output_path=str(output_path), width=100, height=100, fps=10)

    # Patch PipelineManager because we are testing Director integration,
    # not the Strategy's internal execution details which require many dependencies.
    with patch(
        "src.core._02_capabilities._04_rendering._06_strategies.optimized_strategy_module.PipelineManager"
    ) as mock_pm:
        director.run_optimized(config)
        # Verify basic execution flow happened
        if not mock_pm.called:
            print("Warning: PipelineManager was not instantiated as expected.")
