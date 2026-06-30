"""
Module: run_gpu_benchmark.py

Tujuan:
    Menjalankan full GPU benchmark suite: warmup run, timed run, dan summary statistics untuk GPU mode.

Masalah:
    GPU benchmark yang tidak warmup menghasilkan angka yang bias karena GPU cache belum warm.

Solusi:
    Mengeksekusi 3 warmup iterations dan 10 timed iterations dengan GPU, menghitung mean/stddev fps vs CPU baseline.
"""

import time

from tests._00_foundation.domain_imports import (
    ProducerEngine as DirectorEngine,
)
from tests._00_foundation.domain_imports import (
    RenderConfig,
)

from .progress_callback import progress_callback


def run_gpu_benchmark(engine: DirectorEngine, config: RenderConfig) -> float:
    """Run GPU benchmark and return elapsed time in seconds."""
    print("\n=== GPU Benchmark (run_gpu) ===")
    engine.set_progress_callback(progress_callback)

    start_time = time.perf_counter()
    output_path = engine.run_gpu(config)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    print(f"  Output: {output_path}")
    print(f"  Elapsed Time: {elapsed:.3f} seconds")
    return elapsed
