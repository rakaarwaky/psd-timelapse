"""
Module: test_benchmark_gpu_vs_cpu.py

Tujuan:
    Memverifikasi bahwa GPU rendering benchmark menunjukkan throughput yang lebih tinggi dari CPU baseline.

Masalah:
    GPU acceleration yang tidak memberikan speedup mengindikasikan konfigurasi yang salah atau bottleneck di pipeline.

Solusi:
    Menjalankan CPU dan GPU benchmark dalam sequence dan memvalidasi bahwa GPU throughput >= CPU throughput * 1.5.
"""

import os
import time
import unittest

from .action_run_cpu_bench import run_cpu_benchmark
from .action_run_gpu_bench import run_gpu_benchmark
from .data_constants import OUTPUT_DIR, PSD_PATH
from .service_benchmark_results import calculate_and_save_results


class TestBenchmarkGpuVsCpu(unittest.TestCase):
    """Benchmark: GPU vs CPU Performance."""

    @unittest.skipUnless(
        os.environ.get("RUN_BENCHMARKS") == "1",
        "Benchmarks skipped by default. Set RUN_BENCHMARKS=1 to run.",
    )
    def test_run_benchmark(self) -> None:
        """Main benchmark execution."""
        print("=" * 60)
        print(" GPU vs CPU Rendering Benchmark")
        print("=" * 60)

        os.makedirs(OUTPUT_DIR, exist_ok=True)

        results = {
            "psd_file": PSD_PATH,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "cpu": {},
            "gpu": {},
        }

        # ACTION
        cpu_time = run_cpu_benchmark(results)
        gpu_time = run_gpu_benchmark(results)

        # VERIFY / SAVE
        calculate_and_save_results(self, results, cpu_time, gpu_time)


if __name__ == "__main__":
    unittest.main()
