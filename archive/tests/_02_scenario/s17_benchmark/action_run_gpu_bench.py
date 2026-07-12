"""
Module: action_run_gpu_bench.py

Tujuan:
    Mengeksekusi benchmark GPU rendering: menjalankan pipeline dalam mode GPU-accelerated dan merekam metrics.

Masalah:
    Benchmark GPU yang tidak terdokumentasi sulit dibandingkan dengan GPU benchmark di environment lain.

Solusi:
    Mengeksekusi benchmark loop dalam mode GPU dan menyimpan metrics untuk komparasi dengan CPU benchmark.
"""

import time

from tests._00_foundation.domain_imports import RenderConfig, SequencingStrategy

from .create_engine_for_gpu import create_engine_for_gpu
from .data_constants import GPU_OUTPUT, PSD_PATH
from .progress_callback import progress_callback


def run_gpu_benchmark(results):
    """Execute GPU benchmark."""
    import os  # noqa: PLC0415

    os.makedirs(os.path.dirname(GPU_OUTPUT), exist_ok=True)

    gpu_engine = create_engine_for_gpu()
    gpu_engine.load_project(PSD_PATH)
    gpu_engine.generate_timeline(SequencingStrategy.STAGGERED)

    gpu_config = RenderConfig(
        output_path=GPU_OUTPUT,
        fps=30,
        width=1080,
        height=1920,
        strategy=SequencingStrategy.STAGGERED,
        use_gpu=True,
    )

    print("\n=== GPU Benchmark (run) ===")
    gpu_engine.set_progress_callback(progress_callback)

    start_time = time.perf_counter()
    output_path = gpu_engine.run(gpu_config)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    print(f"  Output: {output_path}")
    print(f"  Elapsed Time: {elapsed:.3f} seconds")

    results["gpu"] = {
        "elapsed_seconds": round(elapsed, 3),
        "output_file": GPU_OUTPUT,
        "status": "success",
    }
    return elapsed
