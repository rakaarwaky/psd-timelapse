"""
SCENARIO: FINAL PIPELINE (E2E)
==============================

Tujuan (Goal):
--------------
Test "End-to-End" yang mensimulasikan full user story: dari loading Project file,
melalui Director, hingga keluar file Video/GIF di disk. Ini adalah pertahanan
terakhir sebelum rilis.

Komponen Utama (Library):
-------------------------
1. execute_e2e_pipeline   : Menjalankan seluruh proses render dari awal sampai akhir.
2. verify_execution_results: Memastikan file output ada dan valid (size, format).
3. data_e2e_constants     : Konfigurasi standar untuk test production-like.

Metode Pengujian:
-----------------
Systems Testing (Black Box). Kita tidak peduli proses internal timeline/caching di sini,
hanya peduli: Input (Config) -> Output (Video File).

Penggunaan:
-----------
>>> from engine.tests._02_scenario.s16_final_pipeline import execute_e2e_pipeline
>>> output_path = execute_e2e_pipeline(config=E2E_RENDER_CONFIG)
"""

from .action_execute_e2e_render import execute_e2e_pipeline
from .data_e2e_constants import (
    E2E_RENDER_CONFIG,
    TEST_HEADER_MSG,
    TEST_NAME,
    TEST_PROJECT_ID,
)
from .verify_e2e_results import verify_execution_results

__all__ = [
    "E2E_RENDER_CONFIG",
    "TEST_HEADER_MSG",
    "TEST_NAME",
    "TEST_PROJECT_ID",
    "execute_e2e_pipeline",
    "verify_execution_results",
]
