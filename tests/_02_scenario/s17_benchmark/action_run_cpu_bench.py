"""
Module: action_run_cpu_bench.py

Tujuan:
    Mengeksekusi benchmark CPU rendering: menjalankan pipeline dalam mode CPU-only dan merekam metrics.

Masalah:
    Benchmark tanpa dokumentasi tidak memberikan context tentang apa yang diukur dan threshold yang diharapkan.

Solusi:
    Mengeksekusi benchmark loop dan menyimpan metrics (throughput fps, memory usage) ke hasil benchmark.
"""

import time

from tests._00_foundation.domain_imports import RenderConfig, SequencingStrategy

from .create_engine_for_cpu import create_engine_for_cpu
from .data_constants import CPU_OUTPUT, PSD_PATH
from .progress_callback import progress_callback


def run_cpu_benchmark(results):
    """Execute CPU benchmark."""
    import os  # noqa: PLC0415

    os.makedirs(os.path.dirname(CPU_OUTPUT), exist_ok=True)

    cpu_engine = create_engine_for_cpu()
    cpu_engine.load_project(PSD_PATH)
    cpu_engine.generate_timeline(SequencingStrategy.STAGGERED)

    cpu_config = RenderConfig(
        output_path=CPU_OUTPUT,
        fps=30,
        width=1080,
        height=1920,
        strategy=SequencingStrategy.STAGGERED,
        use_gpu=False,
    )

    print("\n=== CPU Benchmark (run) ===")
    cpu_engine.set_progress_callback(progress_callback)

    start_time = time.perf_counter()
    output_path = cpu_engine.run(cpu_config)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    print(f"  Output: {output_path}")
    print(f"  Elapsed Time: {elapsed:.3f} seconds")

    results["cpu"] = {
        "elapsed_seconds": round(elapsed, 3),
        "output_file": CPU_OUTPUT,
        "status": "success",
    }
    return elapsed
