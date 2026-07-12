"""
SCENARIO: LAYOUT BASIC MAPPING
==============================

Tujuan (Goal):
--------------
Memvalidasi logika transformasi koordinat dasar: Mapping dari Canvas Size (PSD)
ke Viewport Size (Video Output). Termasuk scaling (Fit/Fill) dan centering.

Komponen Utama (Library):
-------------------------
1. test_center_mapping_1to1 : Mapping tanpa scaling (pixel perfect).
2. test_zoom_mapping        : Mapping dengan scale factor > 1.0 atau < 1.0.

Metode Pengujian:
-----------------
Unit Testing (Coordinate Logic). Memastikan matriks transformasi atau
fungsi offset (x, y) menghasilkan koordinat target yang presisi.

Penggunaan:
-----------
# Import logika mapping untuk dipakai di renderer
"""
