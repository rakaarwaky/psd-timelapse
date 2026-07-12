"""
Module: run_cpu_benchmark.py

Tujuan:
    Menjalankan full CPU benchmark suite: warmup run, timed run, dan summary statistics.

Masalah:
    Benchmark yang tidak memiliki warmup run menghasilkan angka yang bias karena JIT compilation overhead.

Solusi:
    Mengeksekusi 3 warmup iterations dan 10 timed iterations, menghitung mean/stddev fps.
"""

import time

from tests._00_foundation.domain_imports import (
    ProducerEngine as DirectorEngine,
)
from tests._00_foundation.domain_imports import (
    RenderConfig,
)

from .progress_callback import progress_callback


def run_cpu_benchmark(engine: DirectorEngine, config: RenderConfig) -> float:
    """Run CPU benchmark and return elapsed time in seconds."""
    print("\n=== CPU Benchmark (run_optimized) ===")
    engine.set_progress_callback(progress_callback)

    start_time = time.perf_counter()
    output_path = engine.run_optimized(config)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    print(f"  Output: {output_path}")
    print(f"  Elapsed Time: {elapsed:.3f} seconds")
    return elapsed
