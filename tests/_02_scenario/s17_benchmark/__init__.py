"""
SCENARIO: BENCHMARK (GPU vs CPU)
================================

Tujuan (Goal):
--------------
Mengukur performa rendering engine. Membandingkan kecepatan eksekusi
antara mode CPU (Pillow/Numpy) dan GPU (CuPy/CUDA) untuk mendeteksi
regressi performa atau memvalidasi optimasi.

Komponen Utama (Library):
-------------------------
1. run_cpu_benchmark      : Eksekusi path CPU only.
2. run_gpu_benchmark      : Eksekusi path GPU (skip jika driver tidak ada).
3. results_service        : Kalkulasi Speedup Factor (CPU Time / GPU Time).

Metode Pengujian:
-----------------
Performance Profiling. Output bukan pass/fail fungsional, tapi metrik waktu.
Test ini biasanya di-skip secara default (butuh env var RUN_BENCHMARKS=1)
karena lambat.

Penggunaan:
-----------
>>> from engine.tests._02_scenario.s17_benchmark import run_gpu_benchmark
>>> time_taken = run_gpu_benchmark(results_dict)
"""

from .action_run_cpu_bench import run_cpu_benchmark
from .action_run_gpu_bench import run_gpu_benchmark
from .data_constants import (
    CPU_OUTPUT,
    GPU_OUTPUT,
    OUTPUT_DIR,
    PSD_PATH,
    RESULTS_FILE,
)
from .service_benchmark_results import calculate_and_save_results

__all__ = [
    "CPU_OUTPUT",
    "GPU_OUTPUT",
    "OUTPUT_DIR",
    "PSD_PATH",
    "RESULTS_FILE",
    "calculate_and_save_results",
    "run_cpu_benchmark",
    "run_gpu_benchmark",
]
