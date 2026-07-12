"""
SCENARIO: DIRECTOR INTEGRATION
==============================

Tujuan (Goal):
--------------
Memvalidasi integrasi antara 'Director' (orchestrator utama) dengan berbagai
komponen factory dan logic path resolution. Memastikan Director bisa
menginisialisasi pipeline produksi dengan benar tanpa error konfigurasi.

Komponen Utama (Library):
-------------------------
1. optimize_execution    : Test execution engine yang teroptimasi.
2. setup_environment     : Helper untuk mocking Factory dan Director.
3. verification          : Validasi hasil injeksi dependency.
4. media_path_ops        : Test khusus untuk resolusi path media (audio/video).

Metode Pengujian:
-----------------
Integration Testing dengan heavy emphasis pada 'Dependency Injection'.
Kita memastikan Director menerima tools yang benar (Mock vs Real) berdasarkan Environment.

Penggunaan:
-----------
>>> from engine.tests._02_scenario.s15_director_integration import setup_director_with_mocks
>>> director = setup_director_with_mocks(...)
>>> director.start()
"""

from .action_media_path_execution import execute_director_run
from .action_optimized_execution import run_optimized_render
from .setup_media_path_env import setup_director_with_mocks
from .setup_optimized_env import setup_director_and_factories
from .verify_media_path_results import verify_media_path_integration
from .verify_optimized_results import verify_factory_usage

__all__ = [
    "execute_director_run",
    "run_optimized_render",
    "setup_director_and_factories",
    "setup_director_with_mocks",
    "verify_factory_usage",
    "verify_media_path_integration",
]
