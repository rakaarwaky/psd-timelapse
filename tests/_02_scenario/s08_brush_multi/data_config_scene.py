"""
Module: data_config_scene.py

Tujuan:
    Menyediakan konfigurasi scene (canvas size, fps, duration) untuk skenario multi-brush s11.

Masalah:
    Konfigurasi scene yang hardcoded di setiap test menyebabkan inkonsistensi dan sulit di-refactor.

Solusi:
    Mendefinisikan konstanta scene config terpusat yang digunakan oleh factory dan test s11.
"""

SCENE_SETTINGS = {
    "fps": 30,
    "total_duration": 7.0,  # seconds
    "width": 800,
    "height": 600,
}
