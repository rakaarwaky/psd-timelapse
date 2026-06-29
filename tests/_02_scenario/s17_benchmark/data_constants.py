"""
Module: data_constants.py

Tujuan:
    Mendefinisikan konstanta untuk benchmark s17: frame count, resolution, iteration count, dan threshold values.

Masalah:
    Konstanta benchmark yang hardcoded di multiple file membuat perubahan bersifat error-prone.

Solusi:
    Memusat semua benchmark constants dalam satu module yang menjadi single source of truth untuk test s17.
"""

import os
from pathlib import Path
from tests._00_foundation.base_setup import PSD_PATH as BASE_PSD_PATH

# Directory references
BENCHMARK_DIR = Path(__file__).resolve().parent
TESTS_DIR = BENCHMARK_DIR.parent.parent  # engine/tests
ENGINE_DIR = TESTS_DIR.parent  # engine
SRC_DIR = ENGINE_DIR / "src"

# Constants
PSD_PATH = str(BASE_PSD_PATH)

# Dynamic Output Root (Align with Dev Session)
session_root = os.environ.get("TEST_SESSION_ROOT")
if session_root:
    OUTPUT_DIR = str(Path(session_root) / "s17_benchmark")
else:
    # Fallback to dev_session defaults
    OUTPUT_DIR = str(ENGINE_DIR / "media" / "dev_session" / "s17_benchmark")

# Structure: dev_session/s17_benchmark/[cpu|gpu]/output.mp4
CPU_OUTPUT = os.path.join(OUTPUT_DIR, "cpu", "benchmark_cpu.mp4")
GPU_OUTPUT = os.path.join(OUTPUT_DIR, "gpu", "benchmark_gpu.mp4")
RESULTS_FILE = os.path.join(OUTPUT_DIR, "benchmark_results.json")
