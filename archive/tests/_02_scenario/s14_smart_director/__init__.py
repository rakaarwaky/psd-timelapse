"""
SCENARIO: SMART DIRECTOR (CORE)
===============================

Tujuan (Goal):
--------------
Tests untuk 'Otak' dari engine. Director bertanggung jawab mem-parsing PSD,
membuat manifest, dan menentukan strategi render (apakah perlu re-render
atau pakai cache).

Komponen Utama (Library):
-------------------------
1. test_load_psd                 : Parsing awal struktur binary PSD.
2. test_manifest_generation      : Pembuatan file JSON yang melacak state aset.
3. test_per_layer_folders        : Organisasi output file per layer.
4. test_smart_timeline_alternating: Strategi sequencing layer (e.g. A->B->A).

Metode Pengujian:
-----------------
Core Logic Validation. Ini adalah jantung dari sistem otomasi timelapse.

Penggunaan:
-----------
# Core engine tests
"""
