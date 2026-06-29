"""
SCENARIO: TIMELINE PLANNING
===========================

Tujuan (Goal):
--------------
Algoritma penjadwalan (Scheduling). Menentukan KAPAN sebuah layer muncul,
durasi-nya berapa lama, dan overlap-nya bagaimana (Staggered, Sequential, Simultaneous).

Komponen Utama (Library):
-------------------------
1. test_empty_timeline           : Konfirmasi behavior saat tidak ada layer.
2. test_staggered_timing         : Logika 'tangga' (timeline bertingkat).
3. test_staggered_timings_sorted : Pengurutan layer berdasarkan posisi visual (Top-Down/Bottom-Up).
4. test_exclude_background       : Filter layer background statis dari timeline animasi.

Metode Pengujian:
-----------------
Algorithmic Logic Test. Input: List of Layers -> Output: List of Time Intervals (Start, End).

Penggunaan:
-----------
# Import timeline factory or strategies
"""
