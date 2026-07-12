"""
Module: service_benchmark_results.py

Tujuan:
    Menyediakan service untuk mengumpulkan, menganalisis, dan mengekspor hasil benchmark s17.

Masalah:
    Hasil benchmark yang hanya dicetak ke stdout sulit di-compare antar run dan tidak tersimpan permanen.

Solusi:
    Service yang menyimpan hasil ke JSON file dan mengekspor summary statistics dalam format yang dapat di-compare.
"""

import json
import os

from .data_constants import RESULTS_FILE


def calculate_and_save_results(test_case, results, cpu_time, gpu_time):
    """Calculate speedup and save results to file."""
    if cpu_time and gpu_time:
        speedup = cpu_time / gpu_time
        results["speedup_factor"] = round(speedup, 2)
        print("\n" + "=" * 60)
        print(" RESULTS:")
        print(f"   CPU Time: {cpu_time:.3f}s")
        print(f"   GPU Time: {gpu_time:.3f}s")
        print(f"   Speedup:  {speedup:.2f}x")
        print("=" * 60)
    else:
        results["speedup_factor"] = None
        print("\n  Could not calculate speedup (one or both benchmarks failed).")

    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {RESULTS_FILE}")
    test_case.assertTrue(os.path.exists(RESULTS_FILE))
